# Code review: current Little Infinity prototype

**Reviewed:** 10 December 2026. **Scope:** current worktree, OpenCode handoff/work log, job API/worker/storage/migrations, deployment scaffold, synthetic tests and the existing preview/contract inventory. No `Data/` file was opened. This is a focused implementation review, not release acceptance or a full audit of every preview branch.

## Verdict

The preview and canonical-contract work have useful synthetic coverage. The API also correctly keeps job creation disabled by default and import endpoints explicit as unimplemented. The durable job foundation is **not safe to enable for personal imports yet**. Lease ownership, effect atomicity and PostgreSQL verification need correction before `JOBS-001` or `CORE-DB-JOBS-C1` can be accepted. The frontend and Compose files remain marked scaffolds.

## Findings, in correction order

### 1. High — stale or unrelated workers can change a job's final state

`backend/src/littleinfinity/jobs/service.py` functions `mark_job_done`, `mark_job_failed` and `mark_job_retryable` fetch by job ID and commit without checking status, claim owner, current lease or claim generation. `renew_job_lease` checks a worker ID but not whether the lease has already expired. `worker.py` marks completion in a new transaction after executing the handler. `_worker_id()` defaults every process to `worker-local`.

**Effect:** after A's lease expires and B reclaims a job, A can mark B's job done/failed/retryable. An unowned caller can even mark a pending job done through the service helper. A worker with a reused ID can renew an expired lease. API job creation stays disabled by default, so this is a readiness defect, not evidence of a current personal-data incident.

**Reproduced:** a temporary synthetic SQLite DB was used to claim with A, expire the lease, reclaim with B, then call `mark_job_done` without an owner token; it returned `done`. Add PostgreSQL interleaving tests as the acceptance proof, since SQLite does not prove row-lock behavior.

**Correction:** give each claim a unique attempt/fencing token and require that token plus running status, unexpired lease and current policy/cancel state in conditional effect/checkpoint/terminal updates. Give each worker process a unique default identity. A stale attempt must lose cleanly and never overwrite newer state. Keep bounded effect/checkpoint transactions under the privacy guard planned by EGM L3.

### 2. High — committed effects can be duplicated on retry or reclaim

`backend/src/littleinfinity/jobs/handlers/health_ping.py` commits an inserted `HealthPingRecord` before `worker.py` marks the job done. `health_ping_records.job_id` has a nonunique index and no foreign key. A crash after the insert but before `done`, or concurrent execution after a lease loss, can insert another row for the same job. The worker's second `session.commit()` is described as “best effort”; it is not an atomic effect/checkpoint/completion contract.

**Correction:** make handler effects idempotent under a database uniqueness/business key and commit them with a guarded checkpoint/terminal transition where the unit permits. If a long job uses multiple bounded units, persist each unit's idempotency key/checkpoint in the same transaction. Test crash-after-effect, stale-owner commit and duplicate replay on isolated PostgreSQL. Do not generalize this handler pattern to personal imports.

### 3. High — PostgreSQL gate script can destroy any supplied database schema

`scripts/run_jobs_postgres_gate.ps1` accepts any PostgreSQL URL by prefix, then runs `alembic downgrade base`. `tests/integration/test_core_db_jobs_postgres_gate.py` teardown executes `DROP SCHEMA IF EXISTS public CASCADE; CREATE SCHEMA public;`. The comments say “isolated” but neither script nor test proves that the URL is disposable.

**Effect:** a mistaken `LI_TEST_DATABASE_URL` could erase a non-test database. This script was **not** run in this review.

**Correction:** require an explicit disposable test database identity and an independent sentinel created by setup, reject a URL shared with `LI_DATABASE_URL` unless explicitly verified as the disposable target, and avoid schema-wide teardown in a generic test. Prefer test-owned schema/database lifecycle with an exact target check before destructive operations. Keep all PostgreSQL gates synthetic.

### 4. Medium — expired running jobs bypass `max_attempts`

`claim_next_job` limits pending jobs by attempts, but its expired-running branch lacks that limit. Repeated crashes can therefore exceed `max_attempts`. A synthetic temporary DB with `max_attempts=1` was reclaimed and reported `attempts=2`.

**Correction:** define terminal behavior for an expired, exhausted job and for an exhausted cancel-requested job, then apply it in the claim/reaper transaction. Add a regression for repeated crash/expiry, not only retryable exceptions.

### 5. Medium — full test suite depends on registry state from earlier tests

`tests/unit/test_jobs_api_enqueue_guard.py` enables/registers `jobs.health_ping` but only clears environment variables in teardown. `tests/unit/test_jobs_registry_guard.py` assumes an empty process-wide registry. The latter passes alone (2 passed) but fails after the former (1 failed, 4 passed). This is a test-isolation defect; it does not show accidental production registration at import.

**Correction:** use a registry fixture/context that snapshots/restores handlers, or clear it in every test teardown. The default-registration test should verify import behavior in a fresh registry/process rather than relying on suite order. Re-run the complete suite in target Python 3.13.

### 6. Medium — idempotency key reuse with a different request returns the old job

`create_job` returns the existing row for the key without comparing job type, scope, policy or other request fields. A caller can submit the same key for a different operation and receive the first job as if it matched. The unique constraint prevents duplicate keys but does not establish payload equivalence.

**Correction:** persist a canonical request fingerprint or compare all identity-defining fields, return a conflict for a mismatched request, and test both a true retry and a conflicting retry under concurrent PostgreSQL transactions.

### 7. Medium before real-data handlers — exception diagnostics are not reliably redacted

`worker.py` uses `logger.exception` and `exc_info=True`; `mark_job_failed`/`mark_job_retryable` store arbitrary `error_detail` text after truncation, not redaction. A future parser/handler exception may include personal content or paths. Current enabled sample handler uses synthetic data only.

**Correction:** store allowlisted error codes and safe structured metadata, and omit traceback/message values from routine private-data logs. Verify with a synthetic secret marker in an exception that it appears nowhere in database status or logs.

## Incomplete work, not defects misrepresented as complete

- PostgreSQL migrations and claim/lease concurrency have not been run on an isolated server in this review or OpenCode's latest handoff. Docker daemon is unavailable here. The migration contains vault tables, but SQLAlchemy models currently cover only jobs and health-ping records; the durable import contract is still a scaffold.
- `deploy/Dockerfile.api` and `deploy/Dockerfile.worker` print placeholder messages using Python 3.12, while `backend/pyproject.toml` requires Python 3.13. Compose uses PostgreSQL 16 and does not give API/worker `LI_DATABASE_URL`; it cannot be treated as an application deployment. Files clearly label themselves placeholders.
- `apps/web/src/App.tsx` is a health screen. `apps/web/` has no npm lockfile. Import upload/status routes return HTTP 501. Saved library, text search, backup/restore and real import are not implemented.
- Session storage is process-local and cookie `secure=False` is for loopback HTTP development. Finish the planned security acceptance before any wider access or real personal-data use.

## Verification performed and limits

- `PYTHONPATH=backend/src python -m pytest -q tests/unit tests/integration`: **174 passed, 1 failed, 6 skipped, 16 subtests passed** in 112.67 seconds. The single failure is finding 5; PostgreSQL tests skipped. Pytest cache emitted access warnings, which did not cause the failure.
- `PYTHONPATH=backend/src python -m pytest -q -p no:cacheprovider tests/unit/test_jobs_registry_guard.py`: **2 passed**.
- `PYTHONPATH=backend/src python -m pytest -q -p no:cacheprovider tests/unit/test_jobs_api_enqueue_guard.py tests/unit/test_jobs_registry_guard.py`: **1 failed, 4 passed**, reproducing test-order dependence.
- Temporary synthetic SQLite reproduction: expired job with `max_attempts=1` reclaimed with `attempts=2`; unowned `mark_job_done` returned `done`. This demonstrates service behavior, not PostgreSQL locking.
- Tests ran under installed Python **3.12.10**, below the project's declared `>=3.13`. No target-runtime, web build, Docker deployment, isolated PostgreSQL, real export, privacy or recovery gate was validated.

**Recommended next action for OpenCode:** handle findings 1–4 and 6 as one bounded job-foundation correction, with focused synthetic unit tests and isolated PostgreSQL race/migration tests; fix test isolation (5) and diagnostic redaction (7) before enabling real-data handlers. Keep job creation disabled by default and continue independent synthetic work if the database environment remains unavailable. Record each fix and exact checks in `opencode/WORK_LOG.md`; Codex review does not block OpenCode from proceeding.
