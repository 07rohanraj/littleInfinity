"""Job worker errors (small, redaction-friendly codes)."""
from __future__ import annotations


SAFE_JOB_ERROR_CODES = frozenset({
    "unknown_error", "retry", "retryable", "rate_limited", "temp",
    "provider_unavailable", "timeout", "handler_exception", "handler_failed",
    "no_handler", "cancel_requested", "max_attempts_exhausted",
})


def safe_job_error_code(code: str | None, *, fallback: str = "unknown_error") -> str:
    return code if code in SAFE_JOB_ERROR_CODES else fallback


class RetryableJobError(Exception):
    """Signal that the job may be retried later (policy decides terminal vs retry)."""

    def __init__(self, code: str, detail: str | None = None):
        self.code = safe_job_error_code(code, fallback="retryable")
        super().__init__(self.code)
        self.detail = None


class LostJobClaim(RuntimeError):
    """The attempt lost ownership; no effects or terminal writes are allowed."""
