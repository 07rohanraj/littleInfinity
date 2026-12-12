from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, get_job, renew_job_lease
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class LeaseRenewalTests(unittest.TestCase):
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

    def test_renew_lease_only_for_owner(self) -> None:
        with db_session() as session:
            create_job(session, job_type="t", idempotency_key="k-lease")
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            job_id = claimed.id
        with db_session() as session:
            out = renew_job_lease(session, job_id, worker_id="other", lease_seconds=60, claim_token=session.get(Job, job_id).claim_token)
            self.assertIsNone(out)
        now = datetime.now(timezone.utc) + timedelta(seconds=5)
        with db_session() as session:
            out = renew_job_lease(session, job_id, worker_id="w1", lease_seconds=60, now=now, claim_token=session.get(Job, job_id).claim_token)
            self.assertIsNotNone(out)
        with db_session() as session:
            job = get_job(session, job_id)
            assert job is not None and job.lease_expires_at is not None
            exp = job.lease_expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            self.assertGreater(exp, now)


if __name__ == "__main__":
    unittest.main()
