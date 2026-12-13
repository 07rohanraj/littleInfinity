"""Synthetic identity cases: no display-name merges, reversible owner decisions."""
from hashlib import sha256
from uuid import uuid4
import os
import subprocess
import sys

import pytest
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session

from littleinfinity.domain.identity import source_entity_id
from littleinfinity.domain.documents import DocumentCandidate
from littleinfinity.ingestion.pipeline.documents import begin_batch, commit_unit, InputUnit, register_account, exclude_record
from littleinfinity.privacy.identity import (
    add_alias, find_alias_candidates, propose_match, register_source_identity, resolved_component, review_match,
)
from littleinfinity.storage.identity import Entity, IdentityResolution, ResolutionRevision, SourceIdentity
from littleinfinity.storage.models import Base
from littleinfinity.storage.vault import SourceAccount, SourceEvidence, SourceRecord, VaultConflict


@pytest.fixture(scope="module")
def engine():
    pg_url=os.environ.get("LI_IDENTITY_TEST_DATABASE_URL")
    if pg_url:
        from tests.integration.pg_gate_guard import assert_disposable_postgres_test_target
        assert_disposable_postgres_test_target(pg_url)
        result=subprocess.run([sys.executable,"-m","alembic","-c","backend/alembic.ini","upgrade","20261213_000006"],
            env={**os.environ,"LI_DATABASE_URL":pg_url},capture_output=True,text=True)
        assert result.returncode==0,"identity migration failed"
    engine=create_engine(pg_url or "sqlite+pysqlite:///:memory:")
    @event.listens_for(engine,"connect")
    def foreign_keys(dbapi_connection,_):
        if not pg_url:dbapi_connection.execute("PRAGMA foreign_keys=ON")
    if not pg_url:Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


def seed(session,namespace="first"):
    aid=register_account(session,"synthetic",namespace+"-"+str(uuid4()))
    raw="# Team\nAlex and Alex work on Project Alpha.".encode()
    digest=sha256(raw).hexdigest()
    doc=DocumentCandidate(source_family="synthetic",source_key="doc",selector="doc.md",sha256=digest,
        raw_bytes=raw,text=raw.decode(),title="Team",adapter_version="synthetic-v1")
    bid=begin_batch(session,aid,"a"*64,[InputUnit("doc.md",digest,len(raw))],parser_version="synthetic-v1",policy_version="test")
    commit_unit(session,bid,"doc.md",raw,doc)
    session.flush()
    evidence=session.scalar(select(SourceEvidence.id).join(SourceRecord).where(SourceRecord.source_account_id==aid))
    return aid,evidence


def test_provider_ids_are_stable_and_names_are_only_candidates(engine):
    with Session(engine) as s,s.begin():
        aid,eid=seed(s)
        left=register_source_identity(s,aid,kind="person",key_scheme="provider-v1",source_key="user-1")
        right=register_source_identity(s,aid,kind="person",key_scheme="provider-v1",source_key="user-2")
        assert register_source_identity(s,aid,kind="person",key_scheme="provider-v1",source_key="user-1")==left
        add_alias(s,left,evidence_id=eid,value="Alex");add_alias(s,right,evidence_id=eid,value="Alex")
        assert set(find_alias_candidates(s," ALEX ",kind="person",allowed_account_ids=(aid,)))=={left,right}
        assert resolved_component(s,left,allowed_account_ids=(aid,))==(left,)
        assert s.scalar(select(func.count()).select_from(Entity).where(Entity.account_id==aid))==2
        assert left!=source_entity_id(aid,"organization","provider-v1","user-1")


def test_review_is_reversible_keeps_source_bindings_and_invalidates_epoch(engine):
    with Session(engine) as s,s.begin():
        aid,eid=seed(s)
        left=register_source_identity(s,aid,kind="person",key_scheme="provider",source_key="a")
        right=register_source_identity(s,aid,kind="person",key_scheme="provider",source_key="b")
        match=propose_match(s,left,right,allowed_account_ids=(aid,),evidence_ids=(eid,))
        initial_epoch=s.get(SourceAccount,aid).corpus_epoch
        assert resolved_component(s,left,allowed_account_ids=(aid,))==(left,)
        assert review_match(s,match,expected_revision=1,state="accepted",allowed_account_ids=(aid,))==2
        assert set(resolved_component(s,left,allowed_account_ids=(aid,)))=={left,right}
        assert s.get(SourceAccount,aid).corpus_epoch==initial_epoch+1
        assert review_match(s,match,expected_revision=2,state="retracted",allowed_account_ids=(aid,))==3
        assert resolved_component(s,left,allowed_account_ids=(aid,))==(left,)
        assert s.get(SourceIdentity,left).entity_id==left
        assert s.get(SourceIdentity,right).entity_id==right
        assert s.scalar(select(func.count()).select_from(ResolutionRevision).where(ResolutionRevision.resolution_id==match))==3


def test_rejected_match_not_reopened_by_repeated_matching(engine):
    with Session(engine) as s,s.begin():
        aid,eid=seed(s)
        left=register_source_identity(s,aid,kind="topic",key_scheme="id",source_key="a")
        right=register_source_identity(s,aid,kind="topic",key_scheme="id",source_key="b")
        match=propose_match(s,left,right,allowed_account_ids=(aid,))
        review_match(s,match,expected_revision=1,state="rejected",allowed_account_ids=(aid,))
        assert propose_match(s,right,left,allowed_account_ids=(aid,))==match
        assert s.get(IdentityResolution,match).state=="rejected"
        with pytest.raises(VaultConflict,match="identity_review_changed"):
            review_match(s,match,expected_revision=1,state="accepted",allowed_account_ids=(aid,))


def test_cross_source_link_requires_both_accounts_and_obeys_exclusion(engine):
    with Session(engine) as s,s.begin():
        first,e1=seed(s,"first");second,e2=seed(s,"second")
        left=register_source_identity(s,first,kind="project",key_scheme="id",source_key="a")
        right=register_source_identity(s,second,kind="project",key_scheme="id",source_key="a")
        assert left!=right
        with pytest.raises(VaultConflict,match="identity_entity_not_eligible"):
            propose_match(s,left,right,allowed_account_ids=(first,))
        match=propose_match(s,left,right,allowed_account_ids=(first,second),evidence_ids=(e1,e2))
        review_match(s,match,expected_revision=1,state="accepted",allowed_account_ids=(first,second))
        assert set(resolved_component(s,left,allowed_account_ids=(first,second)))=={left,right}
        assert resolved_component(s,left,allowed_account_ids=(first,))==(left,)
        rid=s.scalar(select(SourceRecord.id).where(SourceRecord.source_account_id==second))
        exclude_record(s,rid)
        assert resolved_component(s,left,allowed_account_ids=(first,second))==(left,)
        with pytest.raises(VaultConflict,match="identity_evidence_not_eligible"):
            review_match(s,match,expected_revision=2,state="retracted",allowed_account_ids=(first,second))
            review_match(s,match,expected_revision=3,state="accepted",allowed_account_ids=(first,second))


def test_alias_requires_current_own_evidence_and_kinds_cannot_merge(engine):
    with Session(engine) as s,s.begin():
        aid,eid=seed(s);other,other_eid=seed(s,"other")
        person=register_source_identity(s,aid,kind="person",key_scheme="id",source_key="p")
        project=register_source_identity(s,aid,kind="project",key_scheme="id",source_key="p")
        with pytest.raises(VaultConflict,match="identity_evidence_not_eligible"):
            add_alias(s,person,evidence_id=other_eid,value="Alex")
        with pytest.raises(VaultConflict,match="identity_alias_not_in_evidence"):
            add_alias(s,person,evidence_id=eid,value="Unmentioned Name")
        with pytest.raises(VaultConflict,match="identity_kind_conflict"):
            propose_match(s,person,project,allowed_account_ids=(aid,))
        assert find_alias_candidates(s,"Alex",kind="person",allowed_account_ids=(other,))==()


def test_source_key_validation_and_component_bound(engine):
    with pytest.raises(ValueError,match="identity_invalid_source_key"):
        source_entity_id("a","person","id","")
    with Session(engine) as s,s.begin():
        aid,eid=seed(s)
        ids=[register_source_identity(s,aid,kind="person",key_scheme="id",source_key=str(i)) for i in range(3)]
        for a,b in zip(ids,ids[1:]):
            match=propose_match(s,a,b,allowed_account_ids=(aid,))
            review_match(s,match,expected_revision=1,state="accepted",allowed_account_ids=(aid,))
        with pytest.raises(VaultConflict,match="identity_component_limit"):
            resolved_component(s,ids[0],allowed_account_ids=(aid,),limit=2)


def test_concurrent_source_registration_is_one_entity(engine):
    if engine.dialect.name!="postgresql":
        pytest.skip("requires PostgreSQL row locks")
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    with Session(engine) as s,s.begin():aid,_=seed(s,"concurrent")
    barrier=Barrier(2)
    def register():
        with Session(engine) as s,s.begin():
            barrier.wait(timeout=10)
            return register_source_identity(s,aid,kind="person",key_scheme="provider-v1",source_key="same-provider-user")
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(register);b=pool.submit(register)
        assert a.result(timeout=20)==b.result(timeout=20)
    with Session(engine) as s:
        assert s.scalar(select(func.count()).select_from(Entity).where(Entity.account_id==aid))==1

