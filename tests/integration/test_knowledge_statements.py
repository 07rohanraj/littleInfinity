"""Attributed manual knowledge, contradiction/history and fail-closed support."""
import pytest
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine, candidate, setup_batch
from littleinfinity.ingestion.pipeline.documents import commit_unit, finish_batch, exclude_record
from littleinfinity.intelligence.statements import EvidenceSpan, Statement, publish_statement, read_statement
from littleinfinity.privacy.derivatives import reject_artifact
from littleinfinity.privacy.identity import register_source_identity
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.storage.vault import SourceAccount, VaultConflict
from littleinfinity.retrieval.knowledge import find_statements, relationship_neighborhood


def seed(engine):
    doc = candidate(b"I prefer tea. I used to prefer coffee.")
    aid, bid = setup_batch(engine, [doc])
    with Session(engine) as s, s.begin():
        commit_unit(s, bid, doc.selector, doc.raw_bytes, doc)
        finish_batch(s, bid)
        person = register_source_identity(s, aid, kind="person", key_scheme="owner", source_key="self")
        hit = search_documents(s, aid, "tea")[0]
    return aid, person, hit


def test_statement_history_is_independent_of_evidence_and_rejection_invalidates_dependents(vault_engine):
    aid, person, hit = seed(vault_engine)
    with Session(vault_engine) as s, s.begin():
        account = s.get(SourceAccount, aid)
        args = dict(recipe="manual-v1", expected_policy_epoch=account.policy_epoch,
                    expected_corpus_epoch=account.corpus_epoch)
        coffee = publish_statement(s, aid, statement=Statement("preference", person, "drink", "coffee"),
            spans=(EvidenceSpan(hit['evidence_id'], 14, 37, "I used to prefer coffee"),), work_key="drink/history", **args)
        tea = publish_statement(s, aid, statement=Statement("preference", person, "drink", "tea"),
            spans=(EvidenceSpan(hit['evidence_id'], 0, 12, "I prefer tea"),), work_key="drink/current",
            predecessor_id=coffee, **args)
        assert read_statement(s, aid, tea)['predecessor_id'] == coffee
        assert read_statement(s, aid, coffee)['statement']['value'] == 'coffee'
        assert read_statement(s, aid, tea)['interpretation'] is True
        assert len(find_statements(s, aid, kind='preference', entity_id=person))==2
        reject_artifact(s, aid, coffee)
        assert read_statement(s, aid, tea) is None
        assert find_statements(s, aid)==[]
        assert search_documents(s, aid, "coffee")  # Original evidence is preserved.


def test_span_scope_confirmation_and_exclusion(vault_engine):
    aid, person, hit = seed(vault_engine)
    other_aid, other_person, _ = seed(vault_engine)
    with Session(vault_engine) as s, s.begin():
        account = s.get(SourceAccount, aid)
        args = dict(recipe="manual-v1", work_key="drink", expected_policy_epoch=account.policy_epoch,
            expected_corpus_epoch=account.corpus_epoch, spans=(EvidenceSpan(hit['evidence_id'], 0, 12, "I prefer tea"),))
        for statement, error in (
            (Statement("preference", other_person, "drink", "tea"), "outside_scope"),
            (Statement("preference", person, "drink", "tea", certainty="owner_confirmed"), "confirmation_required"),
            (Statement("preference", person, "drink", "tea", valid_from="2026-01-01"), "invalid_time"),
        ):
            with pytest.raises(VaultConflict, match=error):
                publish_statement(s, aid, statement=statement, **args)
        claim = Statement("preference", person, "drink", "tea")
        with pytest.raises(VaultConflict, match="span_not"):
            publish_statement(s, aid, statement=claim, **{**args,
                'spans': (EvidenceSpan(hit['evidence_id'], 0, 12, "I prefer beer"),)})
        artifact = publish_statement(s, aid, statement=claim, **args)
        assert read_statement(s, other_aid, artifact) is None
        exclude_record(s, hit['id'])
        assert read_statement(s, aid, artifact) is None


def test_relationships_are_scoped_attributed_one_hop_candidates(vault_engine):
    aid,person,hit=seed(vault_engine)
    with Session(vault_engine) as s,s.begin():
        project=register_source_identity(s,aid,kind='project',key_scheme='synthetic',source_key='tea')
        account=s.get(SourceAccount,aid)
        artifact=publish_statement(s,aid,statement=Statement('relationship',person,'mentions','tea',
            object_entity_id=project),spans=(EvidenceSpan(hit['evidence_id'],9,12,'tea'),),
            recipe='manual-v1',work_key='mention',expected_policy_epoch=account.policy_epoch,
            expected_corpus_epoch=account.corpus_epoch)
        edge=relationship_neighborhood(s,aid,project)[0]
        assert edge['id']==artifact and edge['statement']['certainty']=='tentative'
        assert relationship_neighborhood(s,'other-account',project)==[]
        assert find_statements(s,aid,kind='goal')==[]
