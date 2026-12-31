# CORE-DB-JOBS-C1 PostgreSQL validation runbook (verified 2026-12-13)

Use an isolated PostgreSQL cluster and a uniquely named database you own. Do **not** target
root's `li_release_test_*` database or any database containing personal data. Record the exact
commands and results in `opencode/WORK_LOG.md`; do not claim a gate passed from this runbook alone.

## Preconditions

- PostgreSQL server and matching client tools (`createdb`, `dropdb`, `psql`, `pg_dump`). The client
  major version must be at least the server major version; PostgreSQL 17 `pg_dump` cannot dump an
  PostgreSQL 18 server.
- Use the project venv Python (`backend\.venv\Scripts\python.exe`) so `psycopg` is available.
  `py -3` may not have it.
- Set an explicit destructive-test guard. The database name must contain `test` or `gate`.

```powershell
$env:LI_TEST_DATABASE_URL = "postgresql+psycopg://<owner>@127.0.0.1:<port>/<unique_gate_db>"
$env:LI_ALLOW_DESTRUCTIVE_DB_TESTS = "1"
$env:PYTHONPATH = "backend/src"
$env:PG_BIN = "<directory containing createdb/dropdb/psql/pg_dump>"
$env:LI_PG_BIN = $env:PG_BIN   # needed by the backup/restore recovery test
```

`LI_PG_BIN` matters on a machine where PATH resolves an older `pg_dump` than the server. Without
it, `tests/integration/test_postgres_recovery.py` fails with `postgres_client_failed`.

## 1) Create and verify the isolated database

```powershell
& "$env:PG_BIN\createdb.exe" -w -h 127.0.0.1 -p <port> -U <owner> <unique_gate_db>
& "$env:PG_BIN\psql.exe" -w -h 127.0.0.1 -p <port> -U <owner> -d postgres -tAc "select current_setting('server_version')"
```

## 2) Jobs gate and concurrency (the database is migrated by the gate test)

```powershell
backend\.venv\Scripts\python.exe -m pytest tests/integration/test_core_db_jobs_postgres_gate.py -q --basetemp="$env:TEMP\opencode\pytest-jobs-gate"
backend\.venv\Scripts\python.exe -m pytest tests/integration/test_job_concurrency_postgres.py -q --basetemp="$env:TEMP\opencode\pytest-jobs-race"
```

Alternatively, with `LI_ALLOW_DESTRUCTIVE_DB_TESTS=1` set:

```powershell
& .\scripts\run_jobs_postgres_gate.ps1 -DatabaseUrl $env:LI_TEST_DATABASE_URL
```

The script prefers `backend/.venv` Python (or `LI_PYTHON`), runs Alembic upgrade/downgrade/upgrade, then runs the jobs gate, concurrency, document-replay and cursor/identity freshness tests. It uses an explicit pytest basetemp and deselects SQLite-only parameter variants, so the run is PostgreSQL-focused. Current verified result: **20 passed, 14 deselected**.

Expected coverage: Alembic upgrade/downgrade/upgrade, idempotency uniqueness, claim/lease/token
fencing, expired-lease reclaim, cancel terminalization, and a two-session claim race where the
stale token cannot complete or renew. The gate test leaves the migrated schema in place, so the
concurrency test can reuse the same database.

Always pass an explicit `--basetemp` under the user temp directory on Windows; pytest's default
temp root may be access-denied in this sandbox.

## 3) Import-handler checkpoint/cancel probes

```powershell
backend\.venv\Scripts\python.exe -m pytest tests/integration/test_document_import_worker.py -q --basetemp="$env:TEMP\opencode\pytest-import-worker"
```

This runs SQLite and PostgreSQL variants. The PostgreSQL cases exercise crash-before-unit checkpoint
resume under a new owner, cancellation preventing unit effects, and stale-owner rejection. The
fixture prepares its own schema; a separate database is fine.

## 4) Recovery client compatibility (optional but part of a full run)

```powershell
backend\.venv\Scripts\python.exe -m pytest tests/integration/test_postgres_recovery.py -q --basetemp="$env:TEMP\opencode\pytest-recovery"
```

The test creates and drops its own temporary databases. It requires `LI_PG_BIN` when PATH points at
older client tools.

## 5) Cleanup

```powershell
& "$env:PG_BIN\dropdb.exe" -w -h 127.0.0.1 -p <port> -U <owner> --if-exists <unique_gate_db>
& "$env:PG_BIN\psql.exe" -w -h 127.0.0.1 -p <port> -U <owner> -d postgres -tAc "select datname from pg_database where datname like 'li_%'"
```

Drop only the database you created. Verify that root's database is still present and untouched.

## Recording results

Record: server version, client version, database name (not credentials), exact pytest commands,
pass/fail counts, elapsed time, any skipped PostgreSQL cases, and cleanup confirmation. Record
failures with their first error line. Never record passwords or personal content.
