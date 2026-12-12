"""Real PostgreSQL sessions for claim ownership and stale attempt rejection."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from threading import Barrier
from uuid import uuid4

import pytest
from sqlalchemy import create_engine, update
from sqlalchemy.orm import Session

from littleinfinity.jobs.service import claim_next_job, create_job, mark_job_done, renew_job_lease
from littleinfinity.storage.models import Job


@pytest.fixture
def engine():
    url=os.environ.get("LI_TEST_DATABASE_URL")
    if not url:pytest.skip("disposable PostgreSQL URL required")
    from tests.integration.pg_gate_guard import assert_disposable_postgres_test_target
    assert_disposable_postgres_test_target(url)
    e=create_engine(url)
    yield e
    e.dispose()


def test_concurrent_claim_and_expired_attempt_cannot_borrow_token(engine):
    with Session(engine) as s:
        job=create_job(s,job_type="synthetic.pg.race",idempotency_key="test-"+str(uuid4()))
        jid=job.id
    barrier=Barrier(2)
    def claim(worker):
        with Session(engine) as s:
            barrier.wait(timeout=10)
            j=claim_next_job(s,worker_id=worker,lease_seconds=60)
            return (j.id,j.claim_token) if j else None
    with ThreadPoolExecutor(max_workers=2) as pool:
        a=pool.submit(claim,"same-worker");b=pool.submit(claim,"same-worker")
        results=[a.result(timeout=20),b.result(timeout=20)]
    assert sum(r is not None for r in results)==1
    claimed=next(r for r in results if r)
    assert claimed[0]==jid
    old_token=claimed[1]
    with Session(engine) as s,s.begin():
        s.execute(update(Job).where(Job.id==jid).values(lease_expires_at=datetime.now(timezone.utc)-timedelta(seconds=10)))
    with Session(engine) as s:
        new=claim_next_job(s,worker_id="same-worker",lease_seconds=60)
        assert new.id==jid and new.claim_token!=old_token
        new_token=new.claim_token
    with Session(engine) as s:
        assert mark_job_done(s,jid,worker_id="same-worker",claim_token=old_token) is None
        s.rollback()
        assert renew_job_lease(s,jid,worker_id="same-worker",claim_token=old_token,lease_seconds=60) is None
        s.rollback()
        assert mark_job_done(s,jid,worker_id="same-worker") is None
        s.rollback()
        assert s.get(Job,jid).status=="running"
        assert mark_job_done(s,jid,worker_id="same-worker",claim_token=new_token).status=="done"
