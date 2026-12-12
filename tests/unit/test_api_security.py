from __future__ import annotations

import os

from fastapi.testclient import TestClient


def _client_with_hash(passphrase: str = "test-passphrase-1") -> TestClient:
    from argon2 import PasswordHasher

    ph = PasswordHasher()
    os.environ["LI_OWNER_PASSPHRASE_HASH"] = ph.hash(passphrase)
    from littleinfinity.api.app import create_app

    app = create_app()
    return TestClient(app, base_url="http://127.0.0.1")


def test_health_no_store():
    c = _client_with_hash()
    r = c.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
    assert r.headers.get("cache-control") == "no-store"


def test_login_requires_configured_hash():
    os.environ.pop("LI_OWNER_PASSPHRASE_HASH", None)
    from littleinfinity.api.app import create_app

    app = create_app()
    c = TestClient(app, base_url="http://127.0.0.1")
    r = c.post("/api/v1/session", json={"passphrase": "x"})
    assert r.status_code == 503


def test_login_invalid_credentials():
    c = _client_with_hash("right")
    r = c.post("/api/v1/session", json={"passphrase": "wrong"})
    assert r.status_code == 401


def test_session_flow_csrf_and_logout():
    c = _client_with_hash("right")
    r = c.post("/api/v1/session", json={"passphrase": "right"})
    assert r.status_code == 200
    assert "csrf_token" in r.json()
    csrf = r.json()["csrf_token"]
    # Session cookie set by client
    me = c.get("/api/v1/session")
    assert me.status_code == 200
    assert me.json()["status"] == "authenticated"

    # Logout without CSRF fails
    bad = c.delete("/api/v1/session")
    assert bad.status_code == 403

    # Logout with CSRF succeeds
    ok = c.delete("/api/v1/session", headers={"X-LI-CSRF": csrf})
    assert ok.status_code == 200
    assert ok.json()["status"] == "logged_out"

    me2 = c.get("/api/v1/session")
    assert me2.status_code == 401
