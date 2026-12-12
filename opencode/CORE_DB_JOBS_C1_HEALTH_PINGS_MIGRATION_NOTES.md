# CORE-DB-JOBS-C1 job_health_pings migration sketch (doc-only)

Use only if implementing `jobs.health_ping` with a dedicated audit table (alternative: store effect only in `jobs.checkpoint_json` per first-handler plan).

## Intent
Record each successful `jobs.health_ping` execution as a committed effect (row written in same logical DB outcome as handler success), with redacted/minimal fields.

## Proposed table (sketch)
Table name: `job_health_pings`

Columns (suggested):
- `id` VARCHAR(36) PK (UUID string, match `jobs.id` style)
- `job_id` VARCHAR(36) NOT NULL, FK -> `jobs.id` (ON DELETE CASCADE or RESTRICT; pick intentionally; CASCADE is convenient for dev cleanup)
- `worker_id` VARCHAR(128) NULL
- `pinged_at` TIMESTAMPTZ NOT NULL (handler/DB time at commit)
- `created_at` TIMESTAMPTZ NOT NULL

Indexes/constraints (suggested):
- Index on `job_id` (or unique if “one ping row per job” is required — clarify)
- No personal data columns

## Alembic revision notes (do not create files now)
- New revision under `backend/migrations/versions/`, `down_revision` should point to the latest applied-in-order revision in that chain (currently `jobs_001_scaffold_jobs_table.py` revision id `jobs_001_scaffold_0001` per file header in repo; verify before authoring).
- `upgrade()`: `op.create_table(...)`, `op.create_index(...)`.
- `downgrade()`: drop index then table.
- Keep SQLAlchemy `Base`/models in sync if you add an ORM model later (`backend/src/littleinfinity/storage/models.py`).

## Validation
- After writing migration: follow `opencode/CORE_DB_JOBS_C1_POSTGRES_RUNBOOK.md` (`alembic upgrade head`, spot checks, downgrade/upgrade sanity). Do **not** claim DB gate passed until run on an isolated Postgres.

## Not doing now
- No migration file created, no model changes, no handler code. This is planning only.
