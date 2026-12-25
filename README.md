# littleInfinity

A private, local-first personal information application. littleInfinity imports authorized
exports through source-neutral adapters into a PostgreSQL vault, preserves evidence and
provenance, and supports scoped retrieval and review without silently turning source data into
facts.

> **Status:** active development, not production-ready. No real personal export is imported,
> published, or sent to an external AI provider by default. Tests and committed fixtures use
> synthetic data only.

## What exists today

- Source-neutral canonical records with evidence links and namespaced extensions.
- Bounded capture readers and adapters for Instagram, Notion, and ChatGPT exports.
- A durable PostgreSQL import/worker foundation with claim, lease, checkpoint, retry, cancel,
  replay-verification, and privacy-guard behavior.
- Retained-document import and scoped exact/lexical search with provenance.
- Typed knowledge and evolution links that respect rejection and exclusion.
- A React + TypeScript owner interface with a saved-document knowledge view.
- Bounded owner authentication, capped API request bodies, configurable Secure cookies, and defensive response headers.
- A default-disabled, read-only MCP surface over authenticated, bounded read services.
- An optional offline embedding pilot; it does not enable cloud AI.
- Synthetic and isolated-PostgreSQL regression coverage across these paths.

Real-data import, backup/restore acceptance, full erasure workflows, release packaging, and the
later insight features remain open. See [Where we are](Docs/WHERE_WE_ARE.md) and the
[completion roadmap](Docs/PROJECT_COMPLETION_ROADMAP.md) for the honest boundary.

## Architecture

- `apps/web/` - React 19, TypeScript, Vite, Vitest, Playwright.
- `backend/src/littleinfinity/` - Python 3.13, FastAPI, SQLAlchemy, Alembic, and pytest.
- PostgreSQL is the durable store. Private uploads, models, exports, and backups stay outside Git.
- One modular monolith with shared domain, ingestion, storage, retrieval, intelligence, privacy,
  and job modules. No microservices, graph database, Redis, or separate vector service.

The detailed module map and boundaries are in
[Docs/ARCHITECTURE_AND_STACK.md](Docs/ARCHITECTURE_AND_STACK.md).

## Repository map

| Path | Contents |
| --- | --- |
| `apps/web/` | Owner-facing React client |
| `backend/` | Python package, tests, and Alembic migrations |
| `contracts/` | Versioned canonical examples |
| `Docs/` | Product, architecture, design, and operating documentation |
| `opencode/` | Current agent notes, handoff, work log, and retired planning archive |
| `scripts/` | Verification, preview, and local operator tooling |
| `tests/` | Synthetic unit, integration, and focused end-to-end checks |
| `deploy/` | Local container deployment files |

## Local development

Backend (from the repository root):

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -e "backend[dev]"
$env:PYTHONPATH = "backend/src"
backend/.venv/Scripts/python.exe -m pytest tests
```

Web:

```powershell
cd apps/web
npm install
npm run typecheck
npm test
npm run build
```

Or run the committed wrapper from the repository root:

```powershell
./scripts/run_web_checks.ps1
```

To serve the built UI from the API process, build `apps/web` and set
`LI_WEB_DIST` to its `dist` directory. API routes keep precedence; unknown
non-API paths fall back to the SPA index.

API and worker entry points are `littleinfinity-api` and `littleinfinity-worker` (or
`python -m littleinfinity.api.run` / `python -m littleinfinity.jobs.worker` with
`PYTHONPATH=backend/src`). Database configuration uses `LI_DATABASE_URL`; migrations live in
`backend/migrations/` and are applied with Alembic.

Validate a synthetic canonical bundle with:

```powershell
python scripts/validate_canonical_bundle.py contracts/examples/canonical_bundle_v3.json
```

Preview a synthetic Notion-style CSV with redacted row identities:

```powershell
python scripts/preview_notion_csv.py path/to/synthetic.csv
```

The PostgreSQL verification procedure and destructive-test guard are documented in
[opencode/CORE_DB_JOBS_C1_POSTGRES_RUNBOOK.md](opencode/CORE_DB_JOBS_C1_POSTGRES_RUNBOOK.md).
Use an isolated synthetic database and never point tests at personal data.

## Privacy and data boundaries

- `Data/` is private and gitignored. Do not copy, quote, log, or commit personal exports.
- Committed tests, fixtures, screenshots, and docs must use synthetic data.
- No secrets, credentials, databases, local models, or machine-specific runtime files in Git.
- Real-data import, cloud/provider calls, spending, public deployment, archive deletion, and
  personal-data reimport require the owner's explicit decision.
- The application is loopback-first and does not enable external AI by default.

## Branch workflow

- `main` is the stable, verified baseline.
- `opencode/development` is the active integration branch for ongoing OpenCode work.
- Create `feature/<short-topic>` from `opencode/development` for an isolated feature or fix.
  Keep unrelated work on separate branches and merge only after focused checks pass.
- Record the active task in [opencode/HANDOFF.json](opencode/HANDOFF.json) and the evidence in
  [opencode/WORK_LOG.md](opencode/WORK_LOG.md).

## Documentation

- [Agent instructions](AGENTS.md)
- [Documentation index](Docs/README.md)
- [Product master plan](Docs/PROJECT_MASTER_PLAN.md)
- [Architecture and stack](Docs/ARCHITECTURE_AND_STACK.md)
- [SDLC playbook](Docs/SDLC_PLAYBOOK.md)
- [Current agent status](opencode/README.md) and [handoff](opencode/HANDOFF.json)

## Verification snapshot

The full backend run at `92231f5` passed **630 tests with 23 subtests and 8 expected
skips** on isolated PostgreSQL 18. Focused jobs, import, retrieval, replay, and freshness checks
are also recorded in the work log. Browser end-to-end journeys have separate evidence and should
be rerun before a release claim.
