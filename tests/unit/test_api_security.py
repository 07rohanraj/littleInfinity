from __future__ import annotations

import os

from fastapi.testclient import TestClient


def _client_with_hash(passphrase: str = "test-passphrase-1", auth_store=None) -> TestClient:
    from argon2 import PasswordHasher

    ph = PasswordHasher()
    os.environ["LI_OWNER_PASSPHRASE_HASH"] = ph.hash(passphrase)
    from littleinfinity.api.app import create_app

    app = create_app(auth_store=auth_store)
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


def test_login_rate_limit_returns_bounded_retry_after():
    from littleinfinity.api.security import AuthStore

    class Clock:
        epoch = 1000.0
        monotonic = 100.0

    clock = Clock()
    store = AuthStore(
        attempt_limit=2,
        attempt_window_seconds=60,
        epoch_clock=lambda: clock.epoch,
        monotonic_clock=lambda: clock.monotonic,
    )
    c = _client_with_hash("right", auth_store=store)
    for index in range(2):
        assert c.post(
            "/api/v1/session",
            json={"passphrase": "wrong"},
            headers={"X-Forwarded-For": f"10.0.0.{index}"},
        ).status_code == 401
    blocked = c.post(
        "/api/v1/session",
        json={"passphrase": "wrong"},
        headers={"X-Forwarded-For": "10.0.0.99"},
    )
    assert blocked.status_code == 429
    assert blocked.headers.get("retry-after") == "60"
    assert blocked.headers.get("cache-control") == "no-store"
    assert "wrong" not in blocked.text and "right" not in blocked.text
    clock.monotonic += 60
    assert c.post("/api/v1/session", json={"passphrase": "right"}).status_code == 200


def test_defensive_headers_cover_success_auth_failure_and_boundary_rejection():
    c = _client_with_hash()
    responses = [c.get("/api/v1/health"), c.get("/api/v1/session")]
    for response in responses:
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["referrer-policy"] == "no-referrer"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["cross-origin-resource-policy"] == "same-origin"

    from littleinfinity.api.app import create_app

    rejected = TestClient(create_app(), base_url="http://evil.example").get("/api/v1/health")
    assert rejected.status_code == 400
    assert rejected.headers["x-content-type-options"] == "nosniff"
    assert rejected.headers["x-frame-options"] == "DENY"


def test_request_body_limit_rejects_declared_and_streamed_oversize():
    c = _client_with_hash("right")
    oversized = b"x" * (1_048_576 + 1)
    response = c.post("/api/v1/session", content=oversized, headers={"content-type": "application/json"})
    assert response.status_code == 413
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.json() == {"detail": "request_too_large"}

    import asyncio

    from littleinfinity.api.request_limits import RequestSizeLimit

    async def exercise_stream() -> list[dict]:
        chunks = [
            {"type": "http.request", "body": b"x" * 600_000, "more_body": True},
            {"type": "http.request", "body": b"x" * 600_000, "more_body": False},
        ]
        messages: list[dict] = []

        async def receive() -> dict:
            return chunks.pop(0)

        async def send(message: dict) -> None:
            messages.append(message)

        async def app(scope, receive, send) -> None:
            while (await receive()).get("more_body"):
                pass
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        await RequestSizeLimit(app)(
            {"type": "http", "method": "POST", "path": "/api/v1/session", "headers": []},
            receive,
            send,
        )
        return messages

    messages = asyncio.run(exercise_stream())
    assert messages[0]["type"] == "http.response.start"
    assert messages[0]["status"] == 413


def test_session_cookie_flags_and_secure_configuration(monkeypatch):
    monkeypatch.delenv("LI_SESSION_COOKIE_SECURE", raising=False)
    c = _client_with_hash("right")
    login = c.post("/api/v1/session", json={"passphrase": "right"})
    assert login.status_code == 200
    cookie = login.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    assert "secure" not in cookie

    monkeypatch.setenv("LI_SESSION_COOKIE_SECURE", "1")
    c = _client_with_hash("right")
    login = c.post("/api/v1/session", json={"passphrase": "right"})
    assert login.status_code == 200
    assert "secure" in login.headers["set-cookie"].lower()


def test_coop_and_conditional_hsts_headers(monkeypatch):
    monkeypatch.delenv("LI_SESSION_COOKIE_SECURE", raising=False)
    c = _client_with_hash()
    response = c.get("/api/v1/health")
    assert response.headers["cross-origin-opener-policy"] == "same-origin"
    assert "strict-transport-security" not in response.headers

    monkeypatch.setenv("LI_SESSION_COOKIE_SECURE", "1")
    c = _client_with_hash()
    response = c.get("/api/v1/health")
    assert response.headers["strict-transport-security"] == "max-age=31536000"


def test_request_body_limit_can_be_configured_and_validated(monkeypatch):
    monkeypatch.setenv("LI_MAX_REQUEST_BYTES", "1024")
    c = _client_with_hash("right")
    response = c.post("/api/v1/session", content=b"x" * 2000, headers={"content-type": "application/json"})
    assert response.status_code == 413

    monkeypatch.setenv("LI_MAX_REQUEST_BYTES", "0")
    from littleinfinity.api.app import create_app
    import pytest
    with pytest.raises(RuntimeError, match="invalid_request_body_limit"):
        create_app()
