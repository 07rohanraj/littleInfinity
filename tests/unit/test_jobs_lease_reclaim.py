from __future__ import annotations

import os
import unittest
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, get_job
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class LeaseReclaimTests(unittest.TestCase):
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

    def test_expired_running_lease_reclaimed(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-reclaim")
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            assert claimed is not None
            claimed.lease_expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
            claimed.status = "running"
            session.add(claimed)
            session.commit()
            job_id = job.id
        with db_session() as session:
            reclaimed = claim_next_job(session, worker_id="w2", lease_seconds=30)
            self.assertIsNotNone(reclaimed)
            assert reclaimed is not None
            self.assertEqual(reclaimed.id, job_id)
            self.assertEqual(reclaimed.claimed_by, "w2")
            self.assertEqual(reclaimed.attempts, 2)
        with db_session() as session:
            job2 = get_job(session, job_id)
            assert job2 is not None
            self.assertEqual(job2.status, "running")


if __name__ == "__main__":
    unittest.main()
