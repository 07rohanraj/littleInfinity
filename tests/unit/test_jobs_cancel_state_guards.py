from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested, mark_job_failed, mark_job_retryable
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelTerminalStateTests(unittest.TestCase):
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

    def test_retryable_cancel_requested_terminalizes_failed(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-crs")
            mark_cancel_requested(session, job)
            out = mark_job_retryable(session, job.id, error_code="temp", claim_token=session.get(Job, job.id).claim_token)
            assert out is not None
            self.assertIsNotNone(out.cancel_requested_at)
            self.assertEqual(out.status, "failed")
            self.assertEqual(out.last_error_code, "cancel_requested")

    def test_failed_does_not_clear_cancel_requested(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-cfs")
            mark_cancel_requested(session, job)
            out = mark_job_failed(session, job.id, error_code="boom", claim_token=session.get(Job, job.id).claim_token)
            assert out is not None
            self.assertIsNotNone(out.cancel_requested_at)
            self.assertEqual(out.status, "failed")
