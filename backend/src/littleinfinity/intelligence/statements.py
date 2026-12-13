"""Typed, evidence-backed interpretations over the existing derivative store.

This module does not infer claims or declare them true. Callers supply an
interpretation and exact Unicode character spans; owner corrections/rejection
and account freshness use the common derivative boundary. No new graph store.
"""
from dataclasses import asdict, dataclass
from datetime import datetime
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.privacy.derivatives import publish_artifact, read_artifact
from littleinfinity.storage.identity import Entity
from littleinfinity.storage.vault import SourceEvidence, SourceRecord, VaultConflict, lock_account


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
        prior = read_artifact(session, account_id, predecessor_id)
        if prior is None or prior.kind != "knowledge_statement":
            raise VaultConflict("statement_predecessor_not_eligible")
        old = json.loads(prior.payload)["statement"]
        if (old["subject_id"], old["kind"], old["predicate"]) != (
                statement.subject_id, statement.kind, statement.predicate):
            raise VaultConflict("statement_predecessor_mismatch")
        parents = (predecessor_id,)
    payload = json.dumps({"format": "knowledge-statement-v1", "statement": asdict(statement),
        "spans": [asdict(span) for span in sorted(set(spans), key=lambda s: (s.evidence_id, s.start, s.end, s.quote))],
        "predecessor_id": predecessor_id, "interpretation": True}, ensure_ascii=False, sort_keys=True)
    return publish_artifact(session, account_id, kind="knowledge_statement", payload=payload,
        recipe=recipe, work_key=work_key, expected_policy_epoch=expected_policy_epoch,
        expected_corpus_epoch=expected_corpus_epoch, evidence_ids=tuple({s.evidence_id for s in spans}),
        parent_ids=parents)


def read_statement(session: Session, account_id: str, artifact_id: str) -> dict | None:
    artifact = read_artifact(session, account_id, artifact_id)
    if artifact is None or artifact.kind != "knowledge_statement":
        return None
    return {"id": artifact.id, **json.loads(artifact.payload)}
