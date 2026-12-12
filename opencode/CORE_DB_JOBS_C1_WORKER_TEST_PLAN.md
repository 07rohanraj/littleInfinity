# CORE-DB-JOBS-C1 worker test plan (doc-only, not implemented)

Synthetic, isolated tests only. Prefer explicit test DB setup (`LI_TEST_DATABASE=1` + temp SQLite for unit-style checks) or an isolated Postgres container when validating real constraints; never use personal data.

## Goals
Prove durable job semantics before enabling real job creation beyond 503: claim safety, lease/heartbeat behavior, checkpoint/resume, retry/failure, cancellation, idempotency, and that **`done` occurs only after committed handler effects**.

## Test cases (suggested)
1. **Idempotent enqueue** (service/API layer): same `idempotency_key` returns same job id; no duplicate row (align with `uq_jobs_idempotency_key`).
2. **Claim races**: two worker claim attempts against same runnable job; exactly one acquires lease/status transition (needs transactional claim test).
3. **Lease expiry reclaim**: job running with expired lease becomes reclaimable; new worker can claim; old worker must not silently overwrite terminal state inappropriately.
4. **Heartbeat refresh**: while running, heartbeat/lease extended within TTL expectations (time-mocked or controlled clock in tests).
5. **Checkpoint resume**: handler writes checkpoint then fails/restarts; resumed run continues from checkpoint (no duplicate committed side effects for completed steps, per handler invariant).
6. **Retry then success**: transient failure increments attempts, sets redacted error fields, returns to runnable; next claim succeeds and reaches `done` only after committed effects.
7. **Terminal failure**: max attempts exceeded → `failed` with redacted error; no further claims.
8. **Cancel requested**: `cancel_requested_at` set; worker observes and transitions to `cancelled` at a safe point (or documents non-interruptible behavior) — committed state consistent.
9. **Unknown job type**: claimed job with no registered handler results in committed terminal failure (`last_error_code` e.g. `unknown_job_type`), not `done`.
10. **No fake completion**: assert there is no code path that sets `done` without invoking the registered handler’s committed effect path (review + negative test where applicable).
11. **API gating**: `POST /api/v1/jobs` returns 503 until a supported handler is registered and worker is ready (current behavior preserved until explicit enablement).

## Fixtures/data
- Minimal `Job` rows inserted via SQLAlchemy in tests (or service helpers) with controlled timestamps/status.
- Fake handlers that record side effects in a test-controlled store committed in the handler’s transaction scope (or a test double) to assert “effects before done”.

## Commands (examples, adjust to project layout)
- Unit tests (after adding): `uv run --python 3.13 --project backend python -m pytest tests/unit/test_jobs_worker_*.py -v` (naming TBD) or `python -m unittest ...` matching repo convention.
- Postgres integration (optional, when available): run against isolated DB per `opencode/CORE_DB_JOBS_C1_POSTGRES_RUNBOOK.md`, record results in `opencode/WORK_LOG.md`.

## Out of scope
- Implementing the tests or the worker in this doc-only task.
