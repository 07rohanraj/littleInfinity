"""Bounded structured lookup of typed interpretations, without graph inference.

This small projection uses the existing artifact account index. Promote hot
predicate/time filters to typed indexed columns when measured volume warrants
the planned knowledge-schema migration; do not add a graph service.
"""
import json
from sqlalchemy import JSON, case, cast, or_, select, type_coerce
from sqlalchemy.orm import Session

from littleinfinity.intelligence.statements import KINDS
from littleinfinity.storage.database import assert_database_ready
from littleinfinity.storage.vault import DerivedArtifact, SourceAccount


def find_statements(session: Session, account_id: str, *, kind: str | None = None,
                    entity_id: str | None = None, limit: int = 20) -> list[dict]:
    assert_database_ready(session.connection())
    if type(limit) is not int or not 1 <= limit <= 50 or (kind is not None and kind not in KINDS):
        raise ValueError("invalid_knowledge_query")
    if entity_id is not None and (not isinstance(entity_id, str) or not entity_id or len(entity_id) > 36):
        raise ValueError("invalid_knowledge_entity")
    typed_payload = case((DerivedArtifact.kind == "knowledge_statement", DerivedArtifact.payload), else_="{}")
    payload = (cast(typed_payload, JSON) if session.get_bind().dialect.name == "postgresql"
               else type_coerce(typed_payload, JSON))
    statement = payload["statement"]
    query = select(DerivedArtifact).join(SourceAccount, SourceAccount.id == DerivedArtifact.account_id).where(
        DerivedArtifact.account_id == account_id, DerivedArtifact.kind == "knowledge_statement",
        DerivedArtifact.rejected.is_(False), DerivedArtifact.policy_epoch == SourceAccount.policy_epoch,
        DerivedArtifact.corpus_epoch == SourceAccount.corpus_epoch)
    if kind is not None:
        query = query.where(statement["kind"].as_string() == kind)
    if entity_id is not None:
        query = query.where(or_(statement["subject_id"].as_string() == entity_id,
                                statement["object_entity_id"].as_string() == entity_id))
    return [{"id": row.id, **json.loads(row.payload)} for row in session.scalars(
        query.order_by(DerivedArtifact.id).limit(limit).execution_options(populate_existing=True))]


def relationship_neighborhood(session: Session, account_id: str, entity_id: str, limit: int = 20) -> list[dict]:
    """One-hop attributed edges, including tentative candidates as labelled.

    Identity resolutions remain separate reversible views; no silent merges or
    transitive inferred personal relationships occur here.
    """
    return find_statements(session, account_id, kind="relationship", entity_id=entity_id, limit=limit)
