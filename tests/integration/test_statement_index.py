"""Typed lookup projection rebuild, scope constraints and erasure lifecycle."""
import pytest
from datetime import timezone
from sqlalchemy import delete,select,text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine
from tests.integration.test_knowledge_statements import seed
from littleinfinity.intelligence.statements import EvidenceSpan,Statement,publish_statement,rebuild_statement_index
from littleinfinity.privacy.erasure import erase_local_document
from littleinfinity.privacy.impact import record_impact
from littleinfinity.retrieval.knowledge import find_statements
from littleinfinity.storage.knowledge import StatementIndex
from littleinfinity.storage.vault import SourceAccount


def publish(session,aid,person,hit):
    account=session.get(SourceAccount,aid)
    return publish_statement(session,aid,statement=Statement('preference',person,'drink','tea',
        valid_from='2026-12-13T23:30:00+05:30',valid_until='2026-12-13T19:00:00+00:00'),
        spans=(EvidenceSpan(hit['evidence_id'],0,12,'I prefer tea'),),recipe='manual-v1',work_key='drink',
        expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)


def test_projection_utc_backfill_fallback_and_noop(vault_engine):
    aid,person,hit=seed(vault_engine)
    with Session(vault_engine) as s,s.begin():
        artifact=publish(s,aid,person,hit)
        index=s.get(StatementIndex,artifact)
        utc=lambda value: value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        assert utc(index.valid_from).hour==18 and utc(index.valid_until).hour==19
        assert find_statements(s,aid,kind='preference',entity_id=person)[0]['id']==artifact
        if vault_engine.dialect.name=='postgresql':
            s.execute(text('SET LOCAL enable_seqscan=off'))
            plan=s.execute(text("""EXPLAIN SELECT artifact_id FROM knowledge_statement_index
                WHERE account_id=:aid AND kind='preference' AND subject_id=:subject"""),
                {'aid':aid,'subject':person}).scalars().all()
            # Small fixtures can legitimately favor another account-prefix
            # index; verify indexed scope lookup rather than one planner choice.
            assert any('Index Cond:' in line and 'account_id' in line for line in plan)
        s.execute(delete(StatementIndex).where(StatementIndex.artifact_id==artifact))
        # A pre-index envelope stays readable while maintenance catches up.
        assert find_statements(s,aid,kind='preference',entity_id=person)[0]['id']==artifact
        assert rebuild_statement_index(s,aid,limit=1)['indexed']==1
        assert rebuild_statement_index(s,aid)['indexed']==0
        assert rebuild_statement_index(s,aid,after_id=artifact)['scanned']==0
        s.get(StatementIndex,artifact).value='Corrupted projection'
        s.flush()
        assert rebuild_statement_index(s,aid)['indexed']==1
        assert s.get(StatementIndex,artifact).value=='tea'


def test_canonical_erasure_removes_typed_projection(vault_engine):
    aid,person,hit=seed(vault_engine)
    with Session(vault_engine) as s,s.begin():
        artifact=publish(s,aid,person,hit)
        plan=record_impact(s,aid,hit['id'])
        erase_local_document(s,aid,hit['id'],mode='no_marker',expected_policy_epoch=plan.policy_epoch,
            expected_corpus_epoch=plan.corpus_epoch)
        assert s.get(StatementIndex,artifact) is None
        assert find_statements(s,aid)==[]


@pytest.mark.parametrize('target',['subject','object','artifact'])
def test_database_rejects_cross_account_entity_projection(vault_engine,target):
    if vault_engine.dialect.name!='postgresql':pytest.skip('real PostgreSQL composite FK gate')
    aid,person,hit=seed(vault_engine)
    other_aid,other_person,_=seed(vault_engine)
    with Session(vault_engine) as s,s.begin():
        artifact=publish(s,aid,person,hit)
        original=s.get(StatementIndex,artifact)
        with pytest.raises(IntegrityError):
            with s.begin_nested():
                s.delete(original);s.flush()
                s.add(StatementIndex(artifact_id=artifact,account_id=other_aid if target=='artifact' else aid,
                    kind='relationship',subject_id=other_person if target in {'subject','artifact'} else person,
                    predicate='mentions',value='Other',object_entity_id=other_person if target=='object' else None,certainty='tentative',
                    payload_sha256='a'*64))
                s.flush()
        assert find_statements(s,aid,kind='preference')[0]['id']==artifact
