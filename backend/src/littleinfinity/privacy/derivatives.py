"""Fail-closed derivative publication and rejection, using coarse account epochs.

These functions do not extract knowledge. Payloads are synthetic/manual until a
validated extractor is enabled. Caller owns transaction boundaries.
"""
from uuid import uuid5, NAMESPACE_URL
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.storage.vault import VaultConflict as ImportConflict, lock_account as _lock_account
from littleinfinity.storage.vault import (
    ArtifactDependency, ArtifactEvidence, DerivedArtifact, SourceEvidence, SourceRecord,
)

_STATEMENT_WRITE_TOKEN = object()


def read_artifact(session: Session, account_id: str, artifact_id: str) -> DerivedArtifact | None:
    from littleinfinity.storage.database import assert_database_ready
    assert_database_ready(session.connection())
    from littleinfinity.storage.vault import SourceAccount
    session.flush()
    # One SQL statement sees a consistent policy/corpus snapshot.
    return session.scalar(select(DerivedArtifact).join(SourceAccount, SourceAccount.id == DerivedArtifact.account_id)
        .where(DerivedArtifact.id == artifact_id, DerivedArtifact.account_id == account_id,
            DerivedArtifact.rejected.is_(False), DerivedArtifact.policy_epoch == SourceAccount.policy_epoch,
            DerivedArtifact.corpus_epoch == SourceAccount.corpus_epoch).execution_options(populate_existing=True))


def publish_artifact(session: Session, account_id: str, *, kind: str, payload: str, recipe: str,
                     expected_policy_epoch: int, expected_corpus_epoch: int,
                     evidence_ids: tuple[str, ...], parent_ids: tuple[str, ...] = (), work_key: str = "primary",
                     _statement_token: object | None = None) -> str:
    if kind == 'knowledge_statement' and _statement_token is not _STATEMENT_WRITE_TOKEN:
        raise ImportConflict('use_typed_statement_publication')
    account = _lock_account(session, account_id)
    if (account.policy_epoch, account.corpus_epoch) != (expected_policy_epoch, expected_corpus_epoch):
        raise ImportConflict("derivation_inputs_changed")
    if (not kind or len(kind)>64 or not recipe or len(recipe)>128 or len(payload)>65536 or not work_key or len(work_key)>255
            or not (evidence_ids or parent_ids) or len(evidence_ids)+len(parent_ids)>1000):
        raise ImportConflict("invalid_derivation")
    for parent in set(parent_ids):
        if read_artifact(session, account_id, parent) is None:
            raise ImportConflict("parent_not_eligible")
    for eid in set(evidence_ids):
        valid = session.scalar(select(SourceEvidence.id).join(SourceRecord, SourceRecord.id == SourceEvidence.source_record_id)
            .where(SourceEvidence.id == eid, SourceRecord.source_account_id == account_id,
                SourceRecord.excluded.is_(False), SourceEvidence.revision > 0,
                SourceEvidence.revision == SourceRecord.active_revision))
        if valid is None:
            raise ImportConflict("evidence_not_eligible")
    rejected = session.scalar(select(DerivedArtifact.id).where(DerivedArtifact.account_id == account_id,
        DerivedArtifact.rejected.is_(True), DerivedArtifact.kind == kind, DerivedArtifact.payload == payload).limit(1))
    if rejected:
        raise ImportConflict("interpretation_rejected")
    aid = str(uuid5(NAMESPACE_URL, json.dumps([account_id, kind, recipe, work_key, expected_policy_epoch,
        expected_corpus_epoch, sorted(set(evidence_ids)), sorted(set(parent_ids))])))
    existing = session.get(DerivedArtifact, aid)
    if existing:
        if existing.payload != payload:
            raise ImportConflict("derivation_key_conflict")
        return aid
    session.add(DerivedArtifact(id=aid, account_id=account_id, kind=kind, payload=payload, recipe=recipe,work_key=work_key,
        policy_epoch=account.policy_epoch, corpus_epoch=account.corpus_epoch))
    session.flush()
    session.add_all(ArtifactEvidence(artifact_id=aid, evidence_id=eid) for eid in set(evidence_ids))
    # Only edges into a new child may be created, so lineage cannot become cyclic.
    session.add_all(ArtifactDependency(parent_id=pid, child_id=aid) for pid in set(parent_ids))
    session.flush()
    return aid


def reject_artifact(session: Session, account_id: str, artifact_id: str) -> None:
    account = _lock_account(session, account_id)
    artifact = session.scalar(select(DerivedArtifact).where(DerivedArtifact.id == artifact_id,
        DerivedArtifact.account_id == account_id).execution_options(populate_existing=True))
    if artifact is None:
        raise ImportConflict("artifact_missing")
    if not artifact.rejected:
        artifact.rejected = True
        # Conservatively invalidate every account derivative now, including
        # descendants not yet visited by a background dependency traversal.
        account.corpus_epoch += 1
        session.flush()
