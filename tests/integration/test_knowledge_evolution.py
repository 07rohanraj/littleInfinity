"""Evolution across imports preserves past evidence without asserting it current."""
import pytest
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from tests.integration.test_durable_documents import vault_engine,candidate,setup_batch
from littleinfinity.ingestion.pipeline.documents import InputUnit,begin_batch,commit_unit,finish_batch
from littleinfinity.intelligence.statements import EvidenceSpan,Statement,publish_statement,read_statement
from littleinfinity.privacy.derivatives import publish_artifact,reject_artifact,read_historical_artifact
from littleinfinity.privacy.identity import register_source_identity
from littleinfinity.retrieval.documents import search_documents,open_document
from littleinfinity.retrieval.knowledge import find_statements
from littleinfinity.storage.vault import SourceAccount,VaultConflict


def evolution(engine):
    old=candidate(b'I prefer coffee.');aid,bid=setup_batch(engine,[old])
    with Session(engine) as s,s.begin():
        commit_unit(s,bid,old.selector,old.raw_bytes,old);finish_batch(s,bid)
        person=register_source_identity(s,aid,kind='person',key_scheme='owner',source_key='self')
        old_hit=search_documents(s,aid,'coffee')[0];eid=old_hit['evidence_id'];account=s.get(SourceAccount,aid)
        prior=publish_statement(s,aid,statement=Statement('preference',person,'drink','coffee'),
            spans=(EvidenceSpan(eid,0,15,'I prefer coffee'),),recipe='manual-v1',work_key='drink',
            expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
    new=candidate(b'I prefer tea.')
    with Session(engine) as s,s.begin():
        b2=begin_batch(s,aid,'d'*64,[InputUnit(new.selector,new.sha256,len(new.raw_bytes))],
            parser_version=new.adapter_version,policy_version='local-test-v1')
        commit_unit(s,b2,new.selector,new.raw_bytes,new);finish_batch(s,b2)
        eid=search_documents(s,aid,'tea')[0]['evidence_id'];account=s.get(SourceAccount,aid)
        with pytest.raises(VaultConflict,match='parent_not_eligible'):
            publish_artifact(s,aid,kind='summary',payload='Current summary must not inherit stale analysis',
                recipe='manual-v1',evidence_ids=(),parent_ids=(prior,),expected_policy_epoch=account.policy_epoch,
                expected_corpus_epoch=account.corpus_epoch)
        current=publish_statement(s,aid,statement=Statement('preference',person,'drink','tea'),
            spans=(EvidenceSpan(eid,0,12,'I prefer tea'),),recipe='manual-v1',work_key='drink',predecessor_id=prior,
            expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        assert current!=prior
    return aid,person,prior,current,old_hit


def test_predecessor_survives_changed_import_with_explicit_historical_views(vault_engine):
    aid,person,prior,current,old_hit=evolution(vault_engine)
    with Session(vault_engine) as s:
        assert read_statement(s,aid,prior) is None
        assert read_statement(s,aid,prior,include_history=True)['analysis_state']=='historical'
        assert {row['id'] for row in find_statements(s,aid)}=={current}
        assert {row['id'] for row in find_statements(s,aid,include_history=True)}=={prior,current}
        assert open_document(s,aid,old_hit['evidence_id']) is None
        source=open_document(s,aid,old_hit['evidence_id'],include_history=True)
        assert source['historical'] and source['text']=='I prefer coffee.'


def test_rejecting_an_ancestor_withholds_historical_descendants(vault_engine):
    aid,person,prior,current,old_hit=evolution(vault_engine)
    with Session(vault_engine) as s,s.begin():
        eid=search_documents(s,aid,'tea')[0]['evidence_id'];account=s.get(SourceAccount,aid)
        third=publish_statement(s,aid,statement=Statement('preference',person,'drink','tea'),
            spans=(EvidenceSpan(eid,0,12,'I prefer tea'),),recipe='manual-v1',work_key='drink/third',predecessor_id=current,
            expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        reject_artifact(s,aid,prior)
        assert read_statement(s,aid,third,include_history=True) is None
        assert find_statements(s,aid,include_history=True)==[]
        assert open_document(s,aid,old_hit['evidence_id'],include_history=True) is not None


def test_history_account_guard_serializes_source_exclusion(vault_engine):
    if vault_engine.dialect.name!='postgresql':pytest.skip('real PostgreSQL shared row lock required')
    from littleinfinity.ingestion.pipeline.documents import exclude_record
    aid,_,prior,_,hit=evolution(vault_engine)
    with Session(vault_engine) as reader:
        assert read_historical_artifact(reader,aid,prior) is not None
        with Session(vault_engine) as writer:
            with pytest.raises(OperationalError) as failure:
                with writer.begin():
                    writer.execute(text("SET LOCAL lock_timeout='100ms'"))
                    exclude_record(writer,hit['id'])
            assert failure.value.orig.sqlstate=='55P03'
        reader.rollback()
    with Session(vault_engine) as s,s.begin():exclude_record(s,hit['id'])
    with Session(vault_engine) as s:
        assert read_historical_artifact(s,aid,prior) is None
        assert open_document(s,aid,hit['evidence_id'],include_history=True) is None


def test_history_api_requires_owner_and_never_bypasses_exclusion(vault_engine,monkeypatch):
    from fastapi.testclient import TestClient
    from littleinfinity.api.app import create_app
    from littleinfinity.api.security import SESSION_COOKIE_NAME
    from littleinfinity.storage import database
    from littleinfinity.ingestion.pipeline.documents import exclude_record
    aid,_,prior,current,hit=evolution(vault_engine)
    monkeypatch.setattr(database,'_engine',vault_engine);monkeypatch.setattr(database,'_session_factory',None)
    app=create_app()
    with TestClient(app, base_url="http://127.0.0.1") as client:
        params={'account_id':aid,'history':'true'}
        assert client.get('/api/v1/knowledge',params=params).status_code==401
        client.cookies.set(SESSION_COOKIE_NAME,app.state.auth.issue_session().session_id)
        assert client.get(f'/api/v1/knowledge/{prior}',params={'account_id':aid}).status_code==404
        records=client.get('/api/v1/knowledge',params=params).json()['items']
        assert {row['id']:row['analysis_state'] for row in records}=={prior:'historical',current:'current'}
        source=client.get(f"/api/v1/documents/{hit['evidence_id']}",params=params)
        assert source.status_code==200 and source.json()['historical'] is True
        assert source.headers['cache-control']=='no-store'
        with Session(vault_engine) as s,s.begin():exclude_record(s,hit['id'])
        assert client.get('/api/v1/knowledge',params=params).json()['items']==[]
        assert client.get(f"/api/v1/documents/{hit['evidence_id']}",params=params).status_code==404
    monkeypatch.setattr(database,'_session_factory',None)


def test_hidden_history_descendants_do_not_consume_result_limit(vault_engine,monkeypatch):
    from uuid import UUID,uuid4
    from littleinfinity.privacy import derivatives
    aid,person,prior,blocked,_=evolution(vault_engine)
    with Session(vault_engine) as s,s.begin():
        reject_artifact(s,aid,prior)
        eid=search_documents(s,aid,'tea')[0]['evidence_id'];account=s.get(SourceAccount,aid)
        # Set only this fixture's generated ID high so the blocked row sorts
        # first, without depending on UUID ordering from ordinary source keys.
        fixture_id=UUID('ffffffff-ffff-ffff-ffff-'+uuid4().hex[-12:])
        assert blocked<str(fixture_id)
        with monkeypatch.context() as patch:
            patch.setattr(derivatives,'uuid5',lambda *args:fixture_id)
            independent=publish_statement(s,aid,statement=Statement('preference',person,'drink','tea'),
                spans=(EvidenceSpan(eid,0,12,'I prefer tea'),),recipe='manual-v1',work_key='independent',
                expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        assert [row['id'] for row in find_statements(s,aid,include_history=True,limit=1)]==[independent]
