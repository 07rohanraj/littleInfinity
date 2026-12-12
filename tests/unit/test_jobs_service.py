"""Unit tests for JOBS-001 minimal job helpers (SQLite)."""
from __future__ import annotations

from littleinfinity.storage.models import Job

import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from littleinfinity.jobs.service import (
    claim_next_job,
    create_job,
    get_job,
    mark_cancel_requested,
    mark_job_done,
    mark_job_failed,
    mark_job_retryable,
)
from littleinfinity.storage.models import Base


class JobsServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:", future=True)
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False, future=True)

    def tearDown(self) -> None:
        self.engine.dispose()

    def test_create_and_get_job(self) -> None:
        with self.SessionLocal() as session:
            job = create_job(session, job_type="ig.import", idempotency_key="k1", scope_type="batch", scope_id="b1")
            self.assertEqual(job.status, "pending")
            self.assertEqual(job.job_type, "ig.import")
            fetched = get_job(session, job.id)
            self.assertIsNotNone(fetched)
            assert fetched is not None
            self.assertEqual(fetched.idempotency_key, "k1")

    def test_idempotent_create_returns_existing(self) -> None:
        with self.SessionLocal() as session:
            j1 = create_job(session, job_type="ig.import", idempotency_key="same-key")
            j2 = create_job(session, job_type="ig.import", idempotency_key="same-key")
            self.assertEqual(j1.id, j2.id)

    def test_cancel_requested_sets_timestamp(self) -> None:
        with self.SessionLocal() as session:
            job = create_job(session, job_type="ig.import", idempotency_key="k2")
            self.assertIsNone(job.cancel_requested_at)
            job2 = mark_cancel_requested(session, job)
            self.assertIsNotNone(job2.cancel_requested_at)

    def test_claim_returns_none_when_empty(self) -> None:
        with self.SessionLocal() as session:
            self.assertIsNone(claim_next_job(session, worker_id="w1", lease_seconds=60))

    def test_claim_and_mark_done(self) -> None:
        with self.SessionLocal() as session:
            job = create_job(session, job_type="t", idempotency_key="c1")
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=60)
            self.assertIsNotNone(claimed)
            assert claimed is not None
            self.assertEqual(claimed.id, job.id)
            self.assertEqual(claimed.status, "running")
            self.assertEqual(claimed.attempts, 1)
            marked = mark_job_done(session, claimed.id, claim_token=session.get(Job, claimed.id).claim_token)
            self.assertIsNotNone(marked)
            assert marked is not None
            self.assertEqual(marked.status, "done")

    def test_mark_job_failed_sets_fields(self) -> None:
        with self.SessionLocal() as session:
            job = create_job(session, job_type="t", idempotency_key="f1")
            out = mark_job_failed(session, job.id, error_code="boom", error_detail="d", claim_token=session.get(Job, job.id).claim_token)
            self.assertIsNotNone(out)
            assert out is not None
            self.assertEqual(out.status, "failed")
            self.assertEqual(out.last_error_code, "unknown_error")
            self.assertEqual(out.claimed_by, None)

    def test_mark_job_retryable_sets_pending(self) -> None:
        with self.SessionLocal() as session:
            job = create_job(session, job_type="t", idempotency_key="r1")
            out = mark_job_retryable(session, job.id, error_code="later", claim_token=session.get(Job, job.id).claim_token)
            self.assertIsNotNone(out)
            assert out is not None
            self.assertEqual(out.status, "pending")
            self.assertEqual(out.last_error_code, "retry")


if __name__ == "__main__":
    unittest.main()


