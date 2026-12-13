import json
from uuid import uuid4
import pytest
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine
from tests.integration.test_knowledge_statements import seed
from tests.integration.test_statement_index import publish
from littleinfinity.intelligence.statements import EvidenceSpan,Statement,publish_statement,read_statement
from littleinfinity.privacy.derivatives import publish_artifact
from littleinfinity.retrieval.knowledge import find_statements
from littleinfinity.storage.vault import ArtifactEvidence,DerivedArtifact,SourceAccount,VaultConflict


@pytest.mark.parametrize('corruption',['plain','array','extra_id','bad_quote','object_list','span_identity_list','span_identity_null','predecessor_null'])
def test_invalid_legacy_envelope_cannot_break_valid_lookup_or_be_a_predecessor(vault_engine,corruption):
    aid,person,hit=seed(vault_engine)
    with Session(vault_engine) as s,s.begin():
        good=publish(s,aid,person,hit)
        account=s.get(SourceAccount,aid)
        data=json.loads(s.get(DerivedArtifact,good).payload)
        if corruption=='plain':payload='not-json'
        elif corruption=='array':payload='[]'
        else:
            if corruption=='extra_id':data['id']='another-artifact'
            elif corruption=='bad_quote':data['spans'][0]['quote']='Unsupported quote'
            elif corruption=='object_list':data['statement']['object_entity_id']=['not-an-entity-id']
            elif corruption=='span_identity_list':data['spans'][0]['evidence_id']=['not-an-evidence-id']
            elif corruption=='span_identity_null':data['spans'][0]['evidence_id']='invalid\x00id'
            else:data['predecessor_id']='invalid\x00id'
            payload=json.dumps(data)
        # Model a historical row written before reserved-kind validation existed.
        bad=str(uuid4())
        s.add(DerivedArtifact(id=bad,account_id=aid,kind='knowledge_statement',payload=payload,
            recipe='historical',policy_epoch=account.policy_epoch,corpus_epoch=account.corpus_epoch))
        s.flush();s.add(ArtifactEvidence(artifact_id=bad,evidence_id=hit['evidence_id']));s.flush()
        assert [row['id'] for row in find_statements(s,aid)]==[good]
        assert [row['id'] for row in find_statements(s,aid,kind='preference',entity_id=person)]==[good]
        assert read_statement(s,aid,bad) is None
        with pytest.raises(VaultConflict,match='predecessor_not_eligible'):
            publish_statement(s,aid,statement=Statement('preference',person,'drink','tea'),
                spans=(EvidenceSpan(hit['evidence_id'],0,12,'I prefer tea'),),recipe='manual-v1',work_key='correction',
                predecessor_id=bad,expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        with pytest.raises(VaultConflict,match='use_typed_statement_publication'):
            publish_artifact(s,aid,kind='knowledge_statement',payload=payload,recipe='generic',
                evidence_ids=(hit['evidence_id'],),expected_policy_epoch=account.policy_epoch,
                expected_corpus_epoch=account.corpus_epoch)
