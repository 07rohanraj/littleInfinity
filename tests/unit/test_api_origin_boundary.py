from fastapi.testclient import TestClient
import pytest

from littleinfinity.api.app import create_app


@pytest.mark.parametrize("host", ["attacker.invalid", "localhost.attacker.invalid", "127.1",
    "127.0.0.1@attacker.invalid", "127.0.0.1:bad", "127.0.0.1:0", "[::1]evil"])
def test_untrusted_or_malformed_host_is_rejected_before_route_execution(host):
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    response = client.get("/api/v1/health", headers={"Host": host})
    assert response.status_code == 400
    assert response.headers["cache-control"] == "no-store"
    assert host not in response.text


@pytest.mark.parametrize("origin", ["http://attacker.invalid", "null", "http://127.0.0.1:9999",
    "https://127.0.0.1", "http://127.0.0.1/path", "http://user@127.0.0.1",
    "http://127.0.0.1?", "http://127.0.0.1#", " http://127.0.0.1"])
def test_foreign_or_opaque_origin_cannot_access_api(origin):
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    response = client.get("/api/v1/health", headers={"Origin": origin})
    assert response.status_code == 403
    assert response.headers["cache-control"] == "no-store"
    assert origin not in response.text


@pytest.mark.parametrize("base", ["http://127.0.0.1", "http://127.0.0.1:5194", "http://localhost", "http://[::1]"])
def test_exact_loopback_origin_and_nonbrowser_requests_remain_available(base):
    client = TestClient(create_app(), base_url=base)
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/health", headers={"Origin": base}).status_code == 200


def test_duplicate_authorities_and_cross_site_browser_metadata_fail_closed():
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    assert client.get("/api/v1/health", headers=[("Host", "127.0.0.1"), ("Host", "localhost")]).status_code == 400
    assert client.get("/api/v1/health", headers=[("Origin", "http://127.0.0.1")] * 2).status_code == 403
    assert client.post("/api/v1/session", headers={"Sec-Fetch-Site": "cross-site"}, json={"passphrase": "synthetic"}).status_code == 403


def test_same_site_is_not_same_origin_and_forwarded_host_is_not_authority():
    client = TestClient(create_app(), base_url="http://127.0.0.1")
    assert client.get("/api/v1/health", headers={"Sec-Fetch-Site": "same-site"}).status_code == 403
    assert client.get("/api/v1/health", headers={"Origin": "http://127.0.0.1:80"}).status_code == 200
    assert client.get("/api/v1/health", headers={"X-Forwarded-Host": "attacker.invalid"}).status_code == 200
    assert client.get("/api/v1/health", headers={"Host": "attacker.invalid", "X-Forwarded-Host": "127.0.0.1"}).status_code == 400
