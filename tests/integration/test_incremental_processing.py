import json
from sqlalchemy import func,select
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine,candidate,setup_batch
from littleinfinity.ingestion.pipeline.documents import InputUnit,begin_batch,commit_unit,finish_batch
from littleinfinity.intelligence.classification import process_changes
from littleinfinity.storage.processing import ProcessingUnit,BatchObservation
from littleinfinity.storage.vault import SourceAccount,SourceFile
from littleinfinity.privacy.derivatives import publish_artifact
from dataclasses import replace


def test_delta_processing_preserves_prior_revisions_and_skips_replay(vault_engine):
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():commit_unit(s,bid,d.selector,d.raw_bytes,d);finish_batch(s,bid)
    changed=candidate(b"# Changed\nA different statement")
    with Session(vault_engine) as s,s.begin():
        b2=begin_batch(s,aid,"c"*64,[InputUnit(changed.selector,changed.sha256,len(changed.raw_bytes))],parser_version=changed.adapter_version,policy_version="local-test-v1")
    with Session(vault_engine) as s,s.begin():commit_unit(s,b2,changed.selector,changed.raw_bytes,changed);finish_batch(s,b2)
    # Both revisions arrived before the consumer; neither may be silently skipped.
    with Session(vault_engine) as s,s.begin():assert process_changes(s,aid,limit=1)['new_units']==1
    with Session(vault_engine) as s,s.begin():assert process_changes(s,aid,limit=1)['new_units']==1
    with Session(vault_engine) as s,s.begin():assert process_changes(s,aid)['new_units']==0
    with Session(vault_engine) as s,s.begin():
        rows=s.scalars(select(ProcessingUnit).where(ProcessingUnit.account_id==aid)).all()
        assert len(rows)==2 and len({r.evidence_id for r in rows})==2
        assert all(json.loads(r.result)['personal_claims_inferred'] is False for r in rows)
        # A recipe upgrade is an explicit independently checkpointed backfill.
        assert process_changes(s,aid,recipe="classification-v2")['new_units']==2
        assert s.scalar(select(func.count()).select_from(BatchObservation).join(
            SourceFile,SourceFile.id==BatchObservation.source_file_id).where(
                SourceFile.import_batch_id.in_([bid,b2])))==2


def test_transaction_rollback_does_not_advance_processing(vault_engine):
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():commit_unit(s,bid,d.selector,d.raw_bytes,d);finish_batch(s,bid)
    with Session(vault_engine) as s:
        assert process_changes(s,aid)['new_units']==1
        s.rollback()
    with Session(vault_engine) as s,s.begin():assert process_changes(s,aid)['new_units']==1


def test_multiple_same_kind_claims_use_independent_work_keys(vault_engine):
    from littleinfinity.retrieval.documents import search_documents
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():commit_unit(s,bid,d.selector,d.raw_bytes,d);finish_batch(s,bid)
    with Session(vault_engine) as s,s.begin():
        a=s.get(SourceAccount,aid);eid=search_documents(s,aid,"watercolor")[0]['evidence_id']
        kwargs=dict(kind="preference",recipe="synthetic-v1",expected_policy_epoch=a.policy_epoch,expected_corpus_epoch=a.corpus_epoch,evidence_ids=(eid,))
        one=publish_artifact(s,aid,payload="First candidate",work_key="span/1",**kwargs)
        two=publish_artifact(s,aid,payload="Second candidate",work_key="span/2",**kwargs)
        assert one!=two
        assert one==publish_artifact(s,aid,payload="First candidate",work_key="span/1",**kwargs)


def test_unchanged_bytes_with_changed_title_create_a_revision(vault_engine):
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,d.selector,d.raw_bytes,d);finish_batch(s,bid)
    changed=replace(d,title='Renamed project',selector='renamed.md')
    with Session(vault_engine) as s,s.begin():
        b2=begin_batch(s,aid,'d'*64,[InputUnit(changed.selector,changed.sha256,len(changed.raw_bytes))],
            parser_version=changed.adapter_version,policy_version='local-test-v1')
        assert commit_unit(s,b2,changed.selector,changed.raw_bytes,changed)=='imported_new'
        finish_batch(s,b2)
        assert process_changes(s,aid)['new_units']==2
    from littleinfinity.retrieval.documents import search_documents,open_document
    with Session(vault_engine) as s:
        hit=search_documents(s,aid,'Renamed project')[0]
        opened=open_document(s,aid,hit['evidence_id'])
        assert opened['revision']==2 and opened['title']=='Renamed project'
