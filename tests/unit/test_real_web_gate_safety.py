import pytest

from scripts import run_real_web_gate as gate


@pytest.mark.parametrize("url,opt_in", [
    ("postgresql+psycopg://synthetic@127.0.0.1/production", "1"),
    ("postgresql+psycopg://synthetic@127.0.0.1/li_web_test", "0"),
    ("postgresql+psycopg://synthetic@example.invalid/li_web_test", "1"),
    ("sqlite:///synthetic-test.db", "1"),
])
def test_unsafe_gate_target_is_rejected_before_any_connection_or_process(url, opt_in, monkeypatch):
    monkeypatch.setenv("LI_TEST_DATABASE_URL", url)
    monkeypatch.setenv("LI_ALLOW_DESTRUCTIVE_DB_TESTS", opt_in)
    monkeypatch.setattr("sys.argv", ["run_real_web_gate"])
    def forbidden(*args, **kwargs):
        raise AssertionError("unsafe target reached an effect")
    monkeypatch.setattr(gate, "create_engine", forbidden)
    monkeypatch.setattr(gate.subprocess, "Popen", forbidden)
    monkeypatch.setattr(gate.socket, "socket", forbidden)
    with pytest.raises(ValueError):
        gate.main()
