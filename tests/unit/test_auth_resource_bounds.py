from __future__ import annotations

import threading

import pytest

from littleinfinity.api.security import AuthStore, AuthThrottled, SESSION_TTL_SECONDS


class Clock:
    def __init__(self) -> None:
        self.epoch = 1000.0
        self.monotonic = 100.0


def store(clock: Clock, **kwargs) -> AuthStore:
    return AuthStore(
        epoch_clock=lambda: clock.epoch,
        monotonic_clock=lambda: clock.monotonic,
        **kwargs,
    )


def test_attempt_window_expiry_retry_timing_and_counting() -> None:
    clock = Clock()
    auth = store(clock, attempt_limit=3, attempt_window_seconds=60)
    for _ in range(3):
        with auth.login_gate():
            pass
    assert auth.login_attempt_count() == 3

    with pytest.raises(AuthThrottled) as blocked:
        with auth.login_gate():
            pass
    assert blocked.value.retry_after == 60

    clock.monotonic += 20
    with pytest.raises(AuthThrottled) as blocked:
        with auth.login_gate():
            pass
    assert blocked.value.retry_after == 40
    assert auth.login_attempt_count() == 3

    clock.monotonic += 40
    assert auth.login_attempt_count() == 0
    with auth.login_gate():
        pass


def test_verification_slot_is_exclusive_and_never_queues() -> None:
    clock = Clock()
    auth = store(clock, attempt_limit=10, attempt_window_seconds=60)
    started = threading.Event()
    release = threading.Event()
    outcomes: list[object] = []

    def holder() -> None:
        with auth.login_gate():
            started.set()
            release.wait(5)

    def contender() -> None:
        started.wait(5)
        try:
            with auth.login_gate():
                outcomes.append("acquired")
        except AuthThrottled as error:
            outcomes.append(error.retry_after)

    first = threading.Thread(target=holder)
    second = threading.Thread(target=contender)
    first.start()
    second.start()
    second.join(5)
    assert not second.is_alive()
    assert outcomes == [1]
    release.set()
    first.join(5)
    assert not first.is_alive()

    with auth.login_gate():
        pass


def test_verification_slot_releases_after_exception() -> None:
    auth = store(Clock(), attempt_limit=10)
    with pytest.raises(RuntimeError):
        with auth.login_gate():
            raise RuntimeError("synthetic")
    with auth.login_gate():
        pass


def test_session_bound_expiry_and_deterministic_oldest_eviction() -> None:
    clock = Clock()
    auth = store(clock, max_sessions=3)
    issued = [auth.issue_session() for _ in range(5)]
    assert auth.session_count() == 3
    assert auth.validate_session(issued[0].session_id) is None
    assert auth.validate_session(issued[1].session_id) is None
    for item in issued[2:]:
        assert auth.validate_session(item.session_id) == item.csrf_token

    clock.epoch += SESSION_TTL_SECONDS
    assert auth.session_count() == 0
    for item in issued[2:]:
        assert auth.validate_session(item.session_id) is None


def test_concurrent_session_mutation_stays_bounded_and_raises_nothing() -> None:
    clock = Clock()
    auth = store(clock, max_sessions=8)
    barrier = threading.Barrier(8)
    errors: list[BaseException] = []

    def worker(seed: int) -> None:
        try:
            barrier.wait(5)
            for index in range(150):
                item = auth.issue_session()
                token = auth.validate_session(item.session_id)
                if token is not None:
                    assert auth.validate_csrf(item.session_id, token)
                if (seed + index) % 3 == 0:
                    auth.destroy_session(item.session_id)
        except BaseException as error:  # pragma: no cover - failure capture
            errors.append(error)

    threads = [threading.Thread(target=worker, args=(index,)) for index in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(10)
        assert not thread.is_alive()
    assert errors == []
    assert auth.session_count() <= 8


def test_csrf_requires_the_exact_session_token() -> None:
    auth = store(Clock())
    item = auth.issue_session()
    assert auth.validate_csrf(item.session_id, item.csrf_token)
    assert not auth.validate_csrf(item.session_id, item.csrf_token + "x")
    assert not auth.validate_csrf(item.session_id, None)
    assert not auth.validate_csrf(None, item.csrf_token)


def test_application_auth_state_is_isolated() -> None:
    from littleinfinity.api.app import create_app

    first = create_app()
    second = create_app()
    assert first.state.auth is not second.state.auth
    issued = first.state.auth.issue_session()
    assert first.state.auth.validate_session(issued.session_id)
    assert second.state.auth.validate_session(issued.session_id) is None


def test_auth_store_rejects_out_of_range_configuration() -> None:
    for kwargs in (
        {"max_sessions": 0},
        {"max_sessions": 4097},
        {"attempt_limit": 0},
        {"attempt_limit": 101},
        {"attempt_window_seconds": 0},
        {"attempt_window_seconds": 3601},
    ):
        with pytest.raises(ValueError):
            store(Clock(), **kwargs)


def test_empty_and_unknown_session_operations_are_safe() -> None:
    auth = store(Clock())
    assert auth.validate_session(None) is None
    assert auth.validate_session("missing") is None
    assert auth.validate_csrf(None, None) is False
    auth.destroy_session(None)
    auth.destroy_session("missing")
    assert auth.session_count() == 0


def test_retry_after_counts_down_and_blocked_calls_do_not_grow_the_window() -> None:
    clock = Clock()
    auth = store(clock, attempt_limit=2, attempt_window_seconds=60)
    for _ in range(2):
        with auth.login_gate():
            pass
    clock.monotonic += 1
    with pytest.raises(AuthThrottled) as blocked:
        with auth.login_gate():
            pass
    assert blocked.value.retry_after == 59
    for _ in range(10):
        with pytest.raises(AuthThrottled):
            with auth.login_gate():
                pass
    assert auth.login_attempt_count() == 2
    assert AuthThrottled(0).retry_after == 1
