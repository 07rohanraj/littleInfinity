from __future__ import annotations

import hmac
import math
import secrets
import threading
import time
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Callable, Iterator, Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_ph = PasswordHasher()

SESSION_COOKIE_NAME = "li_session"
CSRF_HEADER_NAME = "X-LI-CSRF"
SESSION_TTL_SECONDS = 60 * 60 * 8
CSRF_TOKEN_BYTES = 32

# Process-local single-owner defaults. A restart resets these limits.
MAX_LIVE_SESSIONS = 64
LOGIN_ATTEMPT_LIMIT = 5
LOGIN_ATTEMPT_WINDOW_SECONDS = 60.0
BUSY_RETRY_AFTER_SECONDS = 1


@dataclass(frozen=True)
class SessionIssue:
    session_id: str
    csrf_token: str


class AuthThrottled(Exception):
    """Static authentication throttling result; never includes credentials."""

    def __init__(self, retry_after: int):
        self.retry_after = max(1, int(retry_after))
        super().__init__("auth_throttled")


def _now_epoch() -> float:
    return time.time()


def _now_monotonic() -> float:
    return time.monotonic()


def hash_passphrase(passphrase: str) -> str:
    return _ph.hash(passphrase)


def verify_passphrase(passphrase: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, passphrase)
    except (VerificationError, InvalidHashError):
        return False


class AuthStore:
    """Application-scoped sessions and login limits for one API process.

    The session lock is short-held and never wraps Argon2 or I/O. Only one
    passphrase verification runs at a time; excess work is rejected rather than
    queued. Limits reset on process restart and are not distributed.
    """

    def __init__(
        self,
        *,
        max_sessions: int = MAX_LIVE_SESSIONS,
        attempt_limit: int = LOGIN_ATTEMPT_LIMIT,
        attempt_window_seconds: float = LOGIN_ATTEMPT_WINDOW_SECONDS,
        epoch_clock: Callable[[], float] = _now_epoch,
        monotonic_clock: Callable[[], float] = _now_monotonic,
    ) -> None:
        if not 1 <= max_sessions <= 4096:
            raise ValueError("invalid_session_bound")
        if not 1 <= attempt_limit <= 100:
            raise ValueError("invalid_attempt_bound")
        if not 1 <= attempt_window_seconds <= 3600:
            raise ValueError("invalid_attempt_window")
        self._max_sessions = max_sessions
        self._attempt_limit = attempt_limit
        self._attempt_window_seconds = attempt_window_seconds
        self._epoch_clock = epoch_clock
        self._monotonic_clock = monotonic_clock
        self._lock = threading.Lock()
        self._verify_slot = threading.Lock()
        self._sessions: dict[str, tuple[float, str]] = {}
        self._attempts: deque[float] = deque()

    @contextmanager
    def login_gate(self) -> Iterator[None]:
        """Count an attempt and reserve the single Argon2 verification slot."""
        now = self._monotonic_clock()
        with self._lock:
            cutoff = now - self._attempt_window_seconds
            while self._attempts and self._attempts[0] <= cutoff:
                self._attempts.popleft()
            if len(self._attempts) >= self._attempt_limit:
                raise AuthThrottled(
                    math.ceil(
                        self._attempts[0]
                        + self._attempt_window_seconds
                        - now
                    )
                )
            self._attempts.append(now)
        if not self._verify_slot.acquire(blocking=False):
            raise AuthThrottled(BUSY_RETRY_AFTER_SECONDS)
        try:
            yield
        finally:
            self._verify_slot.release()

    def login_attempt_count(self) -> int:
        with self._lock:
            self._prune_attempts_locked(self._monotonic_clock())
            return len(self._attempts)

    def issue_session(self) -> SessionIssue:
        session_id = secrets.token_urlsafe(32)
        csrf_token = secrets.token_urlsafe(CSRF_TOKEN_BYTES)
        expires = self._epoch_clock() + SESSION_TTL_SECONDS
        with self._lock:
            self._prune_sessions_locked(self._epoch_clock())
            while len(self._sessions) >= self._max_sessions:
                self._sessions.pop(next(iter(self._sessions)))
            self._sessions[session_id] = (expires, csrf_token)
        return SessionIssue(session_id=session_id, csrf_token=csrf_token)

    def session_count(self) -> int:
        with self._lock:
            self._prune_sessions_locked(self._epoch_clock())
            return len(self._sessions)

    def validate_session(self, session_id: Optional[str]) -> Optional[str]:
        if not session_id:
            return None
        now = self._epoch_clock()
        with self._lock:
            entry = self._sessions.get(session_id)
            if not entry:
                return None
            expires, csrf_token = entry
            if expires <= now:
                self._sessions.pop(session_id, None)
                return None
            return csrf_token

    def validate_csrf(self, session_id: Optional[str], csrf_header: Optional[str]) -> bool:
        csrf_token = self.validate_session(session_id)
        if not csrf_token or not csrf_header:
            return False
        return hmac.compare_digest(csrf_token, csrf_header)

    def destroy_session(self, session_id: Optional[str]) -> None:
        if not session_id:
            return
        with self._lock:
            self._sessions.pop(session_id, None)

    def _prune_attempts_locked(self, now: float) -> None:
        cutoff = now - self._attempt_window_seconds
        while self._attempts and self._attempts[0] <= cutoff:
            self._attempts.popleft()

    def _prune_sessions_locked(self, now: float) -> None:
        expired = [
            session_id
            for session_id, (expires, _) in self._sessions.items()
            if expires <= now
        ]
        for session_id in expired:
            self._sessions.pop(session_id, None)
