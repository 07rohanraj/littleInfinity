"""Cheap metadata classification, without personal-belief inference or model calls."""
from hashlib import sha256
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.storage.vault import SourceEvidence,SourceRecord,VaultChange,lock_account,VaultConflict
from littleinfinity.storage.processing import ProcessingCursor,ProcessingUnit


def process_changes(session: Session,account_id: str,*,recipe: str="document-classification-v1",limit: int=100) -> dict:
    if not recipe or len(recipe)>128 or not 1<=limit<=500:raise VaultConflict("invalid_processing_scope")
    account=lock_account(session,account_id)
    cursor=session.get(ProcessingCursor,(account_id,recipe),populate_existing=True)
    if cursor is None:
        cursor=ProcessingCursor(account_id=account_id,consumer=recipe,last_epoch=0)
        session.add(cursor);session.flush()
    changes=session.scalars(select(VaultChange).where(VaultChange.account_id==account_id,
        VaultChange.corpus_epoch>cursor.last_epoch).order_by(VaultChange.corpus_epoch,VaultChange.id).limit(limit)).all()
    processed=0
    for change in changes:
        record=session.get(SourceRecord,change.record_id,populate_existing=True)
        if change.kind=="evidence_changed" and change.evidence_id is None:
            raise VaultConflict("legacy_change_requires_revision_reconciliation")
        evidence=session.get(SourceEvidence,change.evidence_id) if change.evidence_id else session.scalar(
            select(SourceEvidence).where(SourceEvidence.source_record_id==record.id,
                SourceEvidence.revision==record.active_revision,SourceEvidence.revision>0))
        if evidence is not None:
            # Include exact context and policy in work identity. This classifier
            # uses only the document itself; conversational recipes must include
            # neighbor/branch digests explicitly rather than reuse this key.
            context=sha256(json.dumps([evidence.checksum,evidence.transform_version,evidence.author_role]).encode()).hexdigest()
            key=sha256(json.dumps([account_id,evidence.id,recipe,context,account.policy_epoch,record.excluded]).encode()).hexdigest()
            if session.get(ProcessingUnit,key) is None:
                result={"information_type":record.source_kind,"attribution":evidence.author_role,
                        "topic":"unclassified","usefulness":"unreviewed","language":"unknown",
                        "characters":len(evidence.text or ""),"personal_claims_inferred":False}
                session.add(ProcessingUnit(id=key,account_id=account_id,evidence_id=evidence.id,recipe=recipe,
                    context_digest=context,policy_epoch=account.policy_epoch,state="excluded" if record.excluded else "classified",
                    result=json.dumps(result,sort_keys=True)))
                session.flush();processed+=1
        cursor.last_epoch=change.corpus_epoch
    session.flush()
    return {"events":len(changes),"new_units":processed,"last_epoch":cursor.last_epoch}
