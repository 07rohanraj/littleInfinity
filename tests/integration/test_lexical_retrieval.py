import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine, candidate, setup_batch
from littleinfinity.ingestion.pipeline.documents import commit_unit, finish_batch, exclude_record
from littleinfinity.retrieval.document_lexical import search_lexical
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.retrieval.chunks import rebuild_chunks
from littleinfinity.storage.vault import EvidenceChunk, SourceEvidence
from sqlalchemy import delete, func, select


def test_lexical_is_ranked_scoped_rebuildable_and_not_query_language(vault_engine):
    if vault_engine.dialect.name != 'postgresql':
        pytest.skip('PostgreSQL full-text index required')
    doc = candidate(b'# Project\nRemember watercolor')
    aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hits=search_lexical(s,aid,'WATERCOLOR')
        assert len(hits)==1 and hits[0]['score']>0
        assert search_lexical(s,'different-account','watercolor')==[]
        assert search_lexical(s,aid,'watercolor | nonexistent')==[]
        assert search_documents(s,aid,'watercolor')  # Exact path remains model-free.
        s.execute(text('SET LOCAL enable_seqscan=off'))
        plan=s.execute(text("""EXPLAIN SELECT evidence_id FROM evidence_chunks
            WHERE to_tsvector('simple'::regconfig,text)
            @@ plainto_tsquery('simple'::regconfig,'watercolor')""")).scalars().all()
        assert any('ix_evidence_lexical' in line for line in plan)
        s.execute(text('REINDEX INDEX ix_evidence_lexical'))
        assert search_lexical(s,aid,'watercolor')[0]['evidence_id']==hits[0]['evidence_id']
        exclude_record(s,hits[0]['id'])
        assert search_lexical(s,aid,'watercolor')==[]


def test_chunk_coverage_rebuild_and_overlapping_hits(vault_engine):
    # Many chunks and a tail match: indexing may not truncate a large document.
    body = ('नमस्ते world ' * 1800) + ' tailmarker'
    doc = candidate(body.encode('utf-8'))
    aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        eid=search_documents(s,aid,'tailmarker')[0]['evidence_id']
        chunks=s.scalars(select(EvidenceChunk).where(EvidenceChunk.evidence_id==eid)
            .order_by(EvidenceChunk.ordinal)).all()
        assert len(chunks)>4 and chunks[0].start_char==0 and chunks[-1].end_char==len(body)
        assert all(c.text==body[c.start_char:c.end_char] for c in chunks)
        assert all(right.start_char<=left.end_char for left,right in zip(chunks,chunks[1:]))
        count=len(chunks)
        s.execute(delete(EvidenceChunk).where(EvidenceChunk.evidence_id==eid))
        assert rebuild_chunks(s,aid,limit=1)['evidence_count']==1
        assert s.scalar(select(func.count()).select_from(EvidenceChunk).where(EvidenceChunk.evidence_id==eid))==count
        assert rebuild_chunks(s,aid,after_id=eid)['evidence_count']==0
        if vault_engine.dialect.name=='postgresql':
            assert search_lexical(s,aid,'नमस्ते')
            assert len(search_lexical(s,aid,'world'))==1  # Overlap is not independent support.
            assert search_lexical(s,aid,'tailmarker')[0]['evidence_id']==eid
