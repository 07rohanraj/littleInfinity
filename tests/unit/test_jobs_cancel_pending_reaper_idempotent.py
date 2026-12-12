from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested, mark_cancel_requested_pending_failed
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelPendingReaperIdempotentTests(unittest.TestCase):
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

    def test_cancel_pending_reaper_is_idempotent(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-cancel-idem")
            mark_cancel_requested(session, job)
            job_id = job.id
        with db_session() as session:
            self.assertEqual(mark_cancel_requested_pending_failed(session), 1)
        with db_session() as session:
            self.assertEqual(mark_cancel_requested_pending_failed(session), 0)
            row = get_job(session, job_id)
            assert row is not None
            self.assertEqual(row.status, "failed")
            self.assertEqual(row.last_error_code, "cancel_requested")
