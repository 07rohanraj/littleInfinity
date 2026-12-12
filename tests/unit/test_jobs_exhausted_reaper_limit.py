from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, mark_exhausted_jobs_failed, mark_job_retryable
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ExhaustedReaperLimitTests(unittest.TestCase):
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

    def test_retryable_exhausted_leaves_no_pending_for_reaper(self) -> None:
        # With retryable exhaustion guard, exhausted rows are failed immediately.
        ids = []
        with db_session() as session:
            for i in range(2):
                create_job(session, job_type="t", idempotency_key=f"k-exh-lim-{i}", max_attempts=1)
                claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
                assert claimed is not None
                mark_job_retryable(session, claimed.id, error_code="temp", claim_token=session.get(Job, claimed.id).claim_token)
                ids.append(claimed.id)
        with db_session() as session:
            n = mark_exhausted_jobs_failed(session, limit=1)
            self.assertEqual(n, 0)
        with db_session() as session:
            from littleinfinity.jobs.service import get_job

            statuses = [get_job(session, jid).status for jid in ids]  # type: ignore[union-attr]
            self.assertEqual(statuses, ["failed", "failed"])
