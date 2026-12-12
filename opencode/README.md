# opencode agent workspace

Agent-owned working notes written by the `opencode` agent for the owner and Codex. **This is not project documentation and not a replacement for `Docs/`.** It exists only so that context, decisions, and status are visible to both the owner and Codex.

## Authority and rules

1. [`AGENTS.md`](../AGENTS.md), [`Codex/AGENT.md`](../Codex/AGENT.md), [`Codex/WORK_ORDER.md`](../Codex/WORK_ORDER.md), [`Codex/TASK_BACKLOG.md`](../Codex/TASK_BACKLOG.md), and [`Codex/COORDINATION.md`](../Codex/COORDINATION.md) are the source of truth. Read them before any task.
2. Codex owns `Codex/`. This agent may read it but must never create, edit, rename, or delete anything there.
3. Codex makes plans and technical decisions. This agent follows them; it does not invent a parallel stack, service, or top-level application folder.
4. Real personal data from `Data/` is never inspected, copied, summarized into fixtures, or committed. Synthetic data only.
5. No secrets, credentials, machine-specific paths, or provider keys in this folder or in Git.
6. Run focused checks appropriate to each selected task; avoid unrelated broad verification, installs, migrations, network operations, and deployments without a documented need and authorization. Report what was and was not verified.
7. Before a task, set `opencode/HANDOFF.json` to its ID with `status: "working"`. On completion, write the work log and then set it to `ready_for_review` with changed paths, checks, and blockers. After that handoff, this agent may start the next unblocked backlog task without waiting for Codex review.
8. When an instruction or architecture needs to change, stop and report evidence to the owner/Codex instead of changing it unilaterally.

## Files in this folder

| File | Purpose |
| --- | --- |
| [PROJECT_UNDERSTANDING.md](PROJECT_UNDERSTANDING.md) | Consolidated understanding of the product, architecture, data lifecycle, decisions, and open questions |
| [DATA_INVENTORY.md](DATA_INVENTORY.md) | Non-sensitive, high-level inventory of `Data/` and the rules for handling it |
| [WORK_LOG.md](WORK_LOG.md) | Chronological record of what this agent read, did, and did not verify |
| [HANDOFF.json](HANDOFF.json) | Current task ID, status, changed paths, checks, and blockers |

## Current status

- Repository stage: delegated architecture; Instagram preview/verifier/bundle + v2 canonical contract + minimal API/web scaffold exist. Storage/jobs scaffolding exists but PostgreSQL/migrations/real worker remain unproven (see `Codex/WORK_ORDER.md` CORE-DB-JOBS-C1).
- `CORE-DB-JOBS-C1` (top priority): Codex safety slice done (no fake job completion/route, no startup `create_all()`, no SQLite default, Alembic wired to `LI_DATABASE_URL`, job creation returns 503 until real worker). Remaining: validate migrations on isolated PostgreSQL, implement real worker claim/lease/heartbeat/checkpoint/retry/cancel for registered handlers, then enable job API only for supported handlers. DB gate unclaimed in this session.
- `PLAT-001` / `SEC-001` / `IG-DB-025` / `JOBS-001`: scaffold slices present (ready for review historically) with known gaps; do not treat as production-ready.
- `IG-CONTRACT-024-C1`: correction recorded (v2 comment may omit unverified post; `owner_confirmed` requires self+user). Product baseline P01-P13 unresolved. Cloud/spending/public deploy/real-data ingestion/archive deletion: **not authorized**.
- Last updated: 2026-12-09.


## JOBS-001 (working, 2026-12-05, scaffold)
- Added ackend/src/littleinfinity/jobs/ (__init__.py, worker.py stub) and Alembic scaffold migration ackend/migrations/versions/20261205_000001_jobs_001_scaffold_jobs_table.py (jobs table: type/scope, policy/idempotency, lease/heartbeat, attempts, checkpoint/cancel, redacted error fields, indexes, unique idempotency key).
- Not wired to DB/worker loop; no migrations applied/run; no job tests yet. See opencode/HANDOFF.json + opencode/WORK_LOG.md.

## PLAT-001 update (ready_for_review, 2026-12-05)
- backend/pyproject.toml now requires-python>=3.13; generated backend/uv.lock via uv (Python 3.13.18). Focused API/canonical/IG-DB-025 schema tests pass under uv+py3.13. Remaining scaffold gaps noted in HANDOFF.json (web client gen/TanStack Query not done, Alembic/DB not wired, deploy not validated).

## JOBS-001 update (ready_for_review, 2026-12-05, follow-up)
- Added SQLAlchemy Job model + minimal job helpers (storage.models, jobs.service) and unit tests (SQLite, 3 passed). Still no Alembic apply/DB wiring, no worker loop/lease claim semantics, no API enqueue endpoint.

## JOBS-API-001 (ready_for_review, 2026-12-05)
- Added POST /api/v1/jobs (session + CSRF, no-store) backed by jobs.service.create_job with dev SQLite init (backend/src/littleinfinity/api/db.py, LI_DATABASE_URL override). Tests tests/unit/test_jobs_api.py (3 passed). Gaps: deprecated on_event, no GET/status, no Postgres wiring/worker processing.

## JOBS-API-002 (ready_for_review, 2026-12-05)
- Added GET /api/v1/jobs/{job_id} (session-required, no-store). Tests extended (5 passed). Gaps: no listing, no CSRF on GET, still scaffold DB/worker.

## JOBS-API-003 (ready_for_review, 2026-12-05)
- Added GET /api/v1/jobs (session-required, bounded list). Tests now 7 passed. Gaps: no cursor/filter, on_event deprecated, dev DB only.

## JOBS-API-004 (ready_for_review, 2026-12-05)
- GET /api/v1/jobs supports status filter and keyset cursor (before_created_at,before_id) + next_cursor. Tests 9 passed. Still on_event deprecated, dev SQLite only.

## JOBS-API-005 (ready_for_review, 2026-12-05)
- Migrated app startup to FastAPI lifespan (removed deprecated on_event). Jobs API tests 9 passed.

## JOBS-DEV-001 (ready_for_review, 2026-12-05)
- Added dev helper dev_process_one_pending() in jobs.service (+tests). Dev-only, no lease/worker loop, not exposed via API.

## JOBS-DEV-API-001 (ready_for_review, 2026-12-05)
- Added guarded POST /api/v1/dev/jobs/process-one (LI_DEV_JOBS_PROCESS=1, session+CSRF). Tests 13 passed. Dev-only.

## JOBS-DEV-API-002 (ready_for_review, 2026-12-05)
- Dev process-one accepts optional mark_failed/error_code body. Tests 14 passed.

## INTAKE-001 (ready_for_review, skeleton, 2026-12-05)
- Added ingestion/intake skeleton package + opencode/INTAKE_001_SKELETON_NOTES.md. No upload/extract/adapter/API yet.

## INTAKE-API-STUBS-001 (ready_for_review, 2026-12-06)
- Added session+CSRF guarded POST /api/v1/imports/upload and session-guarded GET /api/v1/imports/status returning 501 (no implementation).

## INTAKE-API-STUBS-TESTS-001 (ready_for_review, 2026-12-06)
- Added tests for imports upload/status stubs (auth, CSRF, 501) — 4 passed.

## INTAKE-001-NOTES-EXPAND (ready_for_review, 2026-12-06)
- Expanded INTAKE_001_SKELETON_NOTES.md (API sketch, safety checks, adapter boundary).

## CORE-DB-JOBS-C1-RUNBOOK-001 (ready_for_review, 2026-12-06)
- Added Postgres/Alembic validation runbook (doc-only).

## CORE-DB-JOBS-C1-WORKER-DESIGN-001 (ready_for_review, 2026-12-06)
- Added worker/claim design note (doc-only).

## CORE-DB-JOBS-C1-WORKER-SKELETON-001 (ready_for_review, 2026-12-06)
- Added jobs/registry.py scaffold; worker.py TODOs updated (no fake completion).

## CORE-DB-JOBS-C1-WORKER-LOOP-SKELETON-001 (ready_for_review, 2026-12-06)
- Added worker loop skeleton note (doc-only).

## CORE-DB-JOBS-C1-WORKER-TEST-PLAN-001 (ready_for_review, 2026-12-06)
- Added worker test plan (doc-only).

## CORE-DB-JOBS-C1-WORKER-TEST-SKELETON-001 (ready_for_review, 2026-12-06)
- Added skipped worker test skeleton.

## CORE-DB-JOBS-C1-CLAIM-NOTES-001 (ready_for_review, 2026-12-06)
- Added claim/lease implementation notes (doc-only).

## CORE-DB-JOBS-C1-CLAIM-API-SKELETON-001 (ready_for_review, 2026-12-06)
- Added claim_next_job stub in jobs.service (NotImplementedError).

## CORE-DB-JOBS-C1-HANDLER-EXEC-NOTES-001 (ready_for_review, 2026-12-06)
- Added handler execution/checkpoint notes (doc-only).

## CORE-DB-JOBS-C1-FIRST-HANDLER-PLAN-001 (ready_for_review, 2026-12-06)
- Added first handler plan (doc-only).

## CORE-DB-JOBS-C1-HEALTH-PINGS-MIGRATION-NOTES-001 (ready_for_review, 2026-12-06)
- Added migration sketch for optional job_health_pings (doc-only).

## CORE-DB-JOBS-C1-HEALTH-PING-SKELETON-001 (ready_for_review, 2026-12-06)
- Added health_ping handler skeleton (not registered).

## CORE-DB-JOBS-C1-HEALTH-PING-WIRING-CHECKLIST-001 (ready_for_review, 2026-12-06)
- Added health_ping wiring checklist (doc-only).

## CORE-DB-JOBS-C1-CLAIM-IMPL-SKETCH-001 (ready_for_review, 2026-12-06)
- Added claim/worker implementation sketch (doc-only).

## CORE-DB-JOBS-C1-CLAIM-WORKER-PATCH-PLAN-001 (ready_for_review, 2026-12-06)
- Added claim+worker patch plan (doc-only).

## CORE-DB-JOBS-C1-WORKER-RUNONCE-001 (ready_for_review, 2026-12-06)
- Added jobs.errors + minimal worker.run_once and tests (synthetic SQLite).

## CORE-DB-JOBS-C1-HEALTH-PING-IMPL-001 (ready_for_review, 2026-12-06)
- HealthPingRecord + migration + handler + worker test (synthetic SQLite).

## CORE-DB-JOBS-C1-HEALTH-PING-NOT-AUTOREG-TEST-001 (ready_for_review, 2026-12-06)
- Guard test: health_ping not auto-registered.

## CORE-DB-JOBS-C1-WORKER-RETRYABLE-TEST-001 (ready_for_review, 2026-12-06)
- Retryable worker path test added.

## CORE-DB-JOBS-C1-CLAIM-EMPTY-TEST-001 (ready_for_review, 2026-12-06)
- Added claim-empty test for job service.

## CORE-DB-JOBS-C1-SERVICE-TRANSITIONS-TEST-001 (ready_for_review, 2026-12-06)
- Added transition helper tests for job service.

## CORE-DB-JOBS-C1-REGISTRY-DUP-TEST-001 (ready_for_review, 2026-12-06)
- Registry duplicate registration test added.
