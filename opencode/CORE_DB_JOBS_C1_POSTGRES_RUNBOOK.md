# CORE-DB-JOBS-C1 Postgres/Alembic validation runbook (doc-only)

Use this when an isolated PostgreSQL instance is available. Do **not** claim the DB gate passed until these steps are executed and results recorded in `opencode/WORK_LOG.md`.

## Preconditions
- Docker Desktop/daemon running (or another isolated Postgres you control). Do not use production data.
- Set env vars in the shell you run commands from (PowerShell example shown):

```powershell
$env:LI_DATABASE_URL = "postgresql+psycopg://li:li@127.0.0.1:55432/li_test"
# Ensure LI_TEST_DATABASE is NOT set for real Postgres validation.
Remove-Item Env:LI_TEST_DATABASE -ErrorAction SilentlyContinue
```

## 1) Start isolated Postgres (example)
```powershell
docker run --rm --name li_pg_c1 -e POSTGRES_PASSWORD=li -e POSTGRES_USER=li -e POSTGRES_DB=li_test -p 55432:5432 postgres:16
```
Keep it running in a separate terminal, or run detached (`-d`) and stop later (`docker stop li_pg_c1`).

## 2) Run Alembic from `backend/`
From repo root:
```powershell
cd "D:\Learning\AI projects\littleInfinity\backend"
# If alembic not on PATH, use: python -m alembic ...
alembic upgrade head
```
Record output. Then verify in DB (example with `psql` if installed):
- `alembic_version` table exists
- `jobs` table exists (from `jobs_001_scaffold_jobs_table.py`)
- IG-DB-025 tables exist per `20261204_000001_ig_db_025_scaffold_vault_tables.py` (spot-check a few)

## 3) Downgrade/upgrade sanity
```powershell
alembic downgrade -1
alembic upgrade head
```
Record any errors. If multiple heads/revisions are unexpected, stop and record.

## 4) Spot checks (match code)
- `backend/src/littleinfinity/storage/models.py` `Job`: unique `idempotency_key`, indexes on `status`, `lease_expires_at`.
- Migrations: `uq_jobs_idempotency_key`, IG-DB-025 FKs/uniques as defined in revision files.
- Confirm `migrations/env.py` loads `LI_DATABASE_URL` and does not silently use SQLite for this validation (must be Postgres URL).

## 5) What to record (in `opencode/WORK_LOG.md`)
- Exact commands run, Postgres image/tag, port.
- `alembic upgrade head` result (success/fail + first error line if any).
- `alembic downgrade -1` / re-upgrade result.
- Any constraint/index mismatches vs models/migrations.
- If tooling missing (no Docker/psql), state that explicitly — do **not** claim gate passed.

## Current known gaps (do not repeat as reason to idle later except as blocker)
- Prior session: Docker daemon not reachable; `psql`/`pg_isready` not on PATH; `alembic.exe` found under Python312 Scripts. This runbook is the handoff for the next attempt.
