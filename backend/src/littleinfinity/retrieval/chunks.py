"""Version-one character chunks; exact offsets always refer to original text.

4000 Unicode characters, 256 overlap. This is a lexical baseline, not a claim
about model token limits. Future embedding recipes must tokenize independently.
"""
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from littleinfinity.storage.vault import EvidenceChunk, SourceEvidence, SourceRecord, VaultConflict, lock_account


def replace_chunks(session: Session, evidence: SourceEvidence) -> int:
    """Internal: caller already holds the evidence account guard."""
    session.execute(delete(EvidenceChunk).where(EvidenceChunk.evidence_id == evidence.id))
    body = evidence.text or ""
    count = 0
    for start in range(0, len(body), 3744):
        end = min(start + 4000, len(body))
        session.add(EvidenceChunk(evidence_id=evidence.id, ordinal=count, start_char=start,
                                 end_char=end, text=body[start:end]))
        count += 1
        if end == len(body):
            break
    session.flush()
    return count


def rebuild_chunks(session: Session, account_id: str, *, after_id: str = "", limit: int = 50) -> dict:
    """Bounded resumable rebuild after source disconnect, under account lock.

    Advance last_id only after caller commits. Concurrent new imports generate
    their own chunks, so additions behind this lexical UUID cursor are safe.
    """
    if type(limit) is not int or not 1 <= limit <= 100:
        raise VaultConflict("invalid_chunk_rebuild_limit")
    lock_account(session, account_id)
    rows = session.scalars(select(SourceEvidence).join(SourceRecord,
        SourceRecord.id == SourceEvidence.source_record_id).where(SourceRecord.source_account_id == account_id,
        SourceRecord.source_kind == "document", SourceRecord.excluded.is_(False), SourceEvidence.revision > 0,
        SourceEvidence.revision == SourceRecord.active_revision, SourceEvidence.id > after_id)
        .order_by(SourceEvidence.id).limit(limit)).all()
    count = sum(replace_chunks(session, evidence) for evidence in rows)
    return {"evidence_count": len(rows), "chunk_count": count, "last_id": rows[-1].id if rows else after_id}
