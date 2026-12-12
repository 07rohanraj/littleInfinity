# CORE-DB-JOBS-C1 first handler plan (doc-only)

Goal: pick the smallest **real** handler path that can later be exercised after Postgres validation and worker/claim implementation, without importing personal data and without faking completion.

## Constraints (reminder)
- No marking `done` without committed handler effects.
- Job creation API is currently **503** until supported handlers/worker exist (`POST /api/v1/jobs`).
- PostgreSQL is target store; migrations authoritative. DB gate unclaimed until isolated Postgres validation is done.

## Candidate: `jobs.health_ping` (recommended first)
**Job type:** `jobs.health_ping` (example name; finalize when implementing)

**Purpose:** prove end-to-end plumbing (enqueue allowed only when registered+worker ready in future, claim, handler runs, checkpoint optional, `done` only after committed effect) with no external side effects beyond DB.

**Idempotency:** use existing `idempotency_key` on `jobs` (unique). For a ping, callers may supply a key per logical request; re-enqueueing same key should return existing job (current `create_job` behavior). Handler must be idempotent if retried after partial progress (ping is trivial, but design for it).

**Scope/policy (optional):** `scope_type="system"`, `scope_id="api"` or omitted; `policy_version` can record handler version string.

**Committed effect (minimal, real):**
- In the handler’s committed transaction (or worker’s final transaction per design), write a small audit row in a new table (e.g. `job_health_pings`) OR update `checkpoint_json` with `{ "last_ping_at": "<iso>", "worker_id": "..." }` and commit that update as the durable effect before setting job `done`. Prefer an explicit table if you want queryable history; otherwise document that checkpoint-only is the effect for this handler.
- **Do not** set `done` if the committed write fails.

**Checkpoint:** optional for ping; if used, store only non-sensitive timestamps/ids.

**Cancellation:** not critical; check `cancel_requested_at` early and exit to `cancelled` path with committed state if desired.

**Error handling:** any unexpected exception → retry/failed per worker policy with redacted `last_error_code` (e.g. `handler_exception`), never `done`.

## API enablement (when ready)
- Register `jobs.health_ping` in `jobs.registry` only when the handler implementation is tested.
- In `POST /api/v1/jobs`, allow `job_type="jobs.health_ping"` (or reject others) once handler+worker can process it end-to-end in isolated tests.
- Remove/replace the blanket 503 only at that point, with clear documentation.

## What this plan is NOT
- Not a request to add the handler code now.
- Not a claim that DB/Postgres validation is done.
- Not importing or processing personal data.

## Follow-up implementation order (after DB gate + claim/worker slices)
1. Alembic migration for any new table (if chosen) + Postgres validation (runbook).
2. Implement `jobs.health_ping` handler + unit/integration tests (synthetic).
3. Implement claim loop + worker main path per design docs.
4. Enable API for `jobs.health_ping` only, verify idempotency and “done after commit”.
