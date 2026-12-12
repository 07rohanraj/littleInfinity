from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, get_job, mark_cancel_requested, mark_job_done
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelDoneGuardTests(unittest.TestCase):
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

    def test_mark_done_does_not_override_cancel_requested(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-cancel-done")
            job_id = job.id
        with db_session() as session:
            job = get_job(session, job_id)
            assert job is not None
            mark_cancel_requested(session, job)
        with db_session() as session:
            out = mark_job_done(session, job_id, claim_token=session.get(Job, job_id).claim_token)
            self.assertIsNone(out)
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertNotEqual(job2.status, "done")
            self.assertIsNotNone(job2.cancel_requested_at)
