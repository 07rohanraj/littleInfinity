from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.jobs.service import create_job, mark_cancel_requested
from littleinfinity.storage.database import db_session, get_engine, reset_engine_for_tests
from littleinfinity.storage.models import Base


class JobsListCancelFieldTests(unittest.TestCase):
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

    def test_list_includes_cancel_requested_at(self) -> None:
        with db_session() as session:
            job = create_job(session, job_type="t", idempotency_key="k-list-cancel")
            mark_cancel_requested(session, job)
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            login = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
            self.assertEqual(login.status_code, 200)
            resp = client.get("/api/v1/jobs")
            self.assertEqual(resp.status_code, 200)
            item = resp.json()["items"][0]
            self.assertIn("cancel_requested_at", item)
            self.assertIsNotNone(item["cancel_requested_at"])
