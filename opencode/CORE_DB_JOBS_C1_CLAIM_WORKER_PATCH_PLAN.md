# CORE-DB-JOBS-C1 concrete patch plan: claim + minimal worker (doc-only)

Goal: implement transactional job claiming and a minimal worker loop **without fake completion** (no `done` unless handler committed effects). This is a plan to apply in code later, with Postgres validation still pending.

## Preconditions before coding this slice
- Read `opencode/CORE_DB_JOBS_C1_POSTGRES_RUNBOOK.md` and be ready to validate on isolated Postgres when available (DB gate still unclaimed until run).
- No personal data; synthetic tests only.

## Proposed file changes (order)

### 1) `backend/src/littleinfinity/jobs/service.py`
- Replace `claim_next_job` stub:
  - Inputs: `session: Session`, `worker_id: str`, `lease_seconds: int`, `now: datetime | None = None` (use `datetime.now(timezone.utc)` if None).
  - Postgres: use `select(Job).where(<runnable predicates>).order_by(Job.created_at, Job.id).with_for_update(skip_locked=True).limit(1)`.
  - Runnable predicates (initial): `status == 'pending'` OR (`status == 'running'` AND `lease_expires_at < now` AND `cancel_requested_at IS NULL`). Confirm against `storage/models.Job` fields.
  - On found: set `status='running'`, `claimed_by`, `lease_expires_at = now + timedelta(seconds=lease_seconds)`, `heartbeat_at=now`, `attempts += 1`, `updated_at=now`, add/flush as appropriate, `session.commit()`, refresh, return job.
  - If none: return `None` (no commit needed if only read; ensure transaction behavior is clear).
- Add transition helpers (all commit, redacted errors only):
  - `mark_job_failed(session, job_id, *, error_code: str, error_detail: str | None = None, terminal: bool = True)` sets `status='failed'` or leaves retryable state per policy (start simple: terminal fail) with `last_error_*`, clear lease fields as desired.
  - `mark_job_retryable(...)` sets `status='pending'`, clears lease/claimed_by, sets `last_error_*` (increment attempts already happened at claim in this sketch — document choice).
  - `mark_job_done(session, job_id)` sets `status='done'`, clears lease fields, sets `updated_at`. **Caller must only invoke after handler committed effects.**
- Do **not** add any helper that marks done from arbitrary input without handler context in practice; keep API surface minimal.

### 2) `backend/src/littleinfinity/jobs/handlers/*` and `registry.py`
- Keep registry as-is initially. For first real path, implement `jobs.health_ping` per `CORE_DB_JOBS_C1_FIRST_HANDLER_PLAN.md` (committed effect: e.g. write to a new table or set checkpoint JSON and commit inside handler). Register explicitly in worker startup later.

### 3) `backend/src/littleinfinity/jobs/worker.py`
- Implement `run_worker_forever()` (or a `run_once()` helper for tests):
  - Loop: sleep/backoff when no job.
  - Open session via `storage.database.db_session()` (or engine/session factory), call `claim_next_job`.
  - If `None`, continue.
  - Resolve handler via `registry.get_handler(job.job_type)`: if missing, call a helper to mark terminal failed with `error_code="unknown_job_type"` in a new transaction, continue.
  - Execute handler: `handler(session, job)` — handler is responsible for its own transactions/checkpoints and **must commit effects before returning** for success.
  - On success: open new transaction, load job by id (or reattach carefully), call `mark_job_done`.
  - On `RetryableError` (define small exception type later) or chosen policy: mark retryable in committed tx.
  - On other exceptions: mark failed (terminal) in committed tx, log redacted `job_id`/`job_type`/`error_code`.
- Add `worker_id` generation (env or UUID) and configurable `lease_seconds`/poll interval via env (document defaults).

### 4) Optional: `backend/src/littleinfinity/jobs/errors.py` (new, small)
- Define `RetryableJobError(code: str, message: str | None = None)` for handler signaling.

### 5) Tests (after implementation)
- Follow `opencode/CORE_DB_JOBS_C1_WORKER_TEST_PLAN.md`.
- Start with unit tests using SQLite `LI_TEST_DATABASE=1` only where locking differences are acceptable (claim race tests may be skipped or noted as Postgres-only). Add Postgres integration tests when DB available.

### 6) API enablement (separate step, after worker+handler verified)
- In `backend/src/littleinfinity/api/app.py`, for `POST /api/v1/jobs` allow specific `job_type` values (e.g. `jobs.health_ping`) when registered/ready; still 503 for others or keep blanket 503 until policy decided. Must not enable before worker can process end-to-end in tests.

## Non-goals in this patch
- No fake `done` helpers.
- No enabling arbitrary job types in API.
- No Postgres migration changes unless required by a new handler (handled separately).

## Verification checklist (when implemented)
- `python -m py_compile ...` for changed files.
- Focused tests for service transitions and a simple handler case.
- Manual: run worker against an isolated DB with a seeded pending job, confirm `done` only after handler commits effect; confirm crash/lease behavior documented and tested later.
