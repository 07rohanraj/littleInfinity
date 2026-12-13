"""A contrasting synthetic adapter uses the same pipeline and durable worker."""
from dataclasses import replace
import sqlite3
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import func,select
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine
from tests.unit.test_capture_document_ingestion import make_capture
from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.intake import document_adapters as dispatch
from littleinfinity.ingestion.pipeline.capture_documents import process_capture
from littleinfinity.ingestion.readers.capture import CaptureReader
from littleinfinity.jobs.handlers.document_import import enqueue_import,handle_document_import
from littleinfinity.jobs.service import claim_next_job,mark_job_done,mark_job_failed
from littleinfinity.retrieval.documents import search_documents
from littleinfinity.storage.vault import SourceAccount,SourceRecord,VaultConflict


def configure(tmp_path,monkeypatch):
    path=tmp_path/'synthetic.sqlite'
    make_capture(path,[('first.note',b'Synthetic retained watercolor'),('second.note',b'Another source-neutral note')])
    with sqlite3.connect(path) as db:db.execute("UPDATE metadata SET value='synthetic' WHERE key='source'")
    def validate(entries):
        if not entries or any(not entry.selector.endswith('.note') for entry in entries):raise ValueError('not_synthetic')
    def outcomes(reader):
        for entry in reader.inventory():
            raw=reader.read(entry)
            yield SimpleNamespace(entry=entry,disposition='document',document=DocumentCandidate(
                'synthetic',entry.selector,entry.selector,entry.sha256,raw,raw.decode(),'Synthetic note',
                media_type='text/plain',adapter_version='synthetic-document-v1'))
    adapter=dispatch.DocumentAdapter('synthetic','synthetic-document-v1',validate,outcomes)
    monkeypatch.setattr(dispatch,'available_document_adapters',lambda:(adapter,))
    monkeypatch.setenv('LI_ENABLE_DOCUMENT_IMPORT_HANDLER','1')
    monkeypatch.setenv('LI_IMPORT_CAPTURE_DIR',str(tmp_path))
    return path,adapter


def test_generic_source_preview_worker_and_retained_search(vault_engine,tmp_path,monkeypatch):
    path,_=configure(tmp_path,monkeypatch)
    preview=process_capture(path)
    ids=enqueue_import(vault_engine,path,account_key='synthetic-'+str(uuid4()),policy_version='test',expected_snapshot=preview['snapshot'])
    with Session(vault_engine) as s:
        job=claim_next_job(s,worker_id='generic',lease_seconds=60)
        assert job.id==ids['job_id']
    with Session(vault_engine) as s:
        handle_document_import(s,job)
        assert mark_job_done(s,job.id,worker_id='generic',claim_token=job.claim_token).status=='done'
    path.unlink()
    with Session(vault_engine) as s:
        assert s.get(SourceAccount,ids['account_id']).provider=='synthetic'
        assert len(search_documents(s,ids['account_id'],'watercolor'))==1


def test_worker_refuses_adapter_version_change_before_any_effect(vault_engine,tmp_path,monkeypatch):
    path,adapter=configure(tmp_path,monkeypatch)
    preview=process_capture(path)
    ids=enqueue_import(vault_engine,path,account_key='synthetic-'+str(uuid4()),policy_version='test',expected_snapshot=preview['snapshot'])
    with Session(vault_engine) as s:job=claim_next_job(s,worker_id='generic',lease_seconds=60)
    monkeypatch.setattr(dispatch,'available_document_adapters',lambda:(replace(adapter,version='synthetic-document-v2'),))
    with Session(vault_engine) as s:
        with pytest.raises(VaultConflict,match='import_adapter_changed'):handle_document_import(s,job)
        assert s.scalar(select(func.count()).select_from(SourceRecord).where(SourceRecord.source_account_id==ids['account_id']))==0
        mark_job_failed(s,job.id,worker_id='generic',claim_token=job.claim_token,error_code='adapter_changed')


def test_incomplete_adapter_coverage_prevents_plan_creation(vault_engine,tmp_path,monkeypatch):
    path,adapter=configure(tmp_path,monkeypatch)
    truncated=replace(adapter,outcomes=lambda reader:iter(list(adapter.outcomes(reader))[:1]))
    monkeypatch.setattr(dispatch,'available_document_adapters',lambda:(truncated,))
    key='bad-source-'+str(uuid4())
    with CaptureReader(path) as reader:snapshot=reader.manifest_digest
    with pytest.raises(ValueError,match='incomplete_coverage'):
        process_capture(path,engine=vault_engine,account_key=key,policy_version='test',expected_snapshot=snapshot)
    with Session(vault_engine) as s:
        assert s.scalar(select(func.count()).select_from(SourceAccount).where(SourceAccount.external_account_key==key))==0


@pytest.mark.parametrize('failure',['ambiguous','label_mismatch','duplicate_unit','candidate_version'])
def test_dispatch_rejects_ambiguous_labels_and_invalid_adapter_contracts(tmp_path,monkeypatch,failure):
    path,adapter=configure(tmp_path,monkeypatch)
    if failure=='ambiguous':
        monkeypatch.setattr(dispatch,'available_document_adapters',lambda:(adapter,replace(adapter,family='another')))
        expected='ambiguous'
    elif failure=='label_mismatch':
        with sqlite3.connect(path) as db:db.execute("UPDATE metadata SET value='wrong' WHERE key='source'")
        expected='label_mismatch'
    elif failure=='duplicate_unit':
        def duplicates(reader):
            units=list(adapter.outcomes(reader));return iter([units[0],*units])
        monkeypatch.setattr(dispatch,'available_document_adapters',lambda:(replace(adapter,outcomes=duplicates),))
        expected='invalid_coverage'
    else:
        monkeypatch.setattr(dispatch,'available_document_adapters',lambda:(replace(adapter,version='different-v2'),))
        expected='contract_mismatch'
    with pytest.raises(ValueError,match=expected):process_capture(path)


def test_shared_cli_preview_never_opens_database(tmp_path,monkeypatch,capsys):
    from littleinfinity.ingestion.intake import cli
    path,_=configure(tmp_path,monkeypatch)
    monkeypatch.setattr(cli,'get_engine',lambda:pytest.fail('preview opened database'))
    assert cli.main([str(path)])==0
    output=capsys.readouterr().out
    assert 'synthetic-document-v1' in output and 'watercolor' not in output
