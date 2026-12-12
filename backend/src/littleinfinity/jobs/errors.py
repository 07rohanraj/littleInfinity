"""Job worker errors (small, redaction-friendly codes)."""
from __future__ import annotations


class RetryableJobError(Exception):
    """Signal that the job may be retried later (policy decides terminal vs retry)."""

    def __init__(self, code: str, detail: str | None = None):
        super().__init__(code)
        self.code = (code or "retryable")[:128]
        self.detail = (detail[:2000] if detail else None)
