import json
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine
from tests.integration.test_knowledge_statements import seed
from tests.integration.test_statement_index import publish
from littleinfinity.ingestion.pipeline.documents import exclude_record
from littleinfinity.ingestion.pipeline.documents import commit_unit,finish_batch
from tests.integration.test_durable_documents import candidate,setup_batch
from littleinfinity.mcp.stdio import ReadOnlySession,VaultRepository
from littleinfinity.privacy.derivatives import reject_artifact
from littleinfinity.storage import database


def test_mcp_reuses_live_knowledge_rejection_and_source_privacy_guards(vault_engine,monkeypatch):
    aid,person,hit=seed(vault_engine)
    with Session(vault_engine) as s,s.begin():artifact=publish(s,aid,person,hit)
    monkeypatch.setattr(database,'_engine',vault_engine)
    monkeypatch.setattr(database,'_session_factory',None)
    protocol=ReadOnlySession(VaultRepository(),(aid,))
    protocol.handle({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}})
    protocol.handle({'jsonrpc':'2.0','method':'notifications/initialized'})
    def call(name,**arguments):
        return protocol.handle({'jsonrpc':'2.0','id':2,'method':'tools/call',
            'params':{'name':name,'arguments':{'account_id':aid,**arguments}}})['result']
    result=call('get_knowledge',artifact_id=artifact)
    payload=json.loads(result['content'][0]['text'])
    assert not result['isError'] and payload['items'][0]['statement']['certainty']=='tentative'
    assert payload['items'][0]['support'][0]['evidence_id']==hit['evidence_id']
    with Session(vault_engine) as s,s.begin():reject_artifact(s,aid,artifact)
    assert call('get_knowledge',artifact_id=artifact)['isError'] is True
    assert json.loads(call('search_knowledge',kind='preference')['content'][0]['text'])['items']==[]
    assert call('get_evidence',evidence_id=hit['evidence_id'])['isError'] is False
    with Session(vault_engine) as s,s.begin():exclude_record(s,hit['id'])
    assert call('get_evidence',evidence_id=hit['evidence_id'])['isError'] is True
    assert json.loads(call('search_evidence',query='tea')['content'][0]['text'])['items']==[]
    monkeypatch.setattr(database,'_session_factory',None)


def test_mcp_can_fetch_exact_unicode_support_near_the_end_without_full_document_output(vault_engine,monkeypatch):
    text='😀'*3500+'\nनमस्ते source quote.'
    doc=candidate(text.encode());aid,bid=setup_batch(vault_engine,[doc])
    from littleinfinity.retrieval.documents import search_documents
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        eid=search_documents(s,aid,'source quote')[0]['evidence_id']
    monkeypatch.setattr(database,'_engine',vault_engine)
    monkeypatch.setattr(database,'_session_factory',None)
    protocol=ReadOnlySession(VaultRepository(),(aid,))
    protocol.handle({'jsonrpc':'2.0','id':1,'method':'initialize','params':{}})
    protocol.handle({'jsonrpc':'2.0','method':'notifications/initialized'})
    response=protocol.handle({'jsonrpc':'2.0','id':2,'method':'tools/call','params':{
        'name':'get_evidence','arguments':{'account_id':aid,'evidence_id':eid,'start':3501,'length':100}}})['result']
    data=json.loads(response['content'][0]['text'])
    assert data['text']==text[3501:] and data['offset']==3501 and data['total_characters']==len(text)
    assert data['checksum']==doc.sha256 and data['author_role']=='unknown'
    assert data['truncated'] and len(data['text'])<100
    monkeypatch.setattr(database,'_session_factory',None)
