"""Opt-in bounded capture import, with account→job→unit transaction ordering."""
import os
from pathlib import Path
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from littleinfinity.ingestion.intake.document_adapters import select_document_adapter, verified_document_units
from littleinfinity.ingestion.readers.capture import CaptureReader,CaptureLimits
from littleinfinity.ingestion.pipeline.documents import commit_unit,finish_batch
from littleinfinity.jobs.service import guard_job_effects
from littleinfinity.storage.models import Job
from littleinfinity.storage.vault import ImportBatch,lock_account,VaultConflict


def configured_capture(alias: str) -> Path:
    if not isinstance(alias,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",alias) or alias in {".",".."}:
        raise VaultConflict("invalid_capture_alias")
    configured=os.environ.get("LI_IMPORT_CAPTURE_DIR")
    if not configured:raise VaultConflict("capture_directory_unconfigured")
    root=Path(configured).resolve(strict=True)
    candidate=(root/alias).resolve(strict=True)
    if not root.is_dir() or not candidate.is_relative_to(root) or not candidate.is_file():
        raise VaultConflict("capture_alias_escape")
    return candidate


def handle_document_import(session: Session,job: Job) -> None:
    job_id,token,worker_id=job.id,job.claim_token,job.claimed_by
    if not token or not worker_id:raise VaultConflict("unclaimed_import")
    checkpoint=dict(job.checkpoint_json or {})
    if job.scope_type!="import_batch" or checkpoint.get('batch_id')!=job.scope_id:
        raise VaultConflict("invalid_import_job")
    bid=job.scope_id
    batch=session.get(ImportBatch,bid)
    if batch is None or batch.policy_version!=job.policy_version:raise VaultConflict("import_plan_missing")
    aid=batch.source_account_id
    path=configured_capture(checkpoint.get('capture_alias'))
    next_index=checkpoint.get('next_index',0)
    if type(next_index) is not int or next_index<0:raise VaultConflict("invalid_import_checkpoint")
    with CaptureReader(path,CaptureLimits(max_file_bytes=8*1024*1024)) as reader:
        adapter=select_document_adapter(reader)
        if reader.manifest_digest!=checkpoint.get('snapshot'):
            raise VaultConflict("import_snapshot_changed")
        from littleinfinity.storage.vault import SourceAccount
        account=session.get(SourceAccount,aid)
        if account is None or account.provider!=adapter.family or batch.parser_version!=adapter.version:
            raise VaultConflict('import_adapter_changed')
        if len(reader.inventory())!=batch.expected_units or next_index>batch.expected_units:
            raise VaultConflict("import_checkpoint_mismatch")
        for index,outcome in enumerate(verified_document_units(reader,adapter)):
            if index<next_index:continue
            raw=outcome.raw_bytes
            lock_account(session,aid)
            guard_job_effects(session,job_id,worker_id=worker_id,claim_token=token)
            commit_unit(session,bid,outcome.entry.selector,raw,outcome.document)
            checkpoint={**checkpoint,'next_index':index+1}
            session.execute(Job.__table__.update().where(Job.id==job_id,Job.claim_token==token)
                            .values(checkpoint_json=checkpoint))
            session.commit()
        lock_account(session,aid)
        guard_job_effects(session,job_id,worker_id=worker_id,claim_token=token)
        finish_batch(session,bid)
        session.execute(Job.__table__.update().where(Job.id==job_id,Job.claim_token==token)
                        .values(checkpoint_json={**checkpoint,'reconciled':True}))
        session.commit()


def enqueue_import(engine,path: Path,*,account_key: str,policy_version: str,expected_snapshot: str) -> dict:
    if os.environ.get("LI_ENABLE_DOCUMENT_IMPORT_HANDLER")!="1":raise VaultConflict("import_handler_disabled")
    from littleinfinity.ingestion.pipeline.documents import InputUnit,begin_batch,register_account
    from littleinfinity.jobs.service import create_job
    resolved=path.resolve(strict=True)
    if configured_capture(resolved.name)!=resolved:raise VaultConflict("capture_alias_escape")
    with CaptureReader(resolved,CaptureLimits(max_file_bytes=8*1024*1024)) as reader:
        adapter=select_document_adapter(reader)
        if reader.manifest_digest!=expected_snapshot:
            raise VaultConflict("import_snapshot_changed")
        # Validate all input before the plan becomes runnable.
        for _ in verified_document_units(reader,adapter):pass
        with Session(engine) as session,session.begin():
            aid=register_account(session,adapter.family,account_key)
            bid=begin_batch(session,aid,reader.manifest_digest,[InputUnit(e.selector,e.sha256,e.size) for e in reader.inventory()],
                            parser_version=adapter.version,policy_version=policy_version)
        with Session(engine) as session:
            job=create_job(session,job_type="imports.documents",idempotency_key="document-import:"+bid,
                scope_type="import_batch",scope_id=bid,policy_version=policy_version,
                checkpoint_json={'batch_id':bid,'capture_alias':resolved.name,'snapshot':reader.manifest_digest,'next_index':0})
            return {'account_id':aid,'batch_id':bid,'job_id':job.id}
