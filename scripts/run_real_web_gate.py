"""Synthetic full-stack gate with its own fresh PostgreSQL database and processes.

Run from the repository root: python -m scripts.run_real_web_gate. Requires an
explicit disposable loopback LI_TEST_DATABASE_URL and destructive-test opt-in.
Never opens Data/, personal captures, a configured owner vault or external AI.
"""
import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import secrets
import signal
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen
from uuid import uuid4
import zlib

from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from tests.integration.pg_gate_guard import assert_disposable_postgres_test_target


ROOT = Path(__file__).resolve().parents[1]


def _seed(engine, directory):
    from littleinfinity.ingestion.pipeline.capture_documents import process_capture
    from littleinfinity.intelligence.statements import EvidenceSpan, Statement, publish_statement
    from littleinfinity.jobs.handlers.document_import import enqueue_import, handle_document_import
    from littleinfinity.jobs.service import claim_next_job, mark_job_done
    from littleinfinity.privacy.identity import register_source_identity
    from littleinfinity.retrieval.documents import search_documents
    from littleinfinity.storage.vault import SourceAccount

    path = directory / "synthetic.sqlite"
    raw = "# Synthetic preference\nI prefer tea.\nRemember watercolor and जलरंग.".encode()
    selector = "Synthetic preference 0123456789abcdef0123456789abcdef.md"
    with closing(sqlite3.connect(path)) as db:
        db.executescript("CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT);"
            "CREATE TABLE file(id INTEGER PRIMARY KEY,selector TEXT,size INTEGER,sha256 TEXT);"
            "CREATE TABLE chunk(file_id INTEGER,seq INTEGER,raw_size INTEGER,data BLOB,PRIMARY KEY(file_id,seq));")
        db.executemany("INSERT INTO metadata VALUES (?,?)", [("source", "notion"),
            ("parser_version", "personal-export-capture-v1"), ("verified", "true")])
        db.execute("INSERT INTO file VALUES (1,?,?,?)", (selector, len(raw), hashlib.sha256(raw).hexdigest()))
        db.execute("INSERT INTO chunk VALUES (1,0,?,?)", (len(raw), zlib.compress(raw)))
        db.commit()
    os.environ["LI_IMPORT_CAPTURE_DIR"] = str(directory)
    os.environ["LI_ENABLE_DOCUMENT_IMPORT_HANDLER"] = "1"
    plan = process_capture(path)
    ids = enqueue_import(engine, path, account_key="synthetic-web-gate", policy_version="synthetic-v1",
        expected_snapshot=plan["snapshot"])
    with Session(engine) as session:
        job = claim_next_job(session, worker_id="synthetic-web-worker", lease_seconds=120)
        if job is None or job.id != ids["job_id"]:
            raise RuntimeError("synthetic_job_not_claimed")
    with Session(engine) as session:
        handle_document_import(session, job)
        mark_job_done(session, job.id, worker_id=job.claimed_by, claim_token=job.claim_token)
    path.unlink()  # The only original is synthetic; evidence must now survive disconnect.
    with Session(engine) as session, session.begin():
        aid = ids["account_id"]
        hit = search_documents(session, aid, "watercolor")[0]
        person = register_source_identity(session, aid, kind="person", key_scheme="fixture", source_key="self")
        account = session.get(SourceAccount, aid)
        text = raw.decode()
        start = text.index("I prefer tea")
        claim = publish_statement(session, aid, statement=Statement("preference", person, "drink", "tea"),
            spans=(EvidenceSpan(hit["evidence_id"], start, start + 12, "I prefer tea"),),
            recipe="synthetic-manual-v1", work_key="drink", expected_policy_epoch=account.policy_epoch,
            expected_corpus_epoch=account.corpus_epoch)
    return aid, claim


def _stop(process):
    if process is None or process.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    else:
        os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            process.kill()
        else:
            os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-port", type=int, default=18891)
    parser.add_argument("--web-port", type=int, default=5194)
    args = parser.parse_args()
    if (not 1024 <= args.api_port <= 65535 or not 1024 <= args.web_port <= 65535
            or args.api_port == args.web_port):
        raise ValueError("invalid_synthetic_gate_ports")
    url = make_url(assert_disposable_postgres_test_target(os.environ.get("LI_TEST_DATABASE_URL")))
    if url.host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("synthetic_web_gate_requires_loopback_database")
    for port in (args.api_port, args.web_port):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", port))
    name = "li_web_test_" + uuid4().hex
    master = create_engine(url.set(database="postgres", query={}), isolation_level="AUTOCOMMIT", hide_parameters=True)
    engine = None
    api = None
    browser = None
    created = False
    stage = "create"
    try:
        with master.connect() as connection:
            connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
        created = True
        target = url.set(database=name, query={}).render_as_string(hide_password=False)
        env = {**os.environ, "LI_DATABASE_URL": target, "LI_TEST_DATABASE": "1",
            "PYTHONPATH": str(ROOT / "backend" / "src"), "OTEL_SDK_DISABLED": "true"}
        stage = "migrate"
        migration = subprocess.run([sys.executable, "-m", "alembic", "-c", str(ROOT / "backend/alembic.ini"),
            "upgrade", "head"], cwd=ROOT, env=env, capture_output=True, timeout=120)
        if migration.returncode:
            raise RuntimeError("synthetic_migration_failed")
        engine = create_engine(target, hide_parameters=True)
        stage = "import"
        with tempfile.TemporaryDirectory(prefix="li-synthetic-web-") as temporary:
            directory = Path(temporary).resolve()
            if directory.parent != Path(tempfile.gettempdir()).resolve():
                raise RuntimeError("synthetic_temp_scope_mismatch")
            aid, claim = _seed(engine, directory)
        password = secrets.token_urlsafe(32)
        from littleinfinity.api.security import hash_passphrase
        env.update({"LI_OWNER_PASSPHRASE_HASH": hash_passphrase(password), "LI_ENABLE_JOB_CREATION": "0",
            "LI_ENABLE_DOCUMENT_IMPORT_HANDLER": "0"})
        stage = "api"
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        api = subprocess.Popen([sys.executable, "-m", "uvicorn", "littleinfinity.api.app:create_app", "--factory",
            "--host", "127.0.0.1", "--port", str(args.api_port), "--no-access-log"], cwd=ROOT, env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags,
            start_new_session=os.name != "nt")
        endpoint = f"http://127.0.0.1:{args.api_port}"
        for _ in range(100):
            if api.poll() is not None:
                raise RuntimeError("synthetic_api_failed")
            try:
                with urlopen(endpoint + "/api/v1/health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, OSError):
                time.sleep(0.2)
        else:
            raise RuntimeError("synthetic_api_timeout")
        stage = "browser"
        browser_env = {**env, "LI_REAL_WEB_GATE": "1", "LI_WEB_GATE_ACCOUNT": aid,
            "LI_WEB_GATE_CLAIM": claim, "LI_WEB_GATE_PASSWORD": password,
            "LI_E2E_API_ORIGIN": endpoint, "LI_E2E_PORT": str(args.web_port)}
        browser = subprocess.Popen(["node", "node_modules/@playwright/test/cli.js", "test", "e2e/real-vault.spec.ts"],
            cwd=ROOT / "apps/web", env=browser_env, creationflags=flags, start_new_session=os.name != "nt")
        if browser.wait(timeout=240):
            raise RuntimeError("synthetic_browser_failed")
        stage = "verify"
        from littleinfinity.storage.vault import DerivedArtifact, SourceRecord
        with Session(engine) as session:
            if not session.get(DerivedArtifact, claim).rejected:
                raise RuntimeError("synthetic_rejection_not_persisted")
            record = session.scalar(select(SourceRecord).where(SourceRecord.source_account_id == aid))
            if record is None or record.excluded:
                raise RuntimeError("synthetic_original_not_preserved")
        print("Real browser/API/PostgreSQL gate passed; original synthetic capture was disconnected.", flush=True)
        return 0
    except Exception as error:
        from littleinfinity.storage.vault import VaultConflict
        code = str(error) if isinstance(error, VaultConflict) else type(error).__name__
        print(f"Synthetic web gate failed at stage: {stage}; code: {code}", flush=True)
        return 1
    finally:
        _stop(browser)
        _stop(api)
        if engine is not None:
            engine.dispose()
        if created:
            # Name is generated here, never a supplied database name.
            with master.connect() as connection:
                connection.exec_driver_sql(f'DROP DATABASE "{name}" WITH (FORCE)')
        master.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
