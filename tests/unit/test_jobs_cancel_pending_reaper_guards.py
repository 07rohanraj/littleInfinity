from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import (
    claim_next_job,
    create_job,
    get_job,
    mark_cancel_requested,
    mark_cancel_requested_pending_failed,
)
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelPendingReaperGuardTests(unittest.TestCase):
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

    def test_reaper_ignores_running_cancel_requested_and_plain_pending(self) -> None:
        with db_session() as session:
            running = create_job(session, job_type="t", idempotency_key="k-run-cancel")
            plain = create_job(session, job_type="t", idempotency_key="k-plain")
            run_id = running.id
            plain_id = plain.id
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None and claimed.id == run_id
            mark_cancel_requested(session, claimed)  # running+cancel_requested
        with db_session() as session:
            n = mark_cancel_requested_pending_failed(session)
            self.assertEqual(n, 0)
        with db_session() as session:
            run = get_job(session, run_id)
            p = get_job(session, plain_id)
            assert run is not None and p is not None
            self.assertEqual(run.status, "running")
            self.assertIsNotNone(run.cancel_requested_at)
            self.assertEqual(p.status, "pending")
            self.assertIsNone(p.cancel_requested_at)
