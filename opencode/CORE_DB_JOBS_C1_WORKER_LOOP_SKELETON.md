# CORE-DB-JOBS-C1 worker loop skeleton (doc-only, non-running)

This is a **conceptual** outline only. Do **not** implement this as fake behavior that marks jobs done without committed handler effects.

## Outer loop (worker process)
1. Open DB session/engine via `littleinfinity.storage.database` (`LI_DATABASE_URL` required; Postgres in production).
2. Poll for candidate jobs (status `pending`, lease expired/reclaimable per policy) in a deterministic order.
3. **Transaction A (claim):** `SELECT ... FOR UPDATE SKIP LOCKED` (or equivalent) on a small batch; set `claimed_by`, `lease_expires_at`, `heartbeat_at=now`, bump `attempts` as per policy, set status to `running`. Commit Transaction A. If none, sleep/backoff.
4. Load job + handler from registry (`jobs.registry.get_handler(job.job_type)`). If missing, record terminal `failed`/`dead_letter` style outcome **in a committed transaction** with redacted `last_error_code` (e.g. `unknown_job_type`) — never `done`.
5. **Transaction B (execute boundary):** run handler. Handlers should be idempotent where possible and write checkpoints/progress via their own committed transactions at safe boundaries (see design doc). The worker must **not** set `done` outside a transaction that also records the handler’s final committed effects plan/result.
6. On success: in a final committed transaction set `status='done'`, clear lease fields as appropriate, persist any final checkpoint — **only after** handler effects are durable.
7. On handler failure (retryable): committed transaction updates `status` back to `pending`/retry state, `lease_expires_at` cleared or short, `last_error_*`, backoff metadata if added later.
8. On handler failure (terminal): committed transaction sets `status='failed'`, redacted error, no further retries.
9. On cancel observed: transition to `cancelled` in a committed transaction after honoring handler cancellation rules (or mark cancelled at next safe point) — document per handler.

## What must never happen
- Setting `status='done'` in the same transaction as “I called the function” without proving committed effects (or without the handler’s own committed writes being the source of truth).
- Any route/helper that marks done without running a registered handler for a real job (the old dev completion shortcut is removed by design).

## Related files
- `backend/src/littleinfinity/jobs/worker.py` (stub)
- `backend/src/littleinfinity/jobs/registry.py` (scaffold)
- `backend/src/littleinfinity/jobs/service.py` (minimal helpers today)
- `opencode/CORE_DB_JOBS_C1_WORKER_DESIGN.md`
