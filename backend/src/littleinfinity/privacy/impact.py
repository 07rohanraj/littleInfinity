"""Content-free dependency impact before record erasure or correction.

This is discovery, not an erasure executor or authorization token. The caller
owns the transaction; a future executor must reacquire all affected account
guards in sorted order and revalidate its inputs, including identity closure.
Offline exports/backups require the independent restore journal as well.
"""
from dataclasses import asdict, dataclass

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from littleinfinity.storage.identity import Entity, EntityAlias, IdentityResolution, ResolutionEvidence, SourceIdentity
from littleinfinity.storage.models import Job
from littleinfinity.storage.processing import BatchObservation, ProcessingUnit
from littleinfinity.storage.vault import (
    ArtifactDependency, ArtifactEvidence, DerivedArtifact, EvidenceChunk, SourceEvidence,
    ImportBatch, SourceFile, SourceRecord, VaultConflict, lock_account,
)


@dataclass(frozen=True)
class RecordImpact:
    account_id: str
    record_id: str
    policy_epoch: int
    corpus_epoch: int
    evidence_ids: tuple[str, ...]
    artifact_ids: tuple[str, ...]
    source_file_ids: tuple[str, ...]
    evidence_without_observation_ids: tuple[str, ...]
    shared_source_file_ids: tuple[str, ...]
    identity_resolution_ids: tuple[str, ...]
    potentially_affected_account_ids: tuple[str, ...]
    alias_count: int
    source_binding_count: int
    chunk_count: int
    processing_unit_count: int
    active_import_job_count: int
    unmapped_live_unit_count: int
    orphan_terminal_unit_count: int
    logical_raw_bytes: int
    advisory_only: bool = True
    independent_backup_reconciliation_required: bool = True

    def summary(self) -> dict:
        return asdict(self)


def record_impact(session: Session, account_id: str, record_id: str, *, node_limit: int = 1000) -> RecordImpact:
    if type(node_limit) is not int or not 1 <= node_limit <= 10000:
        raise VaultConflict('invalid_impact_limit')
    account = lock_account(session, account_id)
    session.flush()
    record = session.scalar(select(SourceRecord).where(SourceRecord.id == record_id,
        SourceRecord.source_account_id == account_id))
    if record is None:
        raise VaultConflict('impact_record_unavailable')

    def bounded(values):
        result=set(values)
        if len(result)>node_limit:raise VaultConflict('impact_limit_exceeded')
        return result

    evidence = bounded(session.scalars(select(SourceEvidence.id).where(
        SourceEvidence.source_record_id == record_id).limit(node_limit+1)))
    artifacts = bounded(session.scalars(select(ArtifactEvidence.artifact_id).where(
        ArtifactEvidence.evidence_id.in_(evidence)).distinct().limit(node_limit+1)))
    frontier = artifacts.copy()
    while frontier:
        children = bounded(session.scalars(select(ArtifactDependency.child_id).where(
            ArtifactDependency.parent_id.in_(frontier)).distinct().limit(node_limit+1)))
        frontier = children-artifacts
        artifacts = bounded(artifacts|children)
    files = bounded(session.scalars(select(BatchObservation.source_file_id).where(
        BatchObservation.evidence_id.in_(evidence)).distinct().limit(node_limit+1)))
    observed = set(session.scalars(select(BatchObservation.evidence_id).where(
        BatchObservation.evidence_id.in_(evidence)).distinct()))
    shared = bounded(session.scalars(select(BatchObservation.source_file_id).where(
        BatchObservation.source_file_id.in_(files), BatchObservation.evidence_id.not_in(evidence))
        .distinct().limit(node_limit+1)))
    resolutions = bounded(session.scalars(select(ResolutionEvidence.resolution_id).where(
        ResolutionEvidence.evidence_id.in_(evidence)).distinct().limit(node_limit+1)))
    alias_entities = bounded(session.scalars(select(EntityAlias.entity_id).where(
        EntityAlias.evidence_id.in_(evidence)).distinct().limit(node_limit+1)))
    # Alias-based accepted matches may have no direct ResolutionEvidence row.
    # Discover their identity component conservatively rather than overlook it.
    entities = alias_entities.copy()
    if resolutions:
        for edge in session.scalars(select(IdentityResolution).where(IdentityResolution.id.in_(resolutions))):
            entities.update((edge.left_id,edge.right_id))
    entities = bounded(entities)
    frontier = entities.copy()
    while frontier:
        edges = session.scalars(select(IdentityResolution).where(or_(
            IdentityResolution.left_id.in_(frontier), IdentityResolution.right_id.in_(frontier))).limit(node_limit+1)).all()
        if len(edges)>node_limit:raise VaultConflict('impact_limit_exceeded')
        resolutions = bounded(resolutions|{edge.id for edge in edges})
        discovered = {value for edge in edges for value in (edge.left_id,edge.right_id)}
        frontier = discovered-entities
        entities = bounded(entities|discovered)
    affected_accounts = {account_id}
    affected_accounts.update(session.scalars(select(Entity.account_id).where(Entity.id.in_(entities))))
    affected_accounts.update(session.scalars(select(DerivedArtifact.account_id).where(DerivedArtifact.id.in_(artifacts))))
    batches = select(SourceFile.import_batch_id).where(SourceFile.id.in_(files))
    count = lambda stmt: session.scalar(stmt) or 0
    return RecordImpact(account_id, record_id, account.policy_epoch, account.corpus_epoch,
        tuple(sorted(evidence)),tuple(sorted(artifacts)),tuple(sorted(files)),tuple(sorted(evidence-observed)),tuple(sorted(shared)),
        tuple(sorted(resolutions)),tuple(sorted(affected_accounts)),
        count(select(func.count()).select_from(EntityAlias).where(EntityAlias.evidence_id.in_(evidence))),
        count(select(func.count()).select_from(SourceIdentity).where(SourceIdentity.account_id==account_id,
            SourceIdentity.source_key==record.source_record_key)),
        count(select(func.count()).select_from(EvidenceChunk).where(EvidenceChunk.evidence_id.in_(evidence))),
        count(select(func.count()).select_from(ProcessingUnit).where(ProcessingUnit.evidence_id.in_(evidence))),
        count(select(func.count()).select_from(Job).where(Job.scope_type=='import_batch',Job.scope_id.in_(batches),
            Job.status.in_(('pending','running')))),
        count(select(func.count()).select_from(SourceFile).join(ImportBatch,ImportBatch.id==SourceFile.import_batch_id)
            .where(ImportBatch.source_account_id==account_id,SourceFile.raw_bytes.is_not(None))),
        count(select(func.count()).select_from(SourceFile).join(ImportBatch,ImportBatch.id==SourceFile.import_batch_id)
            .where(ImportBatch.source_account_id==account_id,SourceFile.disposition.in_(('imported_new','observed_unchanged')),
                ~select(BatchObservation.source_file_id).where(BatchObservation.source_file_id==SourceFile.id).exists())),
        count(select(func.sum(func.length(SourceEvidence.raw_bytes))).where(SourceEvidence.id.in_(evidence))))
