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
    mark_job_retryable,
)
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ExhaustedReaperCancelTests(unittest.TestCase):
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

    def test_retryable_exhausted_becomes_failed_even_before_cancel_mark(self) -> None:
        # New guard: retryable on exhausted attempts fails immediately (no pending zombie).
        with db_session() as session:
            create_job(session, job_type="t", idempotency_key="k-exh-cancel", max_attempts=1)
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            job_id = claimed.id
            mark_job_retryable(session, job_id, error_code="temp", claim_token=session.get(Job, job_id).claim_token)
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "failed")
            self.assertEqual(job2.last_error_code, "max_attempts_exhausted")
