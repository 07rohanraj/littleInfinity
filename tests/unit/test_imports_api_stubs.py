"""Focused tests for imports API stubs (session + CSRF)."""
from __future__ import annotations

import os
import unittest
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app
from littleinfinity.api.security import hash_passphrase
from littleinfinity.storage.database import reset_engine_for_tests
from littleinfinity.storage.models import Base


class ImportsApiStubTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = TemporaryDirectory()
        os.environ["LI_DATABASE_URL"] = f"sqlite:///{self.temp_dir.name}/test.db"
        os.environ["LI_TEST_DATABASE"] = "1"
        os.environ["LI_OWNER_PASSPHRASE_HASH"] = hash_passphrase("testpassphrase")
        reset_engine_for_tests()

    def tearDown(self) -> None:
        reset_engine_for_tests()
        for name in ("LI_DATABASE_URL", "LI_TEST_DATABASE", "LI_OWNER_PASSPHRASE_HASH"):
            os.environ.pop(name, None)
        self.temp_dir.cleanup()

    def _login(self, client: TestClient) -> str:
        r = client.post("/api/v1/session", json={"passphrase": "testpassphrase"})
        self.assertEqual(r.status_code, 200)
        return r.json()["csrf_token"]

    def test_upload_requires_auth(self) -> None:
        from littleinfinity.storage.database import get_engine

        Base.metadata.create_all(get_engine())
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            r = client.post("/api/v1/imports/upload")
            self.assertEqual(r.status_code, 401)

    def test_status_requires_auth(self) -> None:
        from littleinfinity.storage.database import get_engine

        Base.metadata.create_all(get_engine())
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            r = client.get("/api/v1/imports/status")
            self.assertEqual(r.status_code, 401)

    def test_upload_requires_csrf_then_returns_501(self) -> None:
        from littleinfinity.storage.database import get_engine

        Base.metadata.create_all(get_engine())
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            csrf = self._login(client)
            r = client.post("/api/v1/imports/upload")
            self.assertEqual(r.status_code, 403)
            r2 = client.post("/api/v1/imports/upload", headers={"X-LI-CSRF": csrf})
            self.assertEqual(r2.status_code, 501)
            self.assertIn("not implemented", r2.json()["detail"].lower())

    def test_status_returns_501_when_authenticated(self) -> None:
        from littleinfinity.storage.database import get_engine

        Base.metadata.create_all(get_engine())
        with TestClient(create_app(), base_url="http://127.0.0.1") as client:
            self._login(client)
            r = client.get("/api/v1/imports/status")
            self.assertEqual(r.status_code, 501)
            self.assertIn("not implemented", r.json()["detail"].lower())


if __name__ == "__main__":
    unittest.main()
