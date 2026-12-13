from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.storage.database import reset_engine_for_tests
from littleinfinity.storage.models import Base, Job
from littleinfinity.storage.database import db_session, get_engine
from littleinfinity.jobs.service import create_job


class JobCancelApiTests(unittest.TestCase):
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

    def test_cancel_endpoint_requires_auth_and_csrf(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-cancel-api")
            job_id = job.id
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            self.assertEqual(client.post(f"/api/v1/jobs/{job_id}/cancel").status_code, 401)
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            self.assertEqual(login.status_code, 200)
            self.assertEqual(client.post(f"/api/v1/jobs/{job_id}/cancel").status_code, 403)
            resp = client.post(
                f"/api/v1/jobs/{job_id}/cancel",
                headers={"X-LI-CSRF": login.json()["csrf_token"]},
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIsNotNone(resp.json()["cancel_requested_at"])


if __name__ == "__main__":
    unittest.main()
