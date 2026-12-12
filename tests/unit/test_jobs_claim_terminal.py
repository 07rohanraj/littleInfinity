from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, mark_job_done, mark_job_failed
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ClaimTerminalGuardTests(unittest.TestCase):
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

    def test_done_or_failed_not_claimed(self) -> None:
        with db_session() as session:
            done = create_job(session, job_type="t", idempotency_key="k-done-claim")
            failed = create_job(session, job_type="t", idempotency_key="k-failed-claim")
            mark_job_done(session, done.id)
            mark_job_failed(session, failed.id, error_code="x")
        with db_session() as session:
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            self.assertIsNone(claimed)
