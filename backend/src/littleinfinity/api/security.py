from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from dataclasses import dataclass
from typing import Optional

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

_ph = PasswordHasher()

SESSION_COOKIE_NAME = "li_session"
CSRF_HEADER_NAME = "X-LI-CSRF"
SESSION_TTL_SECONDS = 60 * 60 * 8
CSRF_TOKEN_BYTES = 32

# Dev-only in-memory session store (process-local). Not for multi-worker/prod.
_sessions: dict[str, tuple[float, str]] = {}


@dataclass(frozen=True)
class SessionIssue:
    session_id: str
    csrf_token: str


def _now_epoch() -> float:
    return __import__("time").time()


def hash_passphrase(passphrase: str) -> str:
    return _ph.hash(passphrase)


def verify_passphrase(passphrase: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, passphrase)
    except (VerificationError, InvalidHashError):
        return False


def issue_session() -> SessionIssue:
    session_id = secrets.token_urlsafe(32)
    csrf_token = secrets.token_urlsafe(CSRF_TOKEN_BYTES)
    expires = _now_epoch() + SESSION_TTL_SECONDS
    _sessions[session_id] = (expires, csrf_token)
    _prune_expired_sessions()
    return SessionIssue(session_id=session_id, csrf_token=csrf_token)


def _prune_expired_sessions() -> None:
    now = _now_epoch()
    expired = [sid for sid, (exp, _) in _sessions.items() if exp <= now]
    for sid in expired:
        _sessions.pop(sid, None)


def validate_session(session_id: Optional[str]) -> Optional[str]:
    if not session_id:
        return None
    entry = _sessions.get(session_id)
    if not entry:
        return None
    exp, csrf_token = entry
    if exp <= _now_epoch():
        _sessions.pop(session_id, None)
        return None
    return csrf_token


def validate_csrf(session_id: Optional[str], csrf_header: Optional[str]) -> bool:
    csrf_token = validate_session(session_id)
    if not csrf_token or not csrf_header:
        return False
    return hmac.compare_digest(csrf_token, csrf_header)


def destroy_session(session_id: Optional[str]) -> None:
    if session_id:
        _sessions.pop(session_id, None)
