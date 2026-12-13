"""Small labelled baseline: multilingual lookup, overlap and exclusion, no model."""
import json
from statistics import median
from time import perf_counter

from sqlalchemy.orm import Session
from tests.integration.test_durable_documents import vault_engine, candidate, setup_batch
from littleinfinity.evaluation.retrieval import score_ranking
from littleinfinity.ingestion.pipeline.documents import InputUnit, begin_batch, commit_unit, finish_batch, exclude_record
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.retrieval.document_lexical import search_lexical


def test_labelled_retrieval_and_overlap_privacy_acceptance(vault_engine):
    texts = [
        '# Art\nRemember the watercolor workshop',
        '# Project\nProject willow kickoff notes',
        '# पुस्तक\nजलरंग अभ्यास की योजना',
        '# Literal\nKeep 100%_literal exactly',
        '# Earlier\nI prefer coffee in the morning',
        '# Later\nI prefer tea after lunch',
    ]
    docs = [candidate(value.encode(),selector=f'page-{i}.md',key=f'page-{i}') for i,value in enumerate(texts)]
    aid,bid=setup_batch(vault_engine,docs)
    timings=[];scores=[]
    with Session(vault_engine) as s,s.begin():
        for doc in docs:commit_unit(s,bid,doc.selector,doc.raw_bytes,doc)
        finish_batch(s,bid)
        # Labels are fixture-defined document positions; do not ask an AI or the
        # retrieval lane to decide which result counts as correct.
        ids={i:search_documents(s,aid,texts[i])[0]['id'] for i in range(len(docs))}
        questions=[('watercolor workshop',{0}),('willow kickoff',{1}),('जलरंग',{2}),
                   ('100%_literal',{3}),('prefer',{4,5}),('not_in_this_corpus',set())]
        lanes=[search_documents]
        if vault_engine.dialect.name=='postgresql':lanes.append(search_lexical)
        for lane in lanes:
            for query,expected in questions:
                started=perf_counter();hits=lane(s,aid,query,10);timings.append((perf_counter()-started)*1000)
                metric=score_ranking(tuple(h['id'] for h in hits),frozenset(ids[i] for i in expected))
                assert metric['precision']==metric['recall']==1.0 and metric['duplicate_count']==0
                scores.append(metric)
        # An overlapping export changes provenance observation, not query count.
        batch=begin_batch(s,aid,'b'*64,[InputUnit(d.selector,d.sha256,len(d.raw_bytes)) for d in docs],
            parser_version=docs[0].adapter_version,policy_version='local-test-v1')
        for doc in docs:assert commit_unit(s,batch,doc.selector,doc.raw_bytes,doc)=='observed_unchanged'
        finish_batch(s,batch)
        for lane in lanes:
            assert len(lane(s,aid,'prefer'))==2
            assert lane(s,'unpermitted-account','prefer')==[]
        exclude_record(s,ids[2])
        for lane in lanes:assert lane(s,aid,'जलरंग')==[]
    print(json.dumps({'dataset':'synthetic-retrieval-v1','dialect':vault_engine.dialect.name,
        'questions_scored':len(scores),'precision':1.0,'recall':1.0,'duplicate_hits':0,
        'query_p50_ms':round(median(timings),3),'query_max_ms':round(max(timings),3),
        'semantic_model_evaluated':False}))
