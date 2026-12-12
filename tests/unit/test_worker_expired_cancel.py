from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, mark_cancel_requested
from littleinfinity.jobs.worker import run_once
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class ExpiredCancelWorkerTests(unittest.TestCase):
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

    def test_worker_marks_expired_cancel_requested_as_cancelled_without_handler(self) -> None:
        # No handler registered for this type; worker must still honor cancel.
        with db_session() as session:
            job = create_job(session, job_type="never.run", idempotency_key="k-exp-cancel-worker")
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            claimed.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=10)
            session.add(claimed)
            session.commit()
            mark_cancel_requested(session, claimed)
            job_id = job.id
        result = run_once(worker_id="w2", lease_seconds=30)
        self.assertEqual(result, "cancelled")
        with db_session() as session:
            row = session.get(type(claimed), job_id)
            assert row is not None
            self.assertEqual(row.status, "failed")
            self.assertEqual(row.last_error_code, "cancel_requested")
