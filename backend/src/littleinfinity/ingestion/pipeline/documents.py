"""Bounded evidence commits; callers own transaction begin/commit and retries.

Every mutation locks the account before the batch/record. Policy changes use the
same lock, preventing an old import from publishing after exclusion.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.storage.vault import ImportBatch, SourceAccount, SourceEvidence, SourceFile, SourceRecord, VaultChange
from littleinfinity.storage.vault import VaultConflict as ImportConflict, lock_account as _lock_account
from littleinfinity.storage.processing import BatchObservation


@dataclass(frozen=True)
class InputUnit:
    selector: str
    sha256: str
    size: int


def _id(value: str) -> str:
    return str(uuid5(NAMESPACE_URL, "littleinfinity:" + value))


def register_account(session: Session, provider: str, local_key: str) -> str:
    if not provider or len(provider) > 64 or not local_key or len(local_key) > 255:
        raise ImportConflict("invalid_account_namespace")
    aid = _id(json.dumps([provider, local_key]))
    dialect = session.get_bind().dialect.name
    if dialect == "postgresql":
        from sqlalchemy.dialects.postgresql import insert
    elif dialect == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:
        raise ImportConflict("unsupported_database")
    session.execute(insert(SourceAccount).values(id=aid, provider=provider, external_account_key=local_key)
                    .on_conflict_do_nothing(index_elements=["provider", "external_account_key"]))
    return session.scalar(select(SourceAccount.id).where(SourceAccount.provider == provider, SourceAccount.external_account_key == local_key))


def begin_batch(session: Session, aid: str, snapshot_digest: str, units: list[InputUnit], *, parser_version: str, policy_version: str) -> str:
    if not units or len(units) > 10000 or len({u.selector for u in units}) != len(units):
        raise ImportConflict("invalid_unit_manifest")
    if len(snapshot_digest) != 64 or not parser_version or not policy_version:
        raise ImportConflict("invalid_plan_versions")
    for unit in units:
        if not unit.selector or unit.size < 0 or len(unit.sha256) != 64:
            raise ImportConflict("invalid_unit_manifest")
    account = _lock_account(session, aid)
    digest = sha256(json.dumps([snapshot_digest, parser_version, policy_version, account.policy_epoch,
        [(u.selector, u.sha256, u.size) for u in units]], ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    bid = _id(aid + digest)
    if session.get(ImportBatch, bid) is not None:
        return bid
    session.add(ImportBatch(id=bid, source_account_id=aid, parser_version=parser_version, policy_version=policy_version,
        manifest_digest=digest, policy_epoch=account.policy_epoch, expected_units=len(units), status="running"))
    session.flush()
    session.add_all(SourceFile(id=_id(bid + u.selector), import_batch_id=bid, relative_path="pending:"+_id(bid+u.selector), sha256=u.sha256,
        file_kind="input", disposition="pending") for u in units)
    session.flush()
    return bid


def _locked_batch(session: Session, bid: str) -> tuple[SourceAccount, ImportBatch]:
    # Locate account first, then follow the common account -> batch lock order.
    aid = session.scalar(select(ImportBatch.source_account_id).where(ImportBatch.id == bid))
    account = _lock_account(session, aid)
    batch = session.scalar(select(ImportBatch).where(ImportBatch.id == bid).with_for_update().execution_options(populate_existing=True))
    if account.policy_epoch != batch.policy_epoch:
        raise ImportConflict("policy_changed")
    return account, batch


def _verify_replay(session: Session, account: SourceAccount, unit: SourceFile,
                   raw: bytes, document: DocumentCandidate | None) -> None:
    if document is None:
        expected = "unsupported_preserved" if raw else "empty_preserved"
        if unit.disposition != expected or unit.raw_bytes != raw:
            raise ImportConflict("unit_outcome_conflict")
        return
    if unit.disposition == "excluded_by_policy":
        from littleinfinity.privacy.erasure import source_key_digest
        from littleinfinity.storage.vault import DeletionMarker
        marker = session.get(DeletionMarker, (account.id,
            source_key_digest(account.id, document.source_family, document.source_key)))
        record = session.get(SourceRecord, _id(json.dumps([account.id, document.source_family, document.source_key])),
            populate_existing=True)
        if marker is None and (record is None or not record.excluded):
            raise ImportConflict("unit_outcome_conflict")
        return
    if unit.disposition not in {"imported_new", "observed_unchanged"}:
        raise ImportConflict("unit_outcome_conflict")
    rows = session.execute(select(SourceEvidence, SourceRecord)
        .join(SourceRecord, SourceRecord.id == SourceEvidence.source_record_id)
        .join(BatchObservation, BatchObservation.evidence_id == SourceEvidence.id)
        .where(BatchObservation.source_file_id == unit.id).limit(2)
        .execution_options(populate_existing=True)).all()
    if len(rows) != 1:
        raise ImportConflict("unit_outcome_unverifiable")
    evidence, record = rows[0]
    if (record.source_account_id != account.id or record.source_kind != "document"
            or record.source_record_key != document.source_key or evidence.revision <= 0
            or evidence.checksum != document.sha256 or evidence.raw_bytes != raw
            or evidence.transform_version != document.adapter_version or evidence.title != document.title
            or evidence.author_role != document.author_role or evidence.text != document.text):
        raise ImportConflict("unit_outcome_conflict")


def commit_unit(session: Session, bid: str, selector: str, raw: bytes, document: DocumentCandidate | None = None) -> str:
    if len(raw) > 8 * 1024 * 1024:
        raise ImportConflict("unit_limit_exceeded")
    account, batch = _locked_batch(session, bid)
    unit = session.get(SourceFile, _id(bid + selector), populate_existing=True)
    digest = sha256(raw).hexdigest()
    if unit is None or unit.sha256 != digest:
        raise ImportConflict("input_changed")
    if document is not None and (not isinstance(document, DocumentCandidate)
            or document.selector != selector or document.raw_bytes != raw or document.sha256 != digest
            or document.source_family != account.provider or document.adapter_version != batch.parser_version):
        raise ImportConflict("candidate_plan_mismatch")
    if unit.disposition != "pending":
        _verify_replay(session, account, unit, raw, document)
        return unit.disposition
    if batch.status != "running":
        raise ImportConflict("batch_not_running")
    if document is None:
        unit.relative_path = selector
        unit.raw_bytes = raw
        unit.disposition = "unsupported_preserved" if raw else "empty_preserved"
        return unit.disposition
    from littleinfinity.privacy.erasure import source_key_digest
    from littleinfinity.storage.vault import DeletionMarker
    if session.get(DeletionMarker,(account.id,source_key_digest(account.id,document.source_family,document.source_key))) is not None:
        unit.relative_path = "suppressed:"+unit.id
        unit.raw_bytes = None
        unit.file_kind = "suppressed"
        unit.disposition = "excluded_by_policy"
        return unit.disposition
    rid = _id(json.dumps([account.id, document.source_family, document.source_key]))
    record = session.get(SourceRecord, rid, populate_existing=True)
    if record is None:
        record = SourceRecord(id=rid, import_batch_id=bid, source_account_id=account.id,
            source_record_key=document.source_key, source_kind="document", time_precision="unknown")
        session.add(record)
        session.flush()
    if record.excluded:
        unit.relative_path = "suppressed:"+unit.id
        unit.disposition = "excluded_by_policy"
        return unit.disposition
    unit.relative_path = selector
    current = session.scalar(select(SourceEvidence).where(SourceEvidence.source_record_id == rid,
        SourceEvidence.revision == record.active_revision, SourceEvidence.revision > 0))
    if (current is not None and current.checksum == digest and current.transform_version == document.adapter_version
            and current.title == document.title and current.author_role == document.author_role
            and current.text == document.text):
        if session.get(BatchObservation,(unit.id,current.id)) is None:
            session.add(BatchObservation(source_file_id=unit.id,evidence_id=current.id))
        unit.disposition = "observed_unchanged"
        return unit.disposition
    revision = (session.scalar(select(func.max(SourceEvidence.revision)).where(SourceEvidence.source_record_id == rid)) or 0) + 1
    evidence_id=str(uuid4())
    session.add(SourceEvidence(id=evidence_id, source_record_id=rid, selector=selector, checksum=digest,
        transform_version=document.adapter_version, revision=revision, raw_bytes=raw, text=document.text,
        title=document.title, author_role=document.author_role))
    session.flush()
    session.add(BatchObservation(source_file_id=unit.id,evidence_id=evidence_id))
    from littleinfinity.retrieval.chunks import replace_chunks
    replace_chunks(session, session.get(SourceEvidence, evidence_id))
    record.active_revision = revision
    account.corpus_epoch += 1
    session.add(VaultChange(id=str(uuid4()), account_id=account.id, record_id=rid,
        corpus_epoch=account.corpus_epoch, kind="evidence_changed",evidence_id=evidence_id))
    unit.disposition = "imported_new"
    return unit.disposition


def finish_batch(session: Session, bid: str) -> dict[str, int]:
    _, batch = _locked_batch(session, bid)
    session.flush()
    rows = session.execute(select(SourceFile.disposition, func.count()).where(SourceFile.import_batch_id == bid)
        .group_by(SourceFile.disposition)).all()
    counts = dict(rows)
    if counts.get("pending", 0) or sum(counts.values()) != batch.expected_units:
        raise ImportConflict("batch_incomplete")
    batch.status = "complete"
    return counts


def exclude_record(session: Session, record_id: str) -> None:
    aid = session.scalar(select(SourceRecord.source_account_id).where(SourceRecord.id == record_id))
    account = _lock_account(session, aid)
    record = session.get(SourceRecord, record_id, populate_existing=True)
    if not record.excluded:
        record.excluded = True
        account.policy_epoch += 1
        account.corpus_epoch += 1
        session.add(VaultChange(id=str(uuid4()), account_id=aid, record_id=record_id,
            corpus_epoch=account.corpus_epoch, kind="record_excluded"))
        session.flush()
