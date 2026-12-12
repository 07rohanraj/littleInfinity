from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import claim_next_job, create_job, get_job, mark_cancel_requested
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class CancelClaimTests(unittest.TestCase):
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

    def test_cancel_requested_pending_is_claimable_for_terminalization(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-cancel-pending")
            mark_cancel_requested(session, job)
            job_id = job.id
        with db_session() as session:
            claimed = claim_next_job(session, worker_id="w1", lease_seconds=30)
            self.assertIsNotNone(claimed)
            assert claimed is not None
            self.assertEqual(claimed.id, job_id)
            self.assertIsNotNone(claimed.cancel_requested_at)


if __name__ == "__main__":
    unittest.main()
