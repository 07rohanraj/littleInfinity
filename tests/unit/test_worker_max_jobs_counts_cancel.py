from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from littleinfinity.jobs.service import create_job, mark_cancel_requested
from littleinfinity.jobs.worker import run_worker_forever
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class WorkerMaxJobsCountsCancelTests(unittest.TestCase):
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

    def test_cancel_reap_and_next_job_processed_in_one_iteration_counts_once(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-cancel-max")
            mark_cancel_requested(session, job)
            # second job would be claimed only on next iteration
            create_job(session, job_type="t", idempotency_key="k-next")
            create_job(session, job_type="t", idempotency_key="k-next2")
        # max_jobs=1 allows one run_once iteration: it reaps cancel-pending and processes one claimed job.
        run_worker_forever(poll_interval_seconds=0.01, max_jobs=1)
        with db_session() as session:
            from sqlalchemy import select
            from littleinfinity.storage.models import Job

            rows = session.execute(select(Job).order_by(Job.idempotency_key)).scalars().all()
            by_key = {r.idempotency_key: r for r in rows}
            self.assertEqual(by_key["k-cancel-max"].status, "failed")
            self.assertEqual(by_key["k-cancel-max"].last_error_code, "cancel_requested")
            self.assertEqual(by_key["k-next"].status, "failed")
            self.assertEqual(by_key["k-next"].last_error_code, "no_handler")
            self.assertEqual(by_key["k-next2"].status, "pending")
