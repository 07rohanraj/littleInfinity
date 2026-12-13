# CORE-DB-JOBS-C1 worker + durable job design note (doc-only)

This note records required semantics to satisfy `opencode/archive/WORK_ORDER.md` `CORE-DB-JOBS-C1` before enabling real job processing. No code in this file changes runtime behavior.

## Non-negotiables
- Do **not** mark a job `done` until the handler’s effects and checkpoint/terminal state commit in the same logical outcome as defined below (committed effects before `done`).
- Do **not** restore fake completion helpers/routes (no “dev mark done” that bypasses handlers).
- PostgreSQL is the target store. SQLite is only for explicitly configured synthetic unit tests (`LI_TEST_DATABASE=1`) per `storage/database.py` policy.
- Migrations are authoritative: API startup checks for `jobs` (and `alembic_version` on Postgres) and refuses to run on unmigrated DB.

## Current gaps (as of this note)
- `backend/src/littleinfinity/jobs/worker.py` is a stub (`NotImplementedError`).
- `backend/src/littleinfinity/jobs/service.py` provides `create_job`, `get_job`, `mark_cancel_requested` only (no claim/lease/heartbeat/checkpoint/retry/cancel execution logic).
- `backend/src/littleinfinity/api/app.py` returns **503** for `POST /api/v1/jobs` (“Job processing is not available”).

## Target model (align with `jobs_001_scaffold_jobs_table.py` + `storage/models.Job`)
Fields relevant to correctness (conceptual): `status`, `claimed_by`, `lease_expires_at`, `heartbeat_at`, `attempts`, `max_attempts`, `checkpoint_json`, `cancel_requested_at`, `last_error_code/detail/at`, `idempotency_key`, `job_type`, scope/policy fields.

### Claim (transactional)
- Worker polls for runnable jobs (e.g. `status='pending'` or retryable states per policy) ordered deterministically (e.g. `created_at`, `id`).
- Claim must be **atomic** (single transaction / `UPDATE ... WHERE ... RETURNING ...` or equivalent): only one worker wins; set `status='running'` (or equivalent), `claimed_by`, `lease_expires_at = now + lease_ttl`, `heartbeat_at=now`, increment `attempts` as appropriate to the attempt model.
- Idempotency: `create_job` already enforces uniqueness on `idempotency_key` (DB constraint `uq_jobs_idempotency_key`). Enqueue API should remain idempotent: same key returns existing job record/state as designed (no duplicate work). 

### Lease + heartbeat
- While running, worker periodically renews lease (`lease_expires_at`) and updates `heartbeat_at` inside transactions tied to progress where practical.
- If lease expires with work incomplete and no terminal commit, another worker may reclaim (after visibility rules) — handler must be safe under at-least-once/retry assumptions or use checkpoints to resume.

### Checkpoint
- `checkpoint_json` stores minimal resume state (opaque to API except maybe redacted summary later). Updates should be committed at safe boundaries (e.g. after durable side effects of a step) so recovery can continue without repeating committed effects where possible.

### Cancel
- `cancel_requested_at` set by API/owner action (when implemented). Worker checks between steps/before long operations and transitions to a terminal cancelled state only after committing any required rollback/partial accounting rules (document per handler).
- API must not promise instant cancellation for in-flight non-interruptible work without handler cooperation.

### Retry / failure
- On transient failure: increment bookkeeping per policy, set `last_error_code/detail/at` (redacted), schedule retry by resetting to pending/runnable or a retry state with backoff — **only** after transaction commit that records the failure state (or uses a consistent state machine).
- On permanent failure / max attempts: terminal `failed` with redacted error fields; never lose the record of failure needed for operator/debugging without exposing sensitive content.

### Terminal success (`done`)
- Set `status='done'` only after all committed effects of the job are durable (DB writes, files moved to final locations per policy, etc., as applicable to handler).
- If effects span systems, define an outbox/saga or idempotent steps; this note does not choose that — implementers must document the chosen invariant per handler.

## Handler registry
- Define a registry mapping `job_type` (+ optional `policy_version`) to a handler function/module.
- `POST /api/v1/jobs` must only accept `job_type` values that have a registered, enabled handler (or be rejected) — prevents accepting work nothing can do.
- Handlers receive a DB session/transaction strategy consistent with the worker loop (avoid holding long transactions across external I/O without care).

## API enablement (after worker + handlers exist)
- Remove/replace the current `503` “Job processing is not available” behavior **only** when: at least one handler is registered, worker can process it end-to-end in staging/isolated tests, and idempotency + status reads remain safe.
- Keep `no-store` and auth/CSRF rules as currently enforced for job endpoints.

## Testing expectations (synthetic, isolated)
- Unit/integration tests (isolated DB): claim races (two workers), lease expiry reclaim, heartbeat refresh, checkpoint resume, cancel mid-job (where supported), retry then success/fail, idempotent enqueue returns same job.
- No real personal data; no network calls in unit tests unless explicitly mocked and documented.

## Out of scope for this note
- Concrete implementation code, Alembic changes beyond existing migrations, production deployment tuning. 
ogar
داشت   
