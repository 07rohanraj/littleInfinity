from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, mark_cancel_requested, mark_job_retryable
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ExhaustedCancelClaimTests(unittest.TestCase):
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

    def test_exhausted_retryable_is_failed_immediately(self) -> None:
        with db_session() as session:
            create_job(session, job_type="t", idempotency_key="k-exh-cancel", max_attempts=1)
        with db_session() as session:
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            mark_job_retryable(session, claimed.id, error_code="temp", claim_token=session.get(Job, claimed.id).claim_token)
            job_id = claimed.id
        with db_session() as session:
            from littleinfinity.jobs.service import get_job

            job = get_job(session, job_id)
            assert job is not None
            self.assertEqual(job.status, "failed")
            self.assertEqual(job.last_error_code, "max_attempts_exhausted")
            # no claimable pending zombie remains
            claimed2 = claim_next_job(session, worker_id="w2", lease_seconds=30)
            self.assertIsNone(claimed2)
