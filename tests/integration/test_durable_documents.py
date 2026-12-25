"""Synthetic migrated vault journey; never reads personal exports."""
import hashlib
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from uuid import uuid4
import zlib

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.adapters.notion import inventory_outcomes, ADAPTER_VERSION
from littleinfinity.ingestion.readers.capture import CaptureReader
from littleinfinity.ingestion.pipeline.documents import (
    InputUnit, ImportConflict, begin_batch, commit_unit, exclude_record, finish_batch, register_account,
)
from littleinfinity.retrieval.documents import open_document, search_documents
from littleinfinity.storage.vault import SourceEvidence, SourceRecord, VaultChange


@pytest.fixture(scope="module", params=["sqlite", "postgresql"])
def vault_engine(request, tmp_path_factory):
    if request.param == "postgresql":
        url = os.environ.get("LI_TEST_DATABASE_URL")
        if not url:
            pytest.skip("explicit disposable PostgreSQL URL required")
        from tests.integration.pg_gate_guard import assert_disposable_postgres_test_target
        assert_disposable_postgres_test_target(url)
    else:
        url = "sqlite+pysqlite:///" + (tmp_path_factory.mktemp("documents") / "vault.db").as_posix()
    env = {**os.environ, "LI_DATABASE_URL": url, "LI_TEST_DATABASE": "1"}
    result = subprocess.run([sys.executable, "-m", "alembic", "-c", "backend/alembic.ini", "upgrade", "head"],
                            env=env, capture_output=True, text=True)
    assert result.returncode == 0, "Synthetic migration failed"
    engine = create_engine(url)
    yield engine
    engine.dispose()


def candidate(raw=b"# Project\nRemember watercolor", selector="page.md", key="page"):
    return DocumentCandidate(source_family="notion", source_key=key, selector=selector,
        sha256=hashlib.sha256(raw).hexdigest(), raw_bytes=raw, text=raw.decode(), title="Project")


def setup_batch(engine, docs):
    with Session(engine) as s, s.begin():
        aid = register_account(s, "notion", "synthetic-" + str(uuid4()))
        bid = begin_batch(s, aid, "a" * 64, [InputUnit(d.selector, d.sha256, len(d.raw_bytes)) for d in docs],
                          parser_version=ADAPTER_VERSION, policy_version="local-test-v1")
    return aid, bid


def test_capture_to_retained_search_after_input_removal(vault_engine, tmp_path):
    capture = tmp_path / "capture.sqlite"
    raw = "# रंग\nRemember watercolor".encode()
    selector = "Note 0123456789abcdef0123456789abcdef.md"
    db = sqlite3.connect(capture)
    db.executescript("CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);"
                     "CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);"
                     "CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));")
    db.executemany("INSERT INTO metadata VALUES (?,?)", [("source", "notion"), ("parser_version", "personal-export-capture-v1"), ("verified", "true")])
    db.execute("INSERT INTO file VALUES (1,?,?,?)", (selector,len(raw),hashlib.sha256(raw).hexdigest()))
    db.execute("INSERT INTO chunk VALUES (1,0,?,?)", (len(raw),zlib.compress(raw)))
    csv_raw=b"Name,Name\na,b\n"
    db.execute("INSERT INTO file VALUES (2,?,?,?)", ("table.csv",len(csv_raw),hashlib.sha256(csv_raw).hexdigest()))
    db.execute("INSERT INTO chunk VALUES (2,0,?,?)", (len(csv_raw),zlib.compress(csv_raw)))
    db.commit(); db.close()
    from littleinfinity.ingestion.pipeline.notion_capture import process_capture
    preview=process_capture(capture)
    assert preview["units"]==2
    with pytest.raises(ImportConflict,match="snapshot_changed"):
        process_capture(capture,engine=vault_engine,account_key="test",policy_version="test",expected_snapshot="wrong")
    result=process_capture(capture,engine=vault_engine,account_key="synthetic-"+str(uuid4()),policy_version="test-v1",expected_snapshot=preview["snapshot"])
    aid=result["account_id"]
    assert result["dispositions"]=={"imported_new":1,"unsupported_preserved":1}
    from littleinfinity.storage.vault import SourceFile
    with Session(vault_engine) as s:
        assert s.scalar(select(SourceFile.raw_bytes).where(SourceFile.import_batch_id==result["batch_id"],SourceFile.relative_path=="table.csv"))==csv_raw
    capture.unlink()
    with Session(vault_engine) as s:
        hits = search_documents(s,aid,"watercolor")
        assert len(hits)==1
        assert open_document(s,aid,hits[0]["evidence_id"])["text"]==raw.decode()
        assert open_document(s,"another-account",hits[0]["evidence_id"]) is None
        assert search_documents(s,aid,"%") == []


def test_resume_reimport_revision_and_exclusion(vault_engine):
    d = candidate(); aid,bid = setup_batch(vault_engine,[d])
    for _ in range(2):
        with Session(vault_engine) as s, s.begin():
            assert commit_unit(s,bid,d.selector,d.raw_bytes,d)=="imported_new"
    with Session(vault_engine) as s, s.begin():
        finish_batch(s,bid)
        bid2 = begin_batch(s,aid,"b"*64,[InputUnit(d.selector,d.sha256,len(d.raw_bytes))],parser_version=ADAPTER_VERSION,policy_version="local-test-v1")
    with Session(vault_engine) as s, s.begin():
        assert commit_unit(s,bid2,d.selector,d.raw_bytes,d)=="observed_unchanged"
        finish_batch(s,bid2)
    changed=candidate(b"# Project\nPrefer mornings",selector="moved.md")
    with Session(vault_engine) as s, s.begin():
        bid3=begin_batch(s,aid,"c"*64,[InputUnit(changed.selector,changed.sha256,len(changed.raw_bytes))],parser_version=ADAPTER_VERSION,policy_version="local-test-v1")
    with Session(vault_engine) as s, s.begin():
        commit_unit(s,bid3,changed.selector,changed.raw_bytes,changed);finish_batch(s,bid3)
    with Session(vault_engine) as s:
        hit=search_documents(s,aid,"mornings")[0];rid=hit["id"]
        assert search_documents(s,aid,"watercolor")==[]
        assert s.scalar(select(func.count()).select_from(SourceEvidence).where(SourceEvidence.source_record_id==rid))==2
        assert s.scalar(select(func.count()).select_from(VaultChange).where(VaultChange.record_id==rid))==2
    with Session(vault_engine) as s,s.begin():exclude_record(s,rid)
    with Session(vault_engine) as s:
        assert search_documents(s,aid,"mornings")==[]
        assert open_document(s,aid,hit["evidence_id"]) is None
    with Session(vault_engine) as s,s.begin():
        with pytest.raises(ImportConflict,match="policy_changed"):
            commit_unit(s,bid3,changed.selector,changed.raw_bytes,changed)


def test_incomplete_and_changed_input(vault_engine):
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():
        with pytest.raises(ImportConflict,match="batch_incomplete"):finish_batch(s,bid)
        with pytest.raises(ImportConflict,match="input_changed"):commit_unit(s,bid,d.selector,b"changed",d)
    with Session(vault_engine) as s:
        assert search_documents(s,aid,"Project")==[]


def test_concurrent_commit_is_one_effect(vault_engine):
    if vault_engine.dialect.name != "postgresql":
        pytest.skip("requires real row locks")
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    d=candidate();aid,bid=setup_batch(vault_engine,[d]);barrier=Barrier(2)
    def commit():
        with Session(vault_engine) as s,s.begin():
            barrier.wait(timeout=10)
            return commit_unit(s,bid,d.selector,d.raw_bytes,d)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(commit);b=pool.submit(commit)
        assert a.result(timeout=20)==b.result(timeout=20)=="imported_new"
    with Session(vault_engine) as s:
        records=s.scalars(select(SourceRecord.id).where(SourceRecord.source_account_id==aid)).all()
        assert len(records)==1
        assert s.scalar(select(func.count()).select_from(VaultChange).where(VaultChange.record_id==records[0]))==1


def test_authenticated_document_api(vault_engine, monkeypatch):
    from fastapi.testclient import TestClient
    from littleinfinity.api.app import create_app
    from littleinfinity.api.security import SESSION_COOKIE_NAME
    from littleinfinity.storage import database
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,d.selector,d.raw_bytes,d);finish_batch(s,bid)
    monkeypatch.setattr(database,"_engine",vault_engine)
    monkeypatch.setattr(database,"_session_factory",None)

    app=create_app()
    with TestClient(app, base_url="http://127.0.0.1") as client:
        assert client.get("/api/v1/documents/search",params={"account_id":aid,"q":"watercolor"}).status_code==401
        client.cookies.set(SESSION_COOKIE_NAME,app.state.auth.issue_session().session_id)
        result=client.get("/api/v1/documents/search",params={"account_id":aid,"q":"watercolor"})
        assert result.status_code==200 and result.headers['cache-control']=='no-store'
        eid=result.json()['items'][0]['evidence_id']
        assert client.get(f"/api/v1/documents/{eid}",params={"account_id":aid}).json()['text']==d.text
        with Session(vault_engine) as s,s.begin():exclude_record(s,result.json()['items'][0]['id'])
        assert client.get(f"/api/v1/documents/{eid}",params={"account_id":aid}).status_code==404
    monkeypatch.setattr(database,"_session_factory",None)


def test_derivative_lineage_rejection_and_new_evidence_invalidation(vault_engine):
    from littleinfinity.privacy.derivatives import publish_artifact,read_artifact,reject_artifact
    from littleinfinity.storage.vault import SourceAccount, ArtifactDependency
    d=candidate();aid,bid=setup_batch(vault_engine,[d])
    with Session(vault_engine) as s,s.begin():
        commit_unit(s,bid,d.selector,d.raw_bytes,d);finish_batch(s,bid)
    with Session(vault_engine) as s,s.begin():
        eid=search_documents(s,aid,"watercolor")[0]["evidence_id"]
        account=s.get(SourceAccount,aid)
        args=dict(kind="synthetic-claim",payload="A proposed interpretation",recipe="manual-v1",
            expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch,evidence_ids=(eid,))
        parent=publish_artifact(s,aid,**args)
        assert publish_artifact(s,aid,**args)==parent
        child=publish_artifact(s,aid,kind="summary",payload="Derived synopsis",recipe="manual-v1",
            expected_policy_epoch=account.policy_epoch,expected_corpus_epoch=account.corpus_epoch,evidence_ids=(),parent_ids=(parent,))
        assert s.get(ArtifactDependency,(parent,child)) is not None
    with Session(vault_engine,autoflush=False) as s,s.begin():
        reject_artifact(s,aid,parent)
        assert read_artifact(s,aid,parent) is None
        assert read_artifact(s,aid,child) is None
    with Session(vault_engine) as s,s.begin():
        assert read_artifact(s,aid,parent) is None
        assert read_artifact(s,aid,child) is None
        account=s.get(SourceAccount,aid)
        with pytest.raises(ImportConflict,match="interpretation_rejected"):
            publish_artifact(s,aid,**{**args,"expected_corpus_epoch":account.corpus_epoch})
        with pytest.raises(ImportConflict,match="derivation_inputs_changed"):
            publish_artifact(s,aid,**args)
        fresh=publish_artifact(s,aid,**{**args,"payload":"A corrected interpretation","expected_corpus_epoch":account.corpus_epoch})
    extra=candidate(b"# Another\nCounterexample",selector="other.md",key="other")
    with Session(vault_engine) as s,s.begin():
        next_batch=begin_batch(s,aid,"e"*64,[InputUnit(extra.selector,extra.sha256,len(extra.raw_bytes))],parser_version=ADAPTER_VERSION,policy_version="local-test-v1")
    with Session(vault_engine) as s,s.begin():commit_unit(s,next_batch,extra.selector,extra.raw_bytes,extra)
    with Session(vault_engine) as s:
        # New counterevidence has no edge to the prior artifact; scope epoch covers it.
        assert read_artifact(s,aid,fresh) is None
