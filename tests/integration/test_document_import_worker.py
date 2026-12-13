from datetime import datetime,timedelta,timezone
import hashlib
import sqlite3
from uuid import uuid4
import zlib

import pytest
from sqlalchemy import func,select,update
from sqlalchemy.orm import Session

from tests.integration.test_durable_documents import vault_engine
from littleinfinity.ingestion.pipeline.notion_capture import process_capture
from littleinfinity.jobs.handlers import document_import
from littleinfinity.jobs.service import claim_next_job,mark_job_done,mark_cancel_requested,mark_job_failed
from littleinfinity.jobs.errors import LostJobClaim
from littleinfinity.storage.models import Job
from littleinfinity.storage.vault import SourceRecord,VaultChange,ImportBatch


def capture(tmp_path):
    path=tmp_path/'notion.sqlite';db=sqlite3.connect(path)
    db.executescript('CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));')
    db.executemany('INSERT INTO metadata VALUES (?,?)',[('source','notion'),('parser_version','personal-export-capture-v1'),('verified','true')])
    for i in (1,2):
        raw=f'# Synthetic {i}\nRemember project {i}'.encode();name=f'Page {i:032x}.md'
        db.execute('INSERT INTO file VALUES (?,?,?,?)',(i,name,len(raw),hashlib.sha256(raw).hexdigest()))
        db.execute('INSERT INTO chunk VALUES (?,0,?,?)',(i,len(raw),zlib.compress(raw)))
    db.commit();db.close();return path


def enqueue(engine,tmp_path,monkeypatch):
    path=capture(tmp_path);monkeypatch.setenv('LI_IMPORT_CAPTURE_DIR',str(tmp_path))
    monkeypatch.setenv('LI_ENABLE_DOCUMENT_IMPORT_HANDLER','1')
    preview=process_capture(path)
    return document_import.enqueue_import(engine,path,account_key='synthetic-'+str(uuid4()),policy_version='test',expected_snapshot=preview['snapshot'])


def test_checkpoint_survives_crash_and_reclaim(vault_engine,tmp_path,monkeypatch):
    ids=enqueue(vault_engine,tmp_path,monkeypatch)
    with Session(vault_engine) as s:job=claim_next_job(s,worker_id='old',lease_seconds=60);assert job.id==ids['job_id']
    original=document_import.commit_unit;calls=0
    def crash_before_second(*a,**kw):
        nonlocal calls
        calls+=1
        if calls==2:raise SystemExit('synthetic process death')
        return original(*a,**kw)
    monkeypatch.setattr(document_import,'commit_unit',crash_before_second)
    with Session(vault_engine) as s:
        with pytest.raises(SystemExit):document_import.handle_document_import(s,job)
    with Session(vault_engine) as s,s.begin():
        j=s.get(Job,job.id);assert j.checkpoint_json['next_index']==1
        s.execute(update(Job).where(Job.id==job.id).values(lease_expires_at=datetime.now(timezone.utc)-timedelta(seconds=10)))
    monkeypatch.setattr(document_import,'commit_unit',original)
    with Session(vault_engine) as s:current=claim_next_job(s,worker_id='new',lease_seconds=60);assert current.id==job.id
    with Session(vault_engine) as s:document_import.handle_document_import(s,current)
    with Session(vault_engine) as s:
        assert s.get(Job,job.id).checkpoint_json['reconciled'] is True
        assert s.scalar(select(func.count()).select_from(SourceRecord).where(SourceRecord.source_account_id==ids['account_id']))==2
        assert s.scalar(select(func.count()).select_from(VaultChange).where(VaultChange.account_id==ids['account_id']))==2
        assert s.get(ImportBatch,ids['batch_id']).status=='complete'
        assert mark_job_done(s,job.id,worker_id='new',claim_token=current.claim_token).status=='done'


def test_cancel_prevents_unit_effects(vault_engine,tmp_path,monkeypatch):
    ids=enqueue(vault_engine,tmp_path,monkeypatch)
    with Session(vault_engine) as s:job=claim_next_job(s,worker_id='worker',lease_seconds=60);assert job.id==ids['job_id']
    with Session(vault_engine) as s:mark_cancel_requested(s,s.get(Job,job.id))
    with Session(vault_engine) as s:
        with pytest.raises(LostJobClaim):document_import.handle_document_import(s,job)
    with Session(vault_engine) as s:
        assert s.scalar(select(func.count()).select_from(SourceRecord).where(SourceRecord.source_account_id==ids['account_id']))==0
        mark_job_failed(s,job.id,worker_id='worker',claim_token=job.claim_token,error_code='cancel_requested')


def test_new_owner_rejects_old_import_attempt(vault_engine,tmp_path,monkeypatch):
    ids=enqueue(vault_engine,tmp_path,monkeypatch)
    with Session(vault_engine) as s:old=claim_next_job(s,worker_id='same',lease_seconds=60);assert old.id==ids['job_id']
    with Session(vault_engine) as s,s.begin():s.execute(update(Job).where(Job.id==old.id).values(lease_expires_at=datetime.now(timezone.utc)-timedelta(seconds=10)))
    with Session(vault_engine) as s:current=claim_next_job(s,worker_id='same',lease_seconds=60)
    with Session(vault_engine) as s:
        with pytest.raises(LostJobClaim):document_import.handle_document_import(s,old)
    with Session(vault_engine) as s:
        assert s.scalar(select(func.count()).select_from(SourceRecord).where(SourceRecord.source_account_id==ids['account_id']))==0
        document_import.handle_document_import(s,current)
        assert mark_job_done(s,current.id,worker_id='same',claim_token=current.claim_token).status=='done'
