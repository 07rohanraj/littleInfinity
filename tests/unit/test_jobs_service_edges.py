from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, get_job, mark_job_done, renew_job_lease
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobServiceEdgeTests(unittest.TestCase):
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

    def test_mark_done_missing_returns_none(self) -> None:
        with db_session() as session:
            self.assertIsNone(mark_job_done(session, "missing", claim_token="synthetic-missing-token"))

    def test_renew_missing_returns_none(self) -> None:
        with db_session() as session:
            self.assertIsNone(renew_job_lease(session, "missing", worker_id="w", lease_seconds=30, claim_token="synthetic-missing-token"))

    def test_mark_done_happy_path_clears_claim(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-done")
            from littleinfinity.jobs.service import claim_next_job
            claim_next_job(session, worker_id="w1", lease_seconds=60)
            job_id = job.id
        with db_session() as session:
            out = mark_job_done(session, job_id, claim_token=session.get(Job, job_id).claim_token)
            self.assertIsNotNone(out)
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "done")
            self.assertIsNone(job2.claimed_by)
