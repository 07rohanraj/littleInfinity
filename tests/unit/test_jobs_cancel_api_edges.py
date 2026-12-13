from __future__ import annotations

from littleinfinity.storage.models import Job

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.jobs.service import create_job, mark_job_done
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobCancelApiEdgeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_OWNER_PASSPHRASE_HASH"] = hash_passphrase("testpassphrase")
        reset_engine_for_tests()
        Base.metadata.create_all(get_engine())

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_OWNER_PASSPHRASE_HASH"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def _client(self):
        return TestClient(create_app(), base_url="http://127.0.0.1")

    def test_cancel_missing_job_returns_404(self) -> None:
        with self._client() as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            resp = client.post(
                "/api/v1/jobs/missing/cancel",
                headers={"X-LI-CSRF": login.json()["csrf_token"]},
            )
            self.assertEqual(resp.status_code, 404)

    def test_cancel_done_job_is_noop(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-done-api")
            job_id = job.id
            from littleinfinity.jobs.service import claim_next_job
            claim_next_job(session, worker_id="fixture-worker", lease_seconds=60)
            mark_job_done(session, job_id, claim_token=session.get(Job, job_id).claim_token)
        with self._client() as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            resp = client.post(
                f"/api/v1/jobs/{job_id}/cancel",
                headers={"X-LI-CSRF": login.json()["csrf_token"]},
            )
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertEqual(body["status"], "done")
            self.assertIsNone(body["cancel_requested_at"])
