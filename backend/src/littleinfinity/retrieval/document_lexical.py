"""Ranked, indexed PostgreSQL lexical retrieval alongside literal search.

The simple configuration preserves tokens without English-specific stemming.
Natural-language queries are parameters to plainto_tsquery, never query syntax.
The index is derived entirely from retained evidence and can be recreated.
"""
from sqlalchemy import text
from sqlalchemy.orm import Session

from littleinfinity.storage.database import assert_database_ready


def search_lexical(session: Session, account_id: str, query: str, limit: int = 20) -> list[dict]:
    assert_database_ready(session.connection())
    if not isinstance(query, str) or not query.strip() or len(query) > 200 or type(limit) is not int or not 1 <= limit <= 50:
        raise ValueError("invalid_search_bounds")
    if session.get_bind().dialect.name != "postgresql":
        raise ValueError("lexical_requires_postgresql")
    return [dict(row._mapping) for row in session.execute(text("""
        SELECT r.id, e.id AS evidence_id, e.title, substr(e.text,1,240) AS excerpt,
               a.corpus_epoch,
               max(ts_rank_cd(to_tsvector('simple'::regconfig,c.text),
                          plainto_tsquery('simple'::regconfig,:query))) AS score
        FROM source_records r JOIN source_evidences e ON e.source_record_id=r.id
        JOIN source_accounts a ON a.id=r.source_account_id
        JOIN evidence_chunks c ON c.evidence_id=e.id
        WHERE r.source_account_id=:account_id AND r.source_kind='document'
          AND NOT r.excluded AND e.revision > 0 AND e.revision=r.active_revision
          AND to_tsvector('simple'::regconfig,c.text)
              @@ plainto_tsquery('simple'::regconfig,:query)
        GROUP BY r.id,e.id,a.corpus_epoch
        ORDER BY score DESC,r.id LIMIT :limit
    """), {"account_id": account_id, "query": query, "limit": limit})]
