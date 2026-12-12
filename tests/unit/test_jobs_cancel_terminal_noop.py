from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested, mark_job_done
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelTerminalNoopTests(unittest.TestCase):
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

    def test_cancel_requested_does_not_resurrect_done_job(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-done-cancel")
            job_id = job.id
        with db_session() as session:
            from littleinfinity.jobs.service import claim_next_job
            claim_next_job(session, worker_id="fixture-worker", lease_seconds=60)
            marked = mark_job_done(session, job_id, claim_token=session.get(Job, job_id).claim_token)
            assert marked is not None
            out = mark_cancel_requested(session, marked)
            self.assertEqual(out.status, "done")
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "done")
            self.assertIsNone(job2.cancel_requested_at)

    def test_cancel_requested_does_not_change_failed_job(self) -> None:
        from littleinfinity.jobs.service import mark_job_failed

        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-failed-cancel")
            job_id = job.id
        with db_session() as session:
            failed = mark_job_failed(session, job_id, error_code="boom", claim_token=session.get(Job, job_id).claim_token)
            assert failed is not None
            out = mark_cancel_requested(session, failed)
            self.assertEqual(out.status, "failed")
            self.assertIsNone(out.cancel_requested_at)
