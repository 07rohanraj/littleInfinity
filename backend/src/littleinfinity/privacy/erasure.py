"""Transactional live-store erasure for the current canonical document slice.

No original archive, private capture, offline export, WAL or backup is modified.
This is not a claim of complete media sanitization. No public route enables it.
Caller must authenticate the owner and commit/rollback the entire transaction;
personal rollout still requires the independent deletion/restore journal.
"""
from hashlib import sha256
import json
from typing import Literal

from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session

from littleinfinity.privacy.impact import record_impact
from littleinfinity.storage.processing import BatchObservation, ProcessingUnit
from littleinfinity.storage.knowledge import StatementIndex
from littleinfinity.storage.vault import (
    ArtifactDependency, ArtifactEvidence, DeletionMarker, DerivedArtifact, EvidenceChunk, ImportBatch,
    SourceEvidence, SourceFile, SourceRecord, VaultChange, VaultConflict, lock_account,
)


def source_key_digest(account_id: str, source_family: str, source_key: str) -> str:
    return sha256(json.dumps([account_id,source_family,source_key],ensure_ascii=False,
                            separators=(',',':')).encode()).hexdigest()


def erase_local_document(session: Session, account_id: str, record_id: str, *,
                         mode: Literal['minimal_marker','no_marker'],
                         expected_policy_epoch: int, expected_corpus_epoch: int) -> dict:
    """Erase the supported live-store slice atomically; caller commits it.

    Both modes leave external copies unchanged. The no-marker choice gives up
    recognition of later imports from those old copies. No default is selected.
    """
    # Keep even unexpected schema/driver failures atomic when callers catch an
    # exception and continue their outer transaction.
    connection=session.connection()
    if connection.dialect.name=='sqlite' and not connection.connection.driver_connection.in_transaction:
        # sqlite3 legacy transaction mode does not BEGIN for SELECT/SAVEPOINT.
        # Without an explicit outer BEGIN, RELEASE would commit the erasure.
        connection.exec_driver_sql('BEGIN')
    with session.begin_nested():
        return _erase_local_document(session,account_id,record_id,mode=mode,
            expected_policy_epoch=expected_policy_epoch,expected_corpus_epoch=expected_corpus_epoch)


def _erase_local_document(session: Session, account_id: str, record_id: str, *,
                         mode: Literal['minimal_marker','no_marker'],
                         expected_policy_epoch: int, expected_corpus_epoch: int) -> dict:
    """Explicit modes; no-marker erasure cannot recognize a later old reimport.

    Refuse shared containers, identity dependencies, non-document/legacy evidence
    and incomplete observation coverage until their separate erasure executors
    exist. All checks precede writes. No silent partial success.
    """
    if mode not in {'minimal_marker','no_marker'}:
        raise VaultConflict('invalid_erasure_mode')
    account=lock_account(session,account_id)
    if (account.policy_epoch,account.corpus_epoch)!=(expected_policy_epoch,expected_corpus_epoch):
        raise VaultConflict('erasure_inputs_changed')
    plan=record_impact(session,account_id,record_id)
    running_batch=session.scalar(select(ImportBatch.id).where(ImportBatch.source_account_id==account_id,
        ImportBatch.status=='running').limit(1))
    if running_batch:
        raise VaultConflict('erasure_requires_quiescent_imports')
    record=session.get(SourceRecord,record_id)
    legacy=session.scalar(select(SourceEvidence.id).where(SourceEvidence.id.in_(plan.evidence_ids),
        SourceEvidence.revision<=0).limit(1))
    if (record.source_kind!='document' or legacy or plan.source_binding_count or plan.alias_count or plan.identity_resolution_ids
            or plan.shared_source_file_ids or plan.evidence_without_observation_ids
            or plan.unmapped_live_unit_count or plan.orphan_terminal_unit_count
            or plan.potentially_affected_account_ids!=(account_id,)):
        raise VaultConflict('erasure_requires_dependency_reconciliation')
    digest=source_key_digest(account_id,account.provider,record.source_record_key)
    batches=tuple(session.scalars(select(SourceFile.import_batch_id).where(SourceFile.id.in_(plan.source_file_ids)).distinct()))
    # Advance policy before release so pre-existing batches/jobs cannot republish.
    account.policy_epoch+=1;account.corpus_epoch+=1
    session.flush()
    session.execute(delete(ArtifactDependency).where(or_(ArtifactDependency.parent_id.in_(plan.artifact_ids),
        ArtifactDependency.child_id.in_(plan.artifact_ids))))
    session.execute(delete(ArtifactEvidence).where(ArtifactEvidence.artifact_id.in_(plan.artifact_ids)))
    session.execute(delete(StatementIndex).where(StatementIndex.artifact_id.in_(plan.artifact_ids)))
    session.execute(delete(DerivedArtifact).where(DerivedArtifact.id.in_(plan.artifact_ids)))
    session.execute(delete(EvidenceChunk).where(EvidenceChunk.evidence_id.in_(plan.evidence_ids)))
    session.execute(delete(ProcessingUnit).where(ProcessingUnit.evidence_id.in_(plan.evidence_ids)))
    session.execute(delete(BatchObservation).where(BatchObservation.evidence_id.in_(plan.evidence_ids)))
    session.execute(delete(SourceFile).where(SourceFile.id.in_(plan.source_file_ids)))
    session.execute(update(ImportBatch).where(ImportBatch.id.in_(batches)).values(status='invalidated'))
    session.execute(delete(VaultChange).where(VaultChange.record_id==record_id))
    session.execute(delete(SourceEvidence).where(SourceEvidence.id.in_(plan.evidence_ids)))
    session.execute(delete(SourceRecord).where(SourceRecord.id==record_id))
    marker=session.get(DeletionMarker,(account_id,digest))
    if mode=='minimal_marker' and marker is None:
        session.add(DeletionMarker(account_id=account_id,source_key_digest=digest))
    elif mode=='no_marker' and marker is not None:
        session.delete(marker)
    session.flush()
    return {'state':'canonical_record_erased','mode':mode,'evidence_count':len(plan.evidence_ids),
            'artifact_count':len(plan.artifact_ids),'offline_copies_unchanged':True}
