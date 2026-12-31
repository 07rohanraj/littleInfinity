from __future__ import annotations

from fastapi.testclient import TestClient

from littleinfinity.api.app import create_app


def make_dist(tmp_path):
    root = tmp_path / "dist"
    (root / "assets").mkdir(parents=True)
    (root / "index.html").write_text("<html>synthetic app</html>", encoding="utf-8")
    (root / "assets" / "app.js").write_text("console.log('synthetic')", encoding="utf-8")
    return root


def test_static_web_is_served_without_capturing_api_routes(tmp_path, monkeypatch):
    root = make_dist(tmp_path)
    monkeypatch.setenv("LI_WEB_DIST", str(root))
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    index = client.get("/")
    assert index.status_code == 200 and "synthetic app" in index.text
    assert index.headers["x-frame-options"] == "DENY"
    deep_link = client.get("/knowledge")
    assert deep_link.status_code == 200 and "synthetic app" in deep_link.text
    asset = client.get("/assets/app.js")
    assert asset.status_code == 200 and "synthetic" in asset.text
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    assert client.get("/api/v1/missing").status_code == 404


def test_invalid_web_dist_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setenv("LI_WEB_DIST", str(tmp_path / "missing"))
    import pytest
    with pytest.raises(RuntimeError, match="invalid_web_dist"):
        create_app()
