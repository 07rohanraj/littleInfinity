from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from littleinfinity.api.app import create_app
from littleinfinity.storage import database
from littleinfinity.storage.models import Base


def test_validation_and_auth_failures_do_not_echo_secrets_or_cache(monkeypatch):
    from sqlalchemy.pool import StaticPool
    engine=create_engine("sqlite+pysqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
    Base.metadata.create_all(engine)
    monkeypatch.setattr(database,"_engine",engine)
    monkeypatch.setattr(database,"_session_factory",None)
    secret="SYNTHETIC_PRIVATE_PASSWORD"*30
    with TestClient(create_app(), base_url="http://127.0.0.1") as client:
        response=client.post('/api/v1/session',json={"passphrase":secret})
        assert response.status_code==422 and secret not in response.text
        assert response.headers['cache-control']=='no-store'
        response=client.get('/api/v1/accounts')
        assert response.status_code==401 and response.headers['cache-control']=='no-store'
        assert client.get('/api/v1/session').headers['cache-control']=='no-store'
    engine.dispose()


def test_access_logs_drop_query_values():
    import logging
    from littleinfinity.api.logging import PrivateAccessFilter
    secret="SYNTHETIC_PRIVATE_SEARCH"
    record=logging.LogRecord("uvicorn.access",20,"",0,'%s - "%s %s HTTP/%s" %d',
        ("127.0.0.1","GET","/api/v1/documents/search?q="+secret,"1.1",200),None)
    assert PrivateAccessFilter().filter(record)
    assert secret not in record.getMessage()
    assert "/api/v1/documents/search" in record.getMessage()
