"""Resolve current supporting record IDs for retrieval fusion.

Historical predecessor links explain evolution; they add no independent support.
Record IDs identify provenance, not independent authors or corroboration. Identical
text in distinct records is not automatically deduplicated by this traversal.
"""
import json
from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.intelligence.statements import validate_retained_statement
from littleinfinity.privacy.derivatives import read_artifact
from littleinfinity.storage.database import assert_database_ready
from littleinfinity.storage.vault import ArtifactDependency,ArtifactEvidence,SourceAccount,SourceEvidence,SourceRecord,VaultConflict


def support_record_ids(session: Session,account_id: str,artifact_id: str,*,node_limit: int=1000) -> tuple[str,...]:
    assert_database_ready(session.connection())
    if type(node_limit) is not int or not 1<=node_limit<=10000:raise VaultConflict('invalid_support_bounds')
    session.flush()
    account=session.scalar(select(SourceAccount).where(SourceAccount.id==account_id)
        .with_for_update(read=True).execution_options(populate_existing=True))
    if account is None:raise VaultConflict('support_scope_unavailable')
    pending=[artifact_id];visited=set();origins=set();scheduled={artifact_id}
    while pending:
        current=pending.pop()
        if current in visited:continue
        visited.add(current)
        if len(visited)+len(origins)>node_limit:raise VaultConflict('support_graph_limit_exceeded')
        artifact=read_artifact(session,account_id,current)
        if artifact is None:raise VaultConflict('support_not_current')
        predecessor=None
        if artifact.kind=='knowledge_statement':
            validate_retained_statement(session,artifact)
            predecessor=json.loads(artifact.payload)['predecessor_id']
        rows=session.execute(select(SourceRecord.id,SourceRecord.source_account_id,SourceRecord.excluded,
            SourceRecord.active_revision,SourceEvidence.revision).select_from(ArtifactEvidence)
            .join(SourceEvidence,SourceEvidence.id==ArtifactEvidence.evidence_id)
            .join(SourceRecord,SourceRecord.id==SourceEvidence.source_record_id)
            .where(ArtifactEvidence.artifact_id==current).limit(node_limit+1)).all()
        if len(rows)>node_limit:raise VaultConflict('support_graph_limit_exceeded')
        for row in rows:
            if row.source_account_id!=account_id or row.excluded or row.revision<=0 or row.revision!=row.active_revision:
                raise VaultConflict('support_evidence_not_eligible')
            origins.add(row.id)
        parents=session.scalars(select(ArtifactDependency.parent_id).where(
            ArtifactDependency.child_id==current).limit(node_limit+1)).all()
        if len(parents)>node_limit or len(visited)+len(origins)>node_limit:
            raise VaultConflict('support_graph_limit_exceeded')
        new_parents={parent for parent in parents if parent!=predecessor and parent not in scheduled}
        scheduled.update(new_parents)
        if len(scheduled)+len(origins)>node_limit:
            raise VaultConflict('support_graph_limit_exceeded')
        pending.extend(sorted(new_parents))
    if not origins:raise VaultConflict('support_evidence_missing')
    return tuple(sorted(origins))
