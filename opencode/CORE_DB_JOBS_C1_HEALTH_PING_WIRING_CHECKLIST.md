# CORE-DB-JOBS-C1 jobs.health_ping wiring checklist (doc-only)

Use when implementing/running the first real handler. Do **not** enable until prerequisites are met and tests pass.

## Prerequisites (must be true)
- Isolated Postgres validation completed per `opencode/CORE_DB_JOBS_C1_POSTGRES_RUNBOOK.md` and recorded in `opencode/WORK_LOG.md` (DB gate claimed for that validation). If not done, **do not** proceed to “enable in API”.
- Transactional worker claim/lease implemented (`claim_next_job` real, worker loop per `CORE_DB_JOBS_C1_WORKER_LOOP_SKELETON.md`), with committed-effects-before-done enforced.
- Handler implementation of `jobs.health_ping` is complete per `CORE_DB_JOBS_C1_FIRST_HANDLER_PLAN.md` (committed effect defined: e.g. `job_health_pings` row or checkpoint write committed before `done`).

## Steps
1. **Register handler** in a controlled startup path (e.g. worker process startup): call `jobs.registry.register_handler("jobs.health_ping", handle_health_ping)`. Do not register from request handlers.
2. **Implement handler** in `backend/src/littleinfinity/jobs/handlers/health_ping.py` (replace `NotImplementedError`). Keep it idempotent where reasonable; write committed effect before returning success.
3. **Worker**: ensure unknown job types are terminal-failed with redacted error (per design). Ensure `done` is set only after committed effect.
4. **API (`POST /api/v1/jobs`)**: replace the blanket `503 "Job processing is not available"` **only** for allowed `job_type` values (start with `["jobs.health_ping"]`) once at least one worker process can run it. Keep auth + CSRF. Return job id/status per existing contract; document behavior.
5. **Tests (synthetic)**: add tests per `CORE_DB_JOBS_C1_WORKER_TEST_PLAN.md` covering health_ping path: enqueue allowed for registered type, worker processes to `done`, idempotent enqueue returns same job, failure path sets redacted error (no done). Use isolated DB.
6. **Docs**: update `opencode/WORK_LOG.md` with commands/checks; do not claim real-data processing.

## What to avoid
- Registering handlers that can touch personal `Data/` in this first step.
- Enabling other job types without their own design + tests.
- Claiming DB gate passed without the runbook evidence.
