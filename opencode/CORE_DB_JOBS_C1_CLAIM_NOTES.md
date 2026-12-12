# CORE-DB-JOBS-C1 claim/lease implementation notes (doc-only)

**Do not implement fake completion.** This describes the intended shape for future code; nothing here is executed.

## DB assumptions
- PostgreSQL in production (target). `SELECT ... FOR UPDATE SKIP LOCKED` is preferred for concurrent workers.
- SQLite is only for explicit synthetic tests (`LI_TEST_DATABASE=1`); behavior of row locking differs — integration tests for claiming should target Postgres when possible (see runbook).

## Candidate selection (conceptual)
Runnable jobs (example policy, to be finalized):
- `status IN ('pending') OR (status='running' AND lease_expires_at < now() AND cancel_requested_at IS NULL)` — be careful not to reclaim cancelled jobs except by explicit policy.
- Order by `created_at`, `id` (deterministic).

## Transactional claim (sketch)
Within a single transaction:
1. Query one (or N) rows with `FOR UPDATE SKIP LOCKED`.
2. Re-validate predicates (lease expired, status still claimable).
3. Set:
   - `status = 'running'` (or dedicated state)
   - `claimed_by = <worker_id>`
   - `lease_expires_at = now + lease_ttl`
   - `heartbeat_at = now`
   - `attempts = attempts + 1` (if counting claim/start of attempt per policy)
   - `updated_at = now`
4. Commit. Only after commit may the worker proceed to execute the handler in a controlled way (handler may use its own transactions/checkpoints).

## Heartbeat
- Periodic update in its own short transaction: `heartbeat_at = now`, extend `lease_expires_at = now + lease_ttl`, only if still `claimed_by == worker_id` and not terminal/cancelled in a conflicting way.

## Cancel
- API sets `cancel_requested_at` (committed). Worker checks at safe points: if set, stop claiming further work, transition to `cancelled` only after committing any required cleanup/checkpoint rules (handler-defined).

## Integration with existing code (later)
- Extend `backend/src/littleinfinity/jobs/service.py` with functions like `claim_next_job(session, worker_id, lease_ttl, now)` that perform the locked update, returning the claimed `Job` or `None`.
- `worker.py` runs the loop described in `CORE_DB_JOBS_C1_WORKER_LOOP_SKELETON.md`.
- `registry.py` maps `job_type` to handlers; unknown type => committed terminal failure with redacted `last_error_code`.

## Testing notes
- Use time control (inject `now`) where practical.
- Test two sessions/workers racing: only one claim succeeds.
