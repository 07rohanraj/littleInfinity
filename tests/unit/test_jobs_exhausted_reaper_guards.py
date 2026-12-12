from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import (
    claim_next_job,
    create_job,
    get_job,
    mark_cancel_requested,
    mark_exhausted_jobs_failed,
    mark_job_done,
    mark_job_failed,
)
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ExhaustedReaperGuardTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def test_reaper_does_not_touch_terminal_or_running_or_cancel_requested(self) -> None:
        with db_session() as session:
            done = create_job(session, job_type="t", idempotency_key="k-done", max_attempts=1)
            done_id = done.id
            from littleinfinity.jobs.service import claim_next_job
            claim_next_job(session, worker_id="fixture-worker", lease_seconds=60)
            mark_job_done(session, done_id, claim_token=session.get(Job, done_id).claim_token)
            failed = create_job(session, job_type="t", idempotency_key="k-failed", max_attempts=1)
            failed_id = failed.id
            mark_job_failed(session, failed_id, error_code="x", claim_token=session.get(Job, failed_id).claim_token)
            running = create_job(session, job_type="t", idempotency_key="k-running", max_attempts=1)
            running_id = running.id
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None and claimed.id == running_id
            # make it look exhausted-but-running; reaper must not touch running rows
            claimed.attempts = 99
            session.add(claimed)
            session.commit()
            cancel_pending = create_job(session, job_type="t", idempotency_key="k-cancel", max_attempts=1)
            cancel_pending.attempts = 99
            session.add(cancel_pending)
            session.commit()
            cancel_id = cancel_pending.id
            mark_cancel_requested(session, cancel_pending)
        with db_session() as session:
            n = mark_exhausted_jobs_failed(session)
            self.assertEqual(n, 0)
        with db_session() as session:
            done_row = get_job(session, done_id)
            failed_row = get_job(session, failed_id)
            run = get_job(session, running_id)
            c = get_job(session, cancel_id)
            assert done_row is not None and failed_row is not None and run is not None and c is not None
            self.assertEqual(done_row.status, "done")
            self.assertEqual(failed_row.status, "failed")
            self.assertEqual(run.status, "running")
            self.assertEqual(run.attempts, 99)
            self.assertEqual(c.status, "pending")
            self.assertIsNotNone(c.cancel_requested_at)
