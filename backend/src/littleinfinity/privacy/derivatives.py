"""Fail-closed derivative publication and rejection, using coarse account epochs.

These functions do not extract knowledge. Payloads are synthetic/manual until a
validated extractor is enabled. Caller owns transaction boundaries.
"""
from uuid import uuid5, NAMESPACE_URL
import json

from sqlalchemy import or_, select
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


def read_historical_artifact(session: Session, account_id: str, artifact_id: str, *, node_limit: int=1000) -> DerivedArtifact | None:
    """Explicit historical view under current policy and complete lineage checks.

    A shared account guard prevents rejection/exclusion changing between the
    metadata and source checks. Earlier corpus versions remain historical, never
    eligible as ordinary current summary inputs through this function.
    """
    from littleinfinity.storage.database import assert_database_ready
    from littleinfinity.storage.vault import SourceAccount
    assert_database_ready(session.connection())
    if type(node_limit) is not int or not 1<=node_limit<=10000:
        raise ImportConflict('invalid_history_bounds')
    session.flush()
    account=session.scalar(select(SourceAccount).where(SourceAccount.id==account_id)
        .with_for_update(read=True).execution_options(populate_existing=True))
    if account is None:return None
    root=session.scalar(select(DerivedArtifact).where(DerivedArtifact.id==artifact_id,
        DerivedArtifact.account_id==account_id,DerivedArtifact.rejected.is_(False),
        DerivedArtifact.policy_epoch==account.policy_epoch,DerivedArtifact.corpus_epoch<=account.corpus_epoch)
        .execution_options(populate_existing=True))
    if root is None:return None
    lineage=select(DerivedArtifact.id.label('id')).where(DerivedArtifact.id==artifact_id).cte('history_lineage',recursive=True)
    lineage=lineage.union(select(ArtifactDependency.parent_id).join(lineage,ArtifactDependency.child_id==lineage.c.id))
    ids=tuple(session.scalars(select(lineage.c.id).limit(node_limit+1)))
    if len(ids)>node_limit:raise ImportConflict('history_lineage_limit_exceeded')
    metadata=session.execute(select(DerivedArtifact.id,DerivedArtifact.account_id,DerivedArtifact.rejected,
        DerivedArtifact.policy_epoch,DerivedArtifact.corpus_epoch).where(DerivedArtifact.id.in_(ids))).all()
    if len(metadata)!=len(ids) or any(row.account_id!=account_id or row.rejected
            or row.policy_epoch!=account.policy_epoch or row.corpus_epoch>account.corpus_epoch for row in metadata):return None
    blocked=session.scalar(select(ArtifactEvidence.artifact_id).join(SourceEvidence,
        SourceEvidence.id==ArtifactEvidence.evidence_id).join(SourceRecord,SourceRecord.id==SourceEvidence.source_record_id)
        .where(ArtifactEvidence.artifact_id.in_(ids),or_(SourceRecord.excluded.is_(True),
            SourceRecord.source_account_id.is_(None),SourceRecord.source_account_id!=account_id,
            SourceEvidence.revision<=0)).limit(1))
    return None if blocked is not None else root


def publish_artifact(session: Session, account_id: str, *, kind: str, payload: str, recipe: str,
                     expected_policy_epoch: int, expected_corpus_epoch: int,
                     evidence_ids: tuple[str, ...], parent_ids: tuple[str, ...] = (), work_key: str = "primary",
                     _statement_token: object | None = None, _history_parent_ids: tuple[str, ...] = ()) -> str:
    if kind == 'knowledge_statement' and _statement_token is not _STATEMENT_WRITE_TOKEN:
        raise ImportConflict('use_typed_statement_publication')
    history=set(_history_parent_ids)
    if history and (kind!='knowledge_statement' or _statement_token is not _STATEMENT_WRITE_TOKEN or not history.issubset(parent_ids)):
        raise ImportConflict('invalid_historical_parent_context')
    account = _lock_account(session, account_id)
    if (account.policy_epoch, account.corpus_epoch) != (expected_policy_epoch, expected_corpus_epoch):
        raise ImportConflict("derivation_inputs_changed")
    if (not kind or len(kind)>64 or not recipe or len(recipe)>128 or len(payload)>65536 or not work_key or len(work_key)>255
            or not (evidence_ids or parent_ids) or len(evidence_ids)+len(parent_ids)>1000):
        raise ImportConflict("invalid_derivation")
    for parent in set(parent_ids):
        reader=read_historical_artifact if parent in history else read_artifact
        if reader(session, account_id, parent) is None:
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
