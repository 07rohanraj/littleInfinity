import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine, candidate, setup_batch
from littleinfinity.ingestion.pipeline.documents import InputUnit,begin_batch,commit_unit,finish_batch
from littleinfinity.intelligence.classification import process_changes
from littleinfinity.privacy.derivatives import publish_artifact
from littleinfinity.privacy.erasure import erase_local_document, source_key_digest
from littleinfinity.privacy.impact import record_impact
from littleinfinity.retrieval.documents import search_documents,open_document
from littleinfinity.storage.processing import ProcessingUnit
from littleinfinity.storage.vault import DeletionMarker,DerivedArtifact,SourceAccount,SourceEvidence,SourceFile,SourceRecord,VaultConflict


@pytest.mark.parametrize('mode',['minimal_marker','no_marker'])
def test_local_erasure_is_atomic_clears_dependents_and_has_explicit_reimport_modes(vault_engine,mode):
    doc=candidate();aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hit=search_documents(s,aid,'watercolor')[0];account=s.get(SourceAccount,aid)
        args=dict(recipe='synthetic-v1',expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        root=publish_artifact(s,aid,kind='candidate',payload='A proposed interpretation',evidence_ids=(hit['evidence_id'],),**args)
        child=publish_artifact(s,aid,kind='summary',payload='A dependent summary',evidence_ids=(),parent_ids=(root,),**args)
        process_changes(s,aid)
        plan=record_impact(s,aid,hit['id'])
    erase_args=dict(mode=mode,expected_policy_epoch=plan.policy_epoch,expected_corpus_epoch=plan.corpus_epoch)
    with Session(vault_engine) as s:
        erase_local_document(s,aid,hit['id'],**erase_args)
        assert search_documents(s,aid,'watercolor')==[]
        s.rollback()
    with Session(vault_engine) as s,s.begin():
        assert open_document(s,aid,hit['evidence_id']) is not None
        assert s.get(DerivedArtifact,child) is not None
        result=erase_local_document(s,aid,hit['id'],**erase_args)
        assert result['offline_copies_unchanged'] is True
    with Session(vault_engine) as s,s.begin():
        assert s.get(SourceRecord,hit['id']) is None and s.get(SourceEvidence,hit['evidence_id']) is None
        assert s.get(DerivedArtifact,root) is None and s.get(DerivedArtifact,child) is None
        assert all(s.get(SourceFile,fid) is None for fid in plan.source_file_ids)
        assert s.scalar(select(func.count()).select_from(ProcessingUnit).where(ProcessingUnit.evidence_id==hit['evidence_id']))==0
        marker=s.get(DeletionMarker,(aid,source_key_digest(aid,'notion',doc.source_key)))
        assert (marker is not None)==(mode=='minimal_marker')
        # A deliberate old reimport is only recognized when its marker is retained.
        b2=begin_batch(s,aid,'f'*64,[InputUnit(doc.selector,doc.sha256,len(doc.raw_bytes))],
            parser_version=doc.adapter_version,policy_version='local-test-v1')
        pending=s.scalar(select(SourceFile).where(SourceFile.import_batch_id==b2))
        assert pending.relative_path.startswith('pending:') and doc.selector not in pending.relative_path
        outcome=commit_unit(s,b2,doc.selector,doc.raw_bytes,doc);finish_batch(s,b2)
        assert outcome==('excluded_by_policy' if mode=='minimal_marker' else 'imported_new')
        assert bool(search_documents(s,aid,'watercolor'))==(mode=='no_marker')
        if mode=='minimal_marker':
            suppressed=s.scalar(select(SourceFile).where(SourceFile.import_batch_id==b2))
            assert suppressed.relative_path.startswith('suppressed:') and suppressed.raw_bytes is None


def test_local_erasure_refuses_changed_inputs_and_active_imports(vault_engine):
    doc=candidate();aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hit=search_documents(s,aid,'watercolor')[0];plan=record_impact(s,aid,hit['id'])
        with pytest.raises(VaultConflict,match='inputs_changed'):
            erase_local_document(s,aid,hit['id'],mode='no_marker',expected_policy_epoch=999,expected_corpus_epoch=plan.corpus_epoch)
        begin_batch(s,aid,'d'*64,[InputUnit(doc.selector,doc.sha256,len(doc.raw_bytes))],
            parser_version=doc.adapter_version,policy_version='local-test-v1')
        with pytest.raises(VaultConflict,match='quiescent_imports'):
            erase_local_document(s,aid,hit['id'],mode='minimal_marker',
                expected_policy_epoch=plan.policy_epoch,expected_corpus_epoch=plan.corpus_epoch)
        assert open_document(s,aid,hit['evidence_id']) is not None


def test_internal_failure_rolls_back_erasure_even_if_caller_catches_and_commits(vault_engine,monkeypatch):
    from sqlalchemy.sql.dml import Delete
    doc=candidate();aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hit=search_documents(s,aid,'watercolor')[0];plan=record_impact(s,aid,hit['id'])
    with Session(vault_engine) as s:
        execute=s.execute
        def fail_after_prior_effects(statement,*args,**kwargs):
            if isinstance(statement,Delete) and statement.table.name=='source_evidences':
                raise RuntimeError('synthetic interrupted erasure')
            return execute(statement,*args,**kwargs)
        monkeypatch.setattr(s,'execute',fail_after_prior_effects)
        with pytest.raises(RuntimeError,match='synthetic interrupted'):
            erase_local_document(s,aid,hit['id'],mode='minimal_marker',
                expected_policy_epoch=plan.policy_epoch,expected_corpus_epoch=plan.corpus_epoch)
        s.commit()
    with Session(vault_engine) as s:
        assert open_document(s,aid,hit['evidence_id']) is not None
        assert all(s.get(SourceFile,fid) is not None for fid in plan.source_file_ids)
        account=s.get(SourceAccount,aid)
        assert (account.policy_epoch,account.corpus_epoch)==(plan.policy_epoch,plan.corpus_epoch)


@pytest.mark.parametrize('obstacle',['alias','unmapped_observation'])
def test_reconciliation_obstacles_refuse_before_effects(vault_engine,obstacle):
    from sqlalchemy import delete
    from littleinfinity.storage.processing import BatchObservation
    from littleinfinity.privacy.identity import register_source_identity,add_alias
    doc=candidate();aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hit=search_documents(s,aid,'watercolor')[0];account=s.get(SourceAccount,aid)
        if obstacle=='alias':
            entity=register_source_identity(s,aid,kind='topic',key_scheme='synthetic',source_key='watercolor')
            add_alias(s,entity,evidence_id=hit['evidence_id'],value='watercolor')
        else:s.execute(delete(BatchObservation).where(BatchObservation.evidence_id==hit['evidence_id']))
        with pytest.raises(VaultConflict,match='dependency_reconciliation'):
            erase_local_document(s,aid,hit['id'],mode='no_marker',
                expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch)
        assert open_document(s,aid,hit['evidence_id']) is not None


def test_crash_after_committed_reimport_plan_does_not_restore_deleted_filename(vault_engine):
    from dataclasses import replace
    doc=replace(candidate(),selector='A private erased title.md')
    aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hit=search_documents(s,aid,'watercolor')[0];plan=record_impact(s,aid,hit['id'])
        erase_local_document(s,aid,hit['id'],mode='minimal_marker',
            expected_policy_epoch=plan.policy_epoch,expected_corpus_epoch=plan.corpus_epoch)
    # Commit planning separately, then simulate losing the process before parsing.
    with Session(vault_engine) as s,s.begin():
        b2=begin_batch(s,aid,'e'*64,[InputUnit(doc.selector,doc.sha256,len(doc.raw_bytes))],
            parser_version=doc.adapter_version,policy_version='local-test-v1')
    with Session(vault_engine) as s:
        pending=s.scalar(select(SourceFile).where(SourceFile.import_batch_id==b2))
        assert pending.relative_path.startswith('pending:')
        assert doc.selector not in pending.relative_path and pending.raw_bytes is None
        assert s.get(SourceRecord,hit['id']) is None


@pytest.mark.parametrize('obstacle',['unsupported_copy','missing_one_of_two_observations'])
def test_unreconciled_live_copies_cannot_survive_a_successful_canonical_erase(vault_engine,obstacle):
    from hashlib import sha256
    from sqlalchemy import delete
    from littleinfinity.storage.processing import BatchObservation
    doc=candidate();aid,bid=setup_batch(vault_engine,[doc])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,doc.selector,doc.raw_bytes,doc);finish_batch(s,bid)
        hit=search_documents(s,aid,'watercolor')[0]
        if obstacle=='unsupported_copy':
            raw=b'name\nA private erased title'
            b2=begin_batch(s,aid,'e'*64,[InputUnit('unmapped.csv',sha256(raw).hexdigest(),len(raw))],
                parser_version=doc.adapter_version,policy_version='local-test-v1')
            commit_unit(s,b2,'unmapped.csv',raw);finish_batch(s,b2)
        else:
            b2=begin_batch(s,aid,'e'*64,[InputUnit(doc.selector,doc.sha256,len(doc.raw_bytes))],
                parser_version=doc.adapter_version,policy_version='local-test-v1')
            commit_unit(s,b2,doc.selector,doc.raw_bytes,doc);finish_batch(s,b2)
            file=s.scalar(select(SourceFile.id).where(SourceFile.import_batch_id==b2))
            s.execute(delete(BatchObservation).where(BatchObservation.source_file_id==file))
        plan=record_impact(s,aid,hit['id'])
        if obstacle=='unsupported_copy':
            assert plan.unmapped_live_unit_count==1
        else:
            assert plan.orphan_terminal_unit_count==1
        with pytest.raises(VaultConflict,match='dependency_reconciliation'):
            erase_local_document(s,aid,hit['id'],mode='no_marker',
                expected_policy_epoch=plan.policy_epoch,expected_corpus_epoch=plan.corpus_epoch)
        assert open_document(s,aid,hit['evidence_id']) is not None
