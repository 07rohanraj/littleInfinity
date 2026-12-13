import pytest
from sqlalchemy.orm import Session
from tests.integration.test_durable_documents import vault_engine,candidate,setup_batch
from littleinfinity.ingestion.pipeline.documents import InputUnit,begin_batch,commit_unit,finish_batch
from littleinfinity.intelligence.statements import EvidenceSpan,Statement,publish_statement
from littleinfinity.privacy.derivatives import publish_artifact,reject_artifact
from littleinfinity.privacy.identity import register_source_identity
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.retrieval.provenance import support_record_ids
from littleinfinity.storage.vault import SourceAccount,VaultConflict


def test_evolution_reference_is_not_additional_corroborating_support(vault_engine):
    old=candidate(b'I prefer coffee.',selector='old.md',key='old')
    aid,bid=setup_batch(vault_engine,[old])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,old.selector,old.raw_bytes,old);finish_batch(s,bid)
        person=register_source_identity(s,aid,kind='person',key_scheme='owner',source_key='self')
        hit=search_documents(s,aid,'coffee')[0];account=s.get(SourceAccount,aid)
        prior=publish_statement(s,aid,statement=Statement('preference',person,'drink','coffee'),
            spans=(EvidenceSpan(hit['evidence_id'],0,15,'I prefer coffee'),),recipe='manual-v1',work_key='drink',
            expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
    new=candidate(b'I prefer tea.',selector='new.md',key='new')
    with Session(vault_engine) as s,s.begin():
        b2=begin_batch(s,aid,'f'*64,[InputUnit(new.selector,new.sha256,len(new.raw_bytes))],
            parser_version=new.adapter_version,policy_version='local-test-v1')
        commit_unit(s,b2,new.selector,new.raw_bytes,new);finish_batch(s,b2)
        hit=search_documents(s,aid,'tea')[0];account=s.get(SourceAccount,aid)
        current=publish_statement(s,aid,statement=Statement('preference',person,'drink','tea'),
            spans=(EvidenceSpan(hit['evidence_id'],0,12,'I prefer tea'),),recipe='manual-v1',work_key='drink',
            predecessor_id=prior,expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        summary=publish_artifact(s,aid,kind='summary',payload='A current interpretation synopsis',recipe='manual-v1',
            evidence_ids=(hit['evidence_id'],),parent_ids=(current,),expected_policy_epoch=account.policy_epoch,
            expected_corpus_epoch=account.corpus_epoch)
        assert support_record_ids(s,aid,current)==(hit['id'],)
        assert support_record_ids(s,aid,summary)==(hit['id'],)  # Direct + parent evidence counts once.
        with pytest.raises(VaultConflict,match='support_graph_limit_exceeded'):
            support_record_ids(s,aid,summary,node_limit=2)
        with pytest.raises(VaultConflict,match='support_not_current'):support_record_ids(s,aid,prior)
        reject_artifact(s,aid,current)
        with pytest.raises(VaultConflict,match='support_not_current'):support_record_ids(s,aid,summary)
