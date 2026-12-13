"""Minimal worker loop scaffolding.

Real implementation should:
- poll/claim runnable jobs with a DB lease/lock strategy (see opencode/CORE_DB_JOBS_C1_WORKER_LOOP_SKELETON.md),
- load registered handlers from jobs.registry (no implicit discovery),
- run handlers with timeouts and checkpointing rules,
- commit handler effects before marking a job done.

This module must not claim completion or mark jobs done without real handler results and committed effects.
"""
from __future__ import annotations

import logging
import os
import threading
from typing import Callable

from littleinfinity.jobs import registry
from littleinfinity.jobs.errors import LostJobClaim, RetryableJobError
from littleinfinity.jobs.service import (
    claim_next_job,
    mark_cancel_requested_pending_failed,
    mark_exhausted_jobs_failed,
    mark_job_done,
    mark_job_failed,
    mark_job_retryable,
    renew_job_lease,
)
from littleinfinity.storage.database import db_session

logger = logging.getLogger(__name__)

# Handler signature: fn(session, job) -> None (must commit its own effects before returning on success)
JobHandler = Callable[..., None]


_DEFAULT_WORKER_ID: str | None = None


def _worker_id() -> str:
    configured = os.environ.get("LI_WORKER_ID")
    if configured:
        return configured
    global _DEFAULT_WORKER_ID
    if _DEFAULT_WORKER_ID is None:
        import socket
        import uuid

        _DEFAULT_WORKER_ID = f"{socket.gethostname()}:{os.getpid()}:{uuid.uuid4().hex[:8]}"
    return _DEFAULT_WORKER_ID


def _lease_seconds() -> int:
    try:
        return int(os.environ.get("LI_JOB_LEASE_SECONDS", "300"))
    except ValueError:
        return 300


def _poll_seconds() -> float:
    raw = os.environ.get("LI_WORKER_POLL_SECONDS")
    if raw is None:
        return 2.0
    try:
        return max(0.1, float(raw))
    except ValueError:
        return 2.0


def _max_jobs() -> int:
    raw = os.environ.get("LI_WORKER_MAX_JOBS")
    if raw is None:
        return 0
    try:
        return max(0, int(raw))
    except ValueError:
        return 0


def _exit_when_idle() -> bool:
    return os.environ.get("LI_WORKER_EXIT_WHEN_IDLE") == "1"


def _start_lease_heartbeat(*, job_id: str, worker_id: str, claim_token: str | None, lease_seconds: int, stop: threading.Event) -> threading.Thread:
    interval = max(1.0, min(30.0, lease_seconds / 3))

    def _run() -> None:
        while not stop.wait(interval):
            try:
                with db_session() as session:
                    renew_job_lease(
                        session,
                        job_id,
                        worker_id=worker_id,
                        claim_token=claim_token,
                        lease_seconds=lease_seconds,
                    )
            except Exception as exc:  # noqa: BLE001
                logger.debug("lease_renew_failed job_id=%s error_type=%s", job_id, type(exc).__name__)

    thread = threading.Thread(target=_run, name=f"job-lease-{job_id}", daemon=True)
    thread.start()
    return thread


def run_once(*, worker_id: str | None = None, lease_seconds: int | None = None) -> str:
    """Claim and process at most one job. Returns a short status string (no sensitive data)."""
    wid = worker_id or _worker_id()
    lease = lease_seconds if lease_seconds is not None else _lease_seconds()
    with db_session() as session:
        cancelled_pending = mark_cancel_requested_pending_failed(session)
        mark_exhausted_jobs_failed(session)
        job = claim_next_job(session, worker_id=wid, lease_seconds=lease)
    if job is None:
        return "cancelled" if cancelled_pending else "no_job"
    if job.cancel_requested_at is not None:
        with db_session() as session:
            mark_job_failed(session, job.id, error_code="cancel_requested", worker_id=wid, claim_token=job.claim_token)
        logger.info("job_cancelled job_id=%s", job.id)
        return "cancelled"
    handler = registry.get_handler(job.job_type)
    if handler is None:
        with db_session() as session:
            mark_job_failed(session, job.id, error_code="no_handler", worker_id=wid, claim_token=job.claim_token)
        logger.warning("job_failed_no_handler job_id=%s job_type=%s", job.id, job.job_type)
        return "no_handler"
    attempt_token = job.claim_token
    stop = threading.Event()
    heartbeat = _start_lease_heartbeat(job_id=job.id, worker_id=wid, claim_token=job.claim_token, lease_seconds=lease, stop=stop)
    try:
        with db_session() as session:
            # Re-fetch inside transaction context for handler
            from littleinfinity.jobs.service import get_job

            job2 = get_job(session, job.id)
            if job2 is None:
                return "missing_job"
            if job2.claim_token != attempt_token or job2.claimed_by != wid or job2.status != "running":
                return "lost_claim"
            if job2.cancel_requested_at is not None:
                mark_job_failed(session, job2.id, error_code="cancel_requested", worker_id=wid, claim_token=attempt_token)
                return "cancelled"
            handler(session, job2)
            session.commit()  # ensure handler commits if it used session; best effort
    except LostJobClaim:
        return "lost_claim"
    except RetryableJobError as e:
        with db_session() as session:
            from littleinfinity.jobs.service import get_job as _get

            current = _get(session, job.id)
            if current is None:
                return "missing_job"
            if current.claim_token != attempt_token or current.claimed_by != wid:
                return "lost_claim"
            if current.cancel_requested_at is not None:
                mark_job_failed(session, job.id, error_code="cancel_requested", worker_id=wid, claim_token=attempt_token)
                return "cancelled"
            if current is not None and current.attempts >= current.max_attempts:
                mark_job_failed(session, job.id, error_code=e.code, worker_id=wid, claim_token=attempt_token)
                return "failed"
            mark_job_retryable(session, job.id, error_code=e.code, worker_id=wid, claim_token=attempt_token)
        logger.warning("job_retryable job_id=%s code=%s", job.id, e.code)
        return "retryable"
    except Exception as exc:  # noqa: BLE001
        with db_session() as session:
            from littleinfinity.jobs.service import get_job as _get

            current = _get(session, job.id)
            if current is None:
                return "missing_job"
            if current.claim_token != attempt_token or current.claimed_by != wid:
                return "lost_claim"
            if current.cancel_requested_at is not None:
                mark_job_failed(session, job.id, error_code="cancel_requested", worker_id=wid, claim_token=attempt_token)
                return "cancelled"
            mark_job_failed(session, job.id, error_code="handler_exception", worker_id=wid, claim_token=attempt_token)
        # Redacted: do not log exception message/trace (may contain secrets/PII).
        logger.error("job_failed job_id=%s error_type=%s", job.id, type(exc).__name__)
        return "failed"
    finally:
        stop.set()
        heartbeat.join(timeout=1.0)
    # Success: handler must have committed effects; mark done in new transaction
    with db_session() as session:
        from littleinfinity.jobs.service import get_job as _get

        current = _get(session, job.id)
        if current is None:
            return "missing_after_done"
        if current.cancel_requested_at is not None:
            mark_job_failed(session, job.id, error_code="cancel_requested", worker_id=wid, claim_token=attempt_token)
            return "cancelled"
        if current.status in ("done", "failed"):
            return current.status
        marked = mark_job_done(session, job.id, worker_id=wid, claim_token=attempt_token)
        if marked is None:
            return "not_marked_done"
    return "done"


def run_worker_forever(
    poll_interval_seconds: float = 2.0,
    *,
    max_jobs: int = 0,
    exit_when_idle: bool = False,
) -> None:
    """Blocking loop (dev/ops). Not used by API request handlers."""
    import time

    processed = 0
    while True:
        result = run_once()
        if result == "no_job":
            if exit_when_idle:
                return
        else:
            processed += 1
            if max_jobs > 0 and processed >= max_jobs:
                return
        time.sleep(max(0.1, poll_interval_seconds))


def register_configured_handlers() -> None:
    """Register explicitly enabled handlers. No implicit imports/registration."""
    if os.environ.get("LI_ENABLE_DOCUMENT_IMPORT_HANDLER") == "1":
        from littleinfinity.jobs.handlers.document_import import handle_document_import
        if "imports.documents" not in registry.registered_job_types():
            registry.register_handler("imports.documents",handle_document_import)
    if os.environ.get("LI_ENABLE_HEALTH_PING_HANDLER") == "1":
        from littleinfinity.jobs.handlers.health_ping import handle_health_ping

        if "jobs.health_ping" not in registry.registered_job_types():
            registry.register_handler("jobs.health_ping", handle_health_ping)


def main() -> None:
    logging.basicConfig(level=os.environ.get("LI_LOG_LEVEL", "INFO"))
    register_configured_handlers()
    if os.environ.get("LI_WORKER_RUN_ONCE") == "1":
        result = run_once()
        print(result)
        return
    run_worker_forever(_poll_seconds(), max_jobs=_max_jobs(), exit_when_idle=_exit_when_idle())


if __name__ == "__main__":
    main()
