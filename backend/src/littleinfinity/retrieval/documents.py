"""Bounded literal document search over retained current evidence."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from littleinfinity.storage.vault import SourceAccount, SourceEvidence, SourceRecord


def _eligible(account_id: str):
    return (SourceRecord.source_account_id == account_id, SourceRecord.source_kind == "document",
            SourceRecord.excluded.is_(False), SourceEvidence.revision == SourceRecord.active_revision,
            SourceEvidence.revision > 0)


def search_documents(session: Session, account_id: str, query: str, limit: int = 20) -> list[dict]:
    from littleinfinity.storage.database import assert_database_ready
    assert_database_ready(session.connection())
    if not query.strip() or len(query) > 200 or not 1 <= limit <= 50:
        raise ValueError("invalid_search_bounds")
    position = func.strpos if session.get_bind().dialect.name == "postgresql" else func.instr
    stmt = select(SourceRecord.id, SourceEvidence.id.label("evidence_id"), SourceEvidence.title,
        func.substr(SourceEvidence.text, 1, 240).label("excerpt"), SourceAccount.corpus_epoch)
    stmt = stmt.join(SourceEvidence, SourceEvidence.source_record_id == SourceRecord.id).join(
        SourceAccount, SourceAccount.id == SourceRecord.source_account_id).where(*_eligible(account_id),
        or_(position(SourceEvidence.text, query) > 0, position(SourceEvidence.title, query) > 0))
    return [dict(row._mapping) for row in session.execute(stmt.order_by(SourceRecord.id).limit(limit))]


def open_document(session: Session, account_id: str, evidence_id: str) -> dict | None:
    from littleinfinity.storage.database import assert_database_ready
    assert_database_ready(session.connection())
    row = session.execute(select(SourceRecord.id, SourceEvidence.id.label("evidence_id"), SourceEvidence.title,
        SourceEvidence.text, SourceEvidence.selector, SourceEvidence.checksum, SourceEvidence.revision,
        SourceEvidence.author_role).join(SourceRecord, SourceRecord.id == SourceEvidence.source_record_id)
        .where(*_eligible(account_id), SourceEvidence.id == evidence_id)).first()
    return dict(row._mapping) if row else None
