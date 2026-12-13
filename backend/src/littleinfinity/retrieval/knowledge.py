"""Bounded structured lookup of typed interpretations, without graph inference.

This small projection uses the existing artifact account index. Promote hot
predicate/time filters to typed indexed columns when measured volume warrants
the planned knowledge-schema migration; do not add a graph service.
"""
import json
from hashlib import sha256
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from littleinfinity.intelligence.statements import KINDS, validate_retained_statement
from littleinfinity.storage.database import assert_database_ready
from littleinfinity.storage.knowledge import StatementIndex
from littleinfinity.storage.vault import DerivedArtifact, SourceAccount, VaultConflict
from littleinfinity.privacy.derivatives import read_historical_artifact


def find_statements(session: Session, account_id: str, *, kind: str | None = None,
                    entity_id: str | None = None, limit: int = 20, include_history: bool=False) -> list[dict]:
    assert_database_ready(session.connection())
    if type(limit) is not int or not 1 <= limit <= 50 or (kind is not None and kind not in KINDS):
        raise ValueError("invalid_knowledge_query")
    if entity_id is not None and (not isinstance(entity_id, str) or not entity_id or len(entity_id) > 36):
        raise ValueError("invalid_knowledge_entity")
    if include_history:
        session.flush()
        account=session.scalar(select(SourceAccount).where(SourceAccount.id==account_id)
            .with_for_update(read=True).execution_options(populate_existing=True))
        if account is None:return []
    query = select(DerivedArtifact).join(SourceAccount, SourceAccount.id == DerivedArtifact.account_id).where(
        DerivedArtifact.account_id == account_id, DerivedArtifact.kind == "knowledge_statement",
        DerivedArtifact.rejected.is_(False), DerivedArtifact.policy_epoch == SourceAccount.policy_epoch,
        DerivedArtifact.corpus_epoch <= SourceAccount.corpus_epoch if include_history else
            DerivedArtifact.corpus_epoch == SourceAccount.corpus_epoch)
    indexed=query.join(StatementIndex,StatementIndex.artifact_id==DerivedArtifact.id)
    if kind is not None:indexed=indexed.where(StatementIndex.kind==kind)
    if entity_id is not None:indexed=indexed.where(or_(StatementIndex.subject_id==entity_id,StatementIndex.object_entity_id==entity_id))
    scan_limit=500 if include_history else limit
    indexed_rows=list(session.execute(indexed.add_columns(StatementIndex.payload_sha256)
        .order_by(DerivedArtifact.id).limit(scan_limit+1).execution_options(populate_existing=True)))
    more_indexed=len(indexed_rows)>scan_limit
    rows=[row for row,digest in indexed_rows[:scan_limit]
        if sha256(row.payload.encode()).hexdigest()==digest]
    legacy=list(session.scalars(query.outerjoin(StatementIndex,StatementIndex.artifact_id==DerivedArtifact.id)
        .where(StatementIndex.artifact_id.is_(None)).order_by(DerivedArtifact.id).limit(501)))
    if len(legacy)>500:raise VaultConflict('knowledge_index_backfill_required')
    # Never cast legacy payloads in SQL: one malformed historical row must not
    # abort the transaction or hide every valid statement in the account.
    for row in legacy:
        try:statement=validate_retained_statement(session,row)
        except VaultConflict:continue
        if kind is not None and statement.kind!=kind:continue
        if entity_id is not None and entity_id not in (statement.subject_id,statement.object_entity_id):continue
        rows.append(row)
    result=[]
    for row in sorted(rows,key=lambda value:value.id):
        if include_history and read_historical_artifact(session,account_id,row.id) is None:continue
        try:
            data=json.loads(row.payload)
            if not isinstance(data,dict) or data.get('format')!='knowledge-statement-v1':continue
        except (ValueError,TypeError,RecursionError):continue
        item={**data,'id':row.id}
        if include_history:
            account=session.get(SourceAccount,account_id)
            item['analysis_state']='current' if row.corpus_epoch==account.corpus_epoch else 'historical'
        result.append(item)
        if len(result)==limit:break
    if include_history and len(result)<limit and more_indexed:
        raise VaultConflict('history_lineage_limit_exceeded')
    return result


def relationship_neighborhood(session: Session, account_id: str, entity_id: str, limit: int = 20) -> list[dict]:
    """One-hop attributed edges, including tentative candidates as labelled.

    Identity resolutions remain separate reversible views; no silent merges or
    transitive inferred personal relationships occur here.
    """
    return find_statements(session, account_id, kind="relationship", entity_id=entity_id, limit=limit)
