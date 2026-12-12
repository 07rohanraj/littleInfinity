# CORE-DB-JOBS-C1 claim + worker implementation sketch (doc-only, non-running)

**Do not implement fake completion.** `done` only after committed handler effects. This is pseudocode/notes for a future coding slice.

## `jobs.service.claim_next_job` (sketch)

```python
# Pseudocode (not to paste blindly):
# from datetime import timedelta
# from sqlalchemy import select, update
# from sqlalchemy.orm import Session
#
# def claim_next_job(session: Session, *, worker_id: str, lease_seconds: int, now: datetime) -> Job | None:
#     # PostgreSQL path: SELECT ... FOR UPDATE SKIP LOCKED on candidate rows
#     # Example predicates (tune):
#     #   status == 'pending'
#     #   OR (status == 'running' AND lease_expires_at < now AND cancel_requested_at IS NULL)
#     stmt = (
#         select(Job)
#         .where(...)
#         .order_by(Job.created_at, Job.id)
#         .with_for_update(skip_locked=True)
#         .limit(1)
#     )
#     job = session.execute(stmt).scalar_one_or_none()
#     if job is None:
#         return None
#     job.status = 'running'
#     job.claimed_by = worker_id
#     job.lease_expires_at = now + timedelta(seconds=lease_seconds)
#     job.heartbeat_at = now
#     job.attempts = (job.attempts or 0) + 1
#     job.updated_at = now
#     session.add(job)
#     session.commit()  # commit claim before handler
#     session.refresh(job)
#     return job
```

Notes:
- Keep transaction short around claim.
- On SQLite (tests with `LI_TEST_DATABASE=1`) `FOR UPDATE SKIP LOCKED` may not behave like Postgres; prefer Postgres integration tests for race behavior.
- Never reclaim jobs with `cancel_requested_at` set except explicit policy.

## Worker loop (sketch)

```python
# Pseudocode:
# while running:
#   with db_session() as session:
#       job = claim_next_job(session, worker_id=wid, lease_seconds=TTL, now=utcnow())
#   if job is None:
#       sleep(backoff); continue
#   handler = get_handler(job.job_type)
#   if handler is None:
#       mark_terminal_failed(session_or_new_tx, job.id, error_code="unknown_job_type")
#       continue
#   try:
#       handler(session_for_handler, job)  # handler commits its own effects/checkpoints as needed
#   except RetryableError as e:
#       mark_retryable(session, job.id, redacted_code=e.code)
#       continue
#   except Exception as e:
#       mark_failed(session, job.id, redacted_code="handler_exception")
#       continue
#   # Only after handler success AND confirmed committed effects per design:
#   mark_done(session, job.id)
```

`mark_done`, `mark_failed`, `mark_retryable` must be implemented as committed transactions that update job row (and any handler audit tables already committed). Do **not** add a helper that sets `done` without those guarantees.

## Heartbeat (sketch)
- Optional background thread/task: periodically `UPDATE jobs SET heartbeat_at=now, lease_expires_at=now+ttl WHERE id=:id AND claimed_by=:wid AND status='running'` in short transactions.

## Files to touch later (reference)
- `backend/src/littleinfinity/jobs/service.py` (`claim_next_job`, terminal transitions)
- `backend/src/littleinfinity/jobs/worker.py` (loop)
- `backend/src/littleinfinity/jobs/registry.py` (already scaffolded)
- `backend/src/littleinfinity/api/app.py` (enable `POST /api/v1/jobs` only for supported types after handlers ready)
