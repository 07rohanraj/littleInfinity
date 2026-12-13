import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from tests.integration.test_knowledge_statements import seed
from tests.integration.test_durable_documents import vault_engine
from littleinfinity.privacy.impact import record_impact
from littleinfinity.privacy.derivatives import publish_artifact
from littleinfinity.privacy.identity import add_alias, propose_match
from littleinfinity.storage.vault import SourceAccount, SourceFile, VaultConflict
from littleinfinity.storage.processing import BatchObservation
from littleinfinity.intelligence.classification import process_changes
from littleinfinity.retrieval.documents import open_document


def test_impact_follows_diamond_dependencies_shared_files_and_cross_account_identity(vault_engine):
    aid,person,hit=seed(vault_engine)
    other_aid,other_person,other_hit=seed(vault_engine)
    with Session(vault_engine,autoflush=False) as s,s.begin():
        account=s.get(SourceAccount,aid)
        args=dict(recipe='synthetic-v1',expected_policy_epoch=account.policy_epoch,
            expected_corpus_epoch=account.corpus_epoch)
        root=publish_artifact(s,aid,kind='candidate',payload='Synthetic interpretation',
            evidence_ids=(hit['evidence_id'],),**args)
        left=publish_artifact(s,aid,kind='summary',payload='Left',evidence_ids=(),parent_ids=(root,),work_key='left',**args)
        right=publish_artifact(s,aid,kind='summary',payload='Right',evidence_ids=(),parent_ids=(root,),work_key='right',**args)
        child=publish_artifact(s,aid,kind='summary',payload='Combined',evidence_ids=(),parent_ids=(left,right),**args)
        add_alias(s,person,evidence_id=hit['evidence_id'],value='tea')
        # No evidence rows on this alias-based identity edge; it must still be discovered.
        match=propose_match(s,person,other_person,allowed_account_ids=(aid,other_aid))
        process_changes(s,aid)
        observation=s.scalar(select(BatchObservation).where(BatchObservation.evidence_id==hit['evidence_id']))
        # Synthetic shared-container case: a future eraser may not remove it blindly.
        s.add(BatchObservation(source_file_id=observation.source_file_id,evidence_id=other_hit['evidence_id']))
        plan=record_impact(s,aid,hit['id'])
        assert set(plan.artifact_ids)=={root,left,right,child}
        assert set(plan.potentially_affected_account_ids)=={aid,other_aid}
        assert match in plan.identity_resolution_ids and plan.alias_count==1
        assert plan.shared_source_file_ids==(observation.source_file_id,)
        assert plan.evidence_without_observation_ids==()
        assert plan.chunk_count==plan.processing_unit_count==1 and plan.logical_raw_bytes>0
        assert plan.advisory_only and plan.independent_backup_reconciliation_required
        assert open_document(s,aid,hit['evidence_id']) is not None  # No erasure effects.
        with pytest.raises(VaultConflict,match='impact_record_unavailable'):
            record_impact(s,other_aid,hit['id'])
        with pytest.raises(VaultConflict,match='impact_limit_exceeded'):
            record_impact(s,aid,hit['id'],node_limit=1)
