"""Typed, evidence-backed interpretations over the existing derivative store.

This module does not infer claims or declare them true. Callers supply an
interpretation and exact Unicode character spans; owner corrections/rejection
and account freshness use the common derivative boundary. No new graph store.
"""
from dataclasses import asdict, dataclass, fields
from datetime import datetime, timezone
from hashlib import sha256
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.privacy.derivatives import _STATEMENT_WRITE_TOKEN, publish_artifact, read_artifact, read_historical_artifact
from littleinfinity.storage.identity import Entity
from littleinfinity.storage.knowledge import StatementIndex
from littleinfinity.storage.vault import ArtifactDependency, ArtifactEvidence, DerivedArtifact, SourceEvidence, SourceRecord, VaultConflict, lock_account


KINDS = frozenset({"preference", "belief", "goal", "interest", "decision", "event", "relationship"})


@dataclass(frozen=True)
class EvidenceSpan:
    evidence_id: str
    start: int
    end: int
    quote: str


@dataclass(frozen=True)
class Statement:
    kind: str
    subject_id: str
    predicate: str
    value: str
    object_entity_id: str | None = None
    certainty: str = "tentative"
    valid_from: str | None = None
    valid_until: str | None = None


def _validate(statement: Statement) -> None:
    if statement.kind not in KINDS or statement.certainty not in {"tentative", "explicit", "owner_confirmed"}:
        raise VaultConflict("statement_invalid_kind_or_certainty")
    if any(not isinstance(v, str) or not v.strip() or "\x00" in v or len(v) > bound
           for v, bound in ((statement.subject_id, 36), (statement.predicate, 128), (statement.value, 4096))):
        raise VaultConflict("statement_invalid_fields")
    if statement.object_entity_id is not None and (not isinstance(statement.object_entity_id,str)
            or not statement.object_entity_id or len(statement.object_entity_id)>36 or '\x00' in statement.object_entity_id):
        raise VaultConflict('statement_invalid_object_entity')
    dates = []
    for value in (statement.valid_from, statement.valid_until):
        try:
            parsed = datetime.fromisoformat(value) if value is not None else None
            if parsed is not None and parsed.utcoffset() is None:
                raise ValueError()
        except (ValueError, TypeError):
            raise VaultConflict("statement_invalid_time") from None
        dates.append(parsed)
    if all(d is not None for d in dates) and dates[1] < dates[0]:
        raise VaultConflict("statement_invalid_interval")


def publish_statement(session: Session, account_id: str, *, statement: Statement,
                      spans: tuple[EvidenceSpan, ...], recipe: str, work_key: str,
                      expected_policy_epoch: int, expected_corpus_epoch: int,
                      predecessor_id: str | None = None, owner_confirmed: bool = False) -> str:
    """Publish an attributed interpretation; caller authenticates owner actions.

    A predecessor expresses interpretation history, not replacement of evidence.
    Contradictory statements have separate work keys and remain independent.
    """
    _validate(statement)
    lock_account(session, account_id)
    if statement.certainty == "owner_confirmed" and not owner_confirmed:
        raise VaultConflict("statement_confirmation_required")
    if not spans or len(spans) > 100:
        raise VaultConflict("statement_evidence_required")
    for entity_id in (statement.subject_id, statement.object_entity_id):
        if entity_id is not None:
            entity = session.get(Entity, entity_id)
            if entity is None or entity.account_id != account_id:
                raise VaultConflict("statement_entity_outside_scope")
    for span in spans:
        if (not isinstance(span,EvidenceSpan) or not isinstance(span.evidence_id,str) or not span.evidence_id
                or len(span.evidence_id)>36 or '\x00' in span.evidence_id or not isinstance(span.quote,str)
                or type(span.start) is not int or type(span.end) is not int or not 0<=span.start<span.end):
            raise VaultConflict('statement_invalid_span')
        evidence = session.scalar(select(SourceEvidence).join(SourceRecord,
            SourceRecord.id == SourceEvidence.source_record_id).where(
                SourceEvidence.id == span.evidence_id, SourceRecord.source_account_id == account_id,
                SourceRecord.excluded.is_(False), SourceEvidence.revision > 0,
                SourceEvidence.revision == SourceRecord.active_revision))
        if (evidence is None or not evidence.text or type(span.start) is not int or type(span.end) is not int
                or not 0 <= span.start < span.end <= len(evidence.text)
                or evidence.text[span.start:span.end] != span.quote):
            raise VaultConflict("statement_span_not_in_current_evidence")
    parents = ()
    if predecessor_id is not None:
        if not isinstance(predecessor_id,str) or not predecessor_id or len(predecessor_id)>36 or '\x00' in predecessor_id:
            raise VaultConflict('statement_predecessor_not_eligible')
        prior = read_historical_artifact(session, account_id, predecessor_id)
        if prior is None or prior.kind != "knowledge_statement":
            raise VaultConflict("statement_predecessor_not_eligible")
        try:old = asdict(validate_retained_statement(session,prior))
        except VaultConflict:raise VaultConflict('statement_predecessor_not_eligible') from None
        if (old["subject_id"], old["kind"], old["predicate"]) != (
                statement.subject_id, statement.kind, statement.predicate):
            raise VaultConflict("statement_predecessor_mismatch")
        parents = (predecessor_id,)
    payload = json.dumps({"format": "knowledge-statement-v1", "statement": asdict(statement),
        "spans": [asdict(span) for span in sorted(set(spans), key=lambda s: (s.evidence_id, s.start, s.end, s.quote))],
        "predecessor_id": predecessor_id, "interpretation": True}, ensure_ascii=False, sort_keys=True)
    artifact_id = publish_artifact(session, account_id, kind="knowledge_statement", payload=payload,
        recipe=recipe, work_key=work_key, expected_policy_epoch=expected_policy_epoch,
        expected_corpus_epoch=expected_corpus_epoch, evidence_ids=tuple({s.evidence_id for s in spans}),
        parent_ids=parents,_statement_token=_STATEMENT_WRITE_TOKEN,_history_parent_ids=parents)
    _store_index(session, session.get(DerivedArtifact,artifact_id), statement)
    return artifact_id


def read_statement(session: Session, account_id: str, artifact_id: str, *, include_history: bool=False) -> dict | None:
    reader=read_historical_artifact if include_history else read_artifact
    artifact = reader(session, account_id, artifact_id)
    if artifact is None or artifact.kind != "knowledge_statement":
        return None
    try:validate_retained_statement(session,artifact)
    except VaultConflict:return None
    result={"id": artifact.id, **json.loads(artifact.payload)}
    if include_history:
        from littleinfinity.storage.vault import SourceAccount
        account=session.get(SourceAccount,account_id)
        result['analysis_state']='current' if artifact.corpus_epoch==account.corpus_epoch else 'historical'
    return result


def _utc(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value).astimezone(timezone.utc) if value is not None else None


def _store_index(session: Session, artifact: DerivedArtifact, statement: Statement) -> bool:
    fields={**asdict(statement), 'account_id':artifact.account_id,
        'valid_from':_utc(statement.valid_from),'valid_until':_utc(statement.valid_until),
        'payload_sha256':sha256(artifact.payload.encode()).hexdigest()}
    row=session.get(StatementIndex,artifact.id)
    if row is None:
        session.add(StatementIndex(artifact_id=artifact.id,**fields))
        session.flush()
        return True
    def comparable(value):
        if isinstance(value,datetime):
            return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        return value
    if all(comparable(getattr(row,key))==value for key,value in fields.items()):return False
    for key,value in fields.items():setattr(row,key,value)
    from littleinfinity.storage.vault import now
    row.indexed_at=now()
    session.flush()
    return True


def rebuild_statement_index(session: Session, account_id: str, *, after_id: str='', limit: int=50) -> dict:
    """Rebuild a bounded page from retained validated envelopes, without AI.

    Includes historical/rejected artifacts for faithful indexing; retrieval still
    applies current account epochs and rejection. Advance cursor after commit.
    """
    if type(limit) is not int or not 1<=limit<=100 or not isinstance(after_id,str) or len(after_id)>36:
        raise VaultConflict('invalid_statement_index_bounds')
    lock_account(session,account_id)
    rows=session.scalars(select(DerivedArtifact).where(DerivedArtifact.account_id==account_id,
        DerivedArtifact.kind=='knowledge_statement',DerivedArtifact.id>after_id)
        .order_by(DerivedArtifact.id).limit(limit)).all()
    changed=0
    for artifact in rows:
        statement=validate_retained_statement(session,artifact)
        changed+=int(_store_index(session,artifact,statement))
    session.flush()
    return {'scanned':len(rows),'indexed':changed,'last_id':rows[-1].id if rows else after_id}


def validate_retained_statement(session: Session, artifact: DerivedArtifact) -> Statement:
    """Validate a historical envelope without making it currently eligible."""
    try:
        if len(artifact.payload)>65536:raise ValueError()
        data=json.loads(artifact.payload)
        if set(data)!={'format','interpretation','statement','spans','predecessor_id'}:raise ValueError()
        if data.get('format')!='knowledge-statement-v1' or data.get('interpretation') is not True:
            raise ValueError()
        if set(data['statement'])!={field.name for field in fields(Statement)}:raise ValueError()
        statement=Statement(**data['statement']);_validate(statement)
        spans=tuple(EvidenceSpan(**value) for value in data['spans'])
        predecessor=data['predecessor_id']
        if predecessor is not None and (not isinstance(predecessor,str) or not predecessor or len(predecessor)>36 or '\x00' in predecessor):
            raise ValueError()
    except (TypeError,KeyError,ValueError,AttributeError,RecursionError):
        raise VaultConflict('invalid_retained_statement_envelope') from None
    if not spans or len(spans)>100:raise VaultConflict('statement_evidence_required')
    for eid in (statement.subject_id,statement.object_entity_id):
        if eid is not None and session.scalar(select(Entity.id).where(Entity.id==eid,Entity.account_id==artifact.account_id)) is None:
            raise VaultConflict('retained_statement_entity_outside_scope')
    supported=set(session.scalars(select(ArtifactEvidence.evidence_id).where(ArtifactEvidence.artifact_id==artifact.id)))
    for span in spans:
        if not isinstance(span.evidence_id,str) or not span.evidence_id or len(span.evidence_id)>36 or '\x00' in span.evidence_id or not isinstance(span.quote,str):
            raise VaultConflict('invalid_retained_statement_span')
        evidence=session.scalar(select(SourceEvidence).join(SourceRecord,SourceRecord.id==SourceEvidence.source_record_id)
            .where(SourceEvidence.id==span.evidence_id,SourceRecord.source_account_id==artifact.account_id))
        if (span.evidence_id not in supported or evidence is None or evidence.text is None
                or type(span.start) is not int or type(span.end) is not int
                or not 0<=span.start<span.end<=len(evidence.text) or evidence.text[span.start:span.end]!=span.quote):
            raise VaultConflict('retained_statement_support_changed')
    if predecessor is not None and session.scalar(select(ArtifactDependency.parent_id).where(
            ArtifactDependency.child_id==artifact.id,ArtifactDependency.parent_id==predecessor)) is None:
        raise VaultConflict('retained_statement_predecessor_changed')
    return statement
