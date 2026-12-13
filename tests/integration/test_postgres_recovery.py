"""Backup/restore proves retained content survival and quarantine in synthetic DBs."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.pipeline.documents import InputUnit,begin_batch,commit_unit,finish_batch,register_account
from littleinfinity.recovery.postgres import backup,restore,RecoveryError
from littleinfinity.retrieval.documents import search_documents,open_document
from littleinfinity.storage.database import assert_database_ready


@pytest.fixture
def recovery_databases():
    url=os.environ.get("LI_TEST_DATABASE_URL")
    if not url:pytest.skip("disposable Postgres required")
    from tests.integration.pg_gate_guard import assert_disposable_postgres_test_target
    assert_disposable_postgres_test_target(url)
    parsed=make_url(url)
    admin=create_engine(parsed.set(database="postgres"),isolation_level="AUTOCOMMIT")
    suffix=uuid4().hex
    names=["li_recovery_test_"+suffix,"li_restore_"+suffix]
    with admin.connect() as conn:
        for name in names:conn.execute(text('CREATE DATABASE "'+name+'"'))
    source=parsed.set(database=names[0]).render_as_string(hide_password=False)
    target=parsed.set(database=names[1]).render_as_string(hide_password=False)
    env={**os.environ,"LI_DATABASE_URL":source}
    result=subprocess.run([sys.executable,"-m","alembic","-c","backend/alembic.ini","upgrade","head"],env=env,capture_output=True)
    assert result.returncode==0,"synthetic migration failed"
    try:yield source,target
    finally:
        with admin.connect() as conn:
            for name in names:conn.execute(text('DROP DATABASE "'+name+'" WITH (FORCE)'))
        admin.dispose()


def test_verified_restore_and_input_independence(recovery_databases,tmp_path):
    source,target=recovery_databases
    bin_dir=Path(os.environ.get("LI_PG_BIN", "C:/Program Files/PostgreSQL/17/bin")) if os.name=="nt" else None
    engine=create_engine(source)
    raw="# Synthetic project\nRemember watercolor.".encode()
    digest=hashlib.sha256(raw).hexdigest()
    candidate=DocumentCandidate("notion","synthetic-page","page.md",digest,raw,raw.decode(),"Synthetic project")
    with Session(engine) as s,s.begin():
        aid=register_account(s,"notion","recovery-synthetic")
        bid=begin_batch(s,aid,"b"*64,[InputUnit("page.md",digest,len(raw))],parser_version="notion-markdown-v1",policy_version="synthetic")
    with Session(engine) as s,s.begin():commit_unit(s,bid,"page.md",raw,candidate);finish_batch(s,bid)
    location=tmp_path/"snapshot"
    manifest=backup(source,location,bin_dir=bin_dir)
    assert manifest['table_counts']['source_evidences']==1
    with pytest.raises(RecoveryError,match="trusted_backup_required"):restore(location,target,bin_dir=bin_dir)
    preexisting=create_engine(target)
    held=preexisting.connect()
    held.execute(text("SELECT 1"));held.rollback()
    result=restore(location,target,trusted_local_backup=True,bin_dir=bin_dir)
    assert result['state']=='quarantined'
    with pytest.raises(RuntimeError,match="vault_restore_quarantined"):assert_database_ready(held)
    held.close();preexisting.dispose()
    recovered=create_engine(target)
    with recovered.connect() as conn:
        with pytest.raises(RuntimeError,match="vault_restore_quarantined"):assert_database_ready(conn)
        assert conn.scalar(text('SELECT count(*) FROM source_evidences'))==1
    with Session(recovered) as s:
        with pytest.raises(RuntimeError,match="vault_restore_quarantined"):search_documents(s,aid,"watercolor")
    # Test-only operator releases a fresh synthetic snapshot with no deletions.
    # Production release requires independent current deletion/review reconciliation.
    with recovered.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        name=make_url(target).database
        conn.execute(text('ALTER DATABASE "'+name+'" RESET li.recovery_quarantined'))
    recovered.dispose();engine.dispose()
    with Session(recovered) as s:
        hit=search_documents(s,aid,"watercolor")[0]
        assert open_document(s,aid,hit['evidence_id'])['text']==raw.decode()
    with pytest.raises(RecoveryError,match="restore_target_not_empty"):restore(location,target,trusted_local_backup=True,bin_dir=bin_dir)
    manifest['dump_sha256']='0'*64
    (location/'manifest.json').write_text(json.dumps(manifest))
    with pytest.raises(RecoveryError,match="backup_verification_failed"):restore(location,target,trusted_local_backup=True,bin_dir=bin_dir)
    recovered.dispose()
