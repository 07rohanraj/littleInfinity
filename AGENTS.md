# Agent instructions

This repository contains the littleInfinity project. Codex has been retired as a separate
agent. OpenCode is the single engineering agent and owns the `opencode/` workspace. Rohan is
the owner and final authority on product and privacy choices.

Before doing any work, read:

- this file, [`opencode/README.md`](opencode/README.md), [`opencode/HANDOFF.json`](opencode/HANDOFF.json), and the latest entries in [`opencode/WORK_LOG.md`](opencode/WORK_LOG.md);
- [`opencode/archive/WORK_ORDER.md`](opencode/archive/WORK_ORDER.md) and [`opencode/archive/TASK_BACKLOG.md`](opencode/archive/TASK_BACKLOG.md);
- [`Docs/PROJECT_MASTER_PLAN.md`](Docs/PROJECT_MASTER_PLAN.md), [`Docs/ARCHITECTURE_AND_STACK.md`](Docs/ARCHITECTURE_AND_STACK.md), [`Docs/SDLC_PLAYBOOK.md`](Docs/SDLC_PLAYBOOK.md), and [`Docs/REFERENCE_CODE_STANDARD.md`](Docs/REFERENCE_CODE_STANDARD.md);
- the relevant design, migration, or source-specific documentation for the task.

The archived work orders, backlog, reviews, and handoffs preserve project context. They are
historical input, not a separate authority. If an archived document conflicts with this file,
current `Docs/` decisions, the implementation, or Rohan's current prompt, the current
authority wins.

## Ownership and workflow

- OpenCode owns all agent notes under `opencode/`, including `opencode/archive/`. There is no
  separate reviewer or assignment gate.
- Rohan's current prompt takes priority. Otherwise choose a useful planned task, correction,
  prerequisite, or self-defined task and record the choice and reason in
  `opencode/WORK_LOG.md`.
- Keep `opencode/HANDOFF.json` current: `working` before a task, then `ready_for_review` (or
  `blocked`) with changed paths, checks, and limitations.
- Review your own work with focused tests, type checks, and documentation updates. Do not claim
  checks that were not run.
- Keep the agreed PostgreSQL, modular-monolith, and source-neutral application direction unless
  Rohan changes it. Focused evidence-backed architecture changes are allowed; record them in
  `Docs/DECISIONS.md` or the relevant design document.
- Keep the repository organized. Create modules or folders when real implementation needs them,
  not as speculative placeholders.
- Keep `main` as the stable baseline, use `opencode/development` for ongoing integration,
  and create `feature/<short-topic>` branches for isolated changes. Record the active task and
  branch in `opencode/HANDOFF.json` and the evidence in `opencode/WORK_LOG.md`.

## Completed task timeline

Follow [the task timeline](Docs/TASK_TIMELINE.md) after each verified feature or fix.
Use the project-local `git-commit` skill when available. Make one scoped commit and
publish the reviewed feature branch using the documented helper within authorized scope.
Record the commit, checks and confirmed remote status or blocker in the handoff.

## Product and data boundaries

- littleInfinity is a private, local-first personal information application.
- Do not inspect, enumerate, quote, copy, or process personal data from `Data/` unless Rohan
  explicitly authorizes that source and purpose for the task.
- Tests, fixtures, screenshots, logs, and documentation must use synthetic data only.
- Never commit secrets, credentials, personal exports, generated personal content, databases,
  local models, backups, or machine-specific runtime files.
- Real-data import, provider/cloud calls, spending, public deployment, source-archive deletion,
  and personal-data reimport require Rohan's explicit choice. Do not infer authorization from a
  planning document or an old review.
- Keep private runtime data, uploads, models, and backups outside Git.

## Source-neutral design

Instagram is one source, not the application's data model. Keep intake, API, jobs, persistence,
retrieval, privacy, and UI contracts independent of any one provider's export layout or
terminology. A ZIP or folder is an input container; identify a source from its contents.

Source-format detection and field mapping belong behind an adapter in
`backend/src/littleinfinity/ingestion/adapters/`. Adapters produce versioned, validated
canonical candidates for the shared pipeline. Do not add an Instagram-only database, upload
route, job flow, or retrieval path.

The shared model must represent different information kinds without forcing every item into an
Instagram-style message, post, or event. Preserve source provenance and source-specific details
through validated namespaced extensions when needed. Add a common field only when its meaning is
useful across sources. Before changing a shared schema or service, check how at least one
contrasting synthetic source (for example a document or measurement) would use it, then update
the contract and tests.

## Architecture and quality

Follow the responsibility map and detailed boundaries in
[`Docs/ARCHITECTURE_AND_STACK.md`](Docs/ARCHITECTURE_AND_STACK.md). Keep HTTP handling, domain
rules, source parsing, orchestration, persistence, and UI in their respective modules.
Dependencies flow toward shared contracts and domain rules. Shared modules must not import a
source adapter or know source JSON paths. Avoid duplicate representations and catch-all helper
modules.

For each feature, identify the owning module, input/output contract, validation, failure
behavior, provenance/privacy implications, and focused verification before implementation.
Update the relevant contract, migration, and documentation when behavior changes. Apply the
conventions in [`Docs/REFERENCE_CODE_STANDARD.md`](Docs/REFERENCE_CODE_STANDARD.md) and the
quality gates in [`Docs/SDLC_PLAYBOOK.md`](Docs/SDLC_PLAYBOOK.md) proportionately.

Architecture baseline:

- one React + TypeScript client in `apps/web/`;
- one Python package in `backend/src/littleinfinity/` with API and worker entry points sharing
  domain, storage, ingestion, retrieval, intelligence, privacy, and job modules;
- PostgreSQL as the durable store, with versioned Alembic migrations;
- explicit versioned API contracts validated with Pydantic and generated frontend types;
- optional, replaceable AI providers with no unrestricted model-generated SQL, shell, or tool
  execution;
- a modular monolith, without microservices, a graph database, a separate vector service,
  Redis, or an orchestration framework unless a measured architecture change is recorded.

## Code standards

- Follow the selected stack: Python 3.13, pytest, React/TypeScript, Vitest, Playwright, and the
  project documentation conventions.
- Prefer small, cohesive modules and explicit types. Keep domain rules framework-independent and
  I/O at adapter, API, worker, and repository boundaries.
- Validate at boundaries. Use structured errors and redacted diagnostics; never log personal
  content, credentials, tokens, or full provider payloads.
- Use timezone-aware timestamps and preserve source time precision and unknown timezone
  information. Do not silently infer missing dates, authors, identities, or permissions.
- Make ingestion and job effects idempotent. Persist provenance and version transformations so
  derived objects can be traced, corrected, rebuilt, and deleted.
- When an ingestion output, selection rule, row disposition, or text transform changes, bump its
  parser or policy version and verify the version is recorded consistently.
- Use migrations for schema changes; do not mutate schemas manually or hide schema changes in
  application startup.
- Keep dependencies replaceable and locked. Do not add a dependency for a small routine task
  without need.
- Use accessible semantic UI with explicit loading, empty, and error states. Keep sensitive
  content out of browser persistent storage.
- Keep comments focused on why a non-obvious rule exists. Update public contracts and docs when
  they change.

## Verification and reporting

Run focused checks appropriate to the task, plus the repository's lint/typecheck commands when
they exist. Ordinary local development setup is authorized, including compatible Python/Node/uv
tools, project dependencies, lockfiles, and isolated synthetic databases or migrations. Keep
installs user- or workspace-scoped where practical and follow platform approval requirements.

Record what was and was not checked in `opencode/WORK_LOG.md`. On handoff, update
`opencode/HANDOFF.json` with the task ID, status, changed paths, checks, and concrete blockers.
