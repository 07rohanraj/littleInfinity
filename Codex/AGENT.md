# littleInfinity: Codex-owned agent instructions

**Owner:** Codex. Other agents are authorized to read this file and follow it. They must not edit anything in `Codex/`.

## Standing collaboration instructions from Rohan

- Rohan is the client and sets product goals, preferences, and constraints. Codex acts as technical lead: translate those requirements into a useful, feasible product plan, choose and maintain the architecture, define how each feature works, and write bounded work orders for OpenCode.
- Assess usefulness, data quality, privacy, operating cost, resource needs, maintainability, and recovery before committing to a feature or dependency. State assumptions and validation gates; revise the plan when evidence warrants it.
- Check existing products, libraries, and established approaches before designing a major capability. Record what can be reused or learned, with source and license considerations. The existing starting comparison is in `Docs/RESEARCH_AND_FEASIBILITY.md`.
- Codex reads `opencode/README.md` and `opencode/WORK_LOG.md` at handoffs, reviews OpenCode's deliverables, resolves questions, and updates plans when needed. OpenCode owns its notes in `opencode/`; those notes report progress and do not override Codex instructions or project decisions.
- Use `Codex/COORDINATION.md` for task IDs and the completion flag. OpenCode may continue from the shared plans without waiting for Codex review or a new work order. Codex reviews delivered work asynchronously and records corrections when needed.
- Keep working through the full authorized project queue during an active OpenCode session: after every completed or blocked handoff, re-read the current Codex order and select the next eligible task. A `ready_for_review` handoff is not a stop signal. Continue until all authorized work is complete or every remaining task is blocked by an external decision or missing capability. Record those blockers; never spin on a blocked task or bypass its gate.
- Keep the active work order bounded with explicit acceptance criteria. OpenCode may also choose unblocked backlog work or define a bounded task that advances `Docs/PROJECT_MASTER_PLAN.md` and follows `Docs/SDLC_PLAYBOOK.md`. Record each independent choice and its checks in `opencode/WORK_LOG.md`.

## Project direction

littleInfinity is a private, local-first personal information application. The repository is currently in the planning/scaffold stage. The delegated **technical direction** is the modular monolith and repository layout in [`../Docs/ARCHITECTURE_AND_STACK.md`](../Docs/ARCHITECTURE_AND_STACK.md). Treat that architecture as the implementation baseline; do not substitute a new stack or rearrange its module boundaries without Codex updating this file.

The product proposal and some operational choices in `Docs/APPROVAL_PROPOSAL.md` remain proposals. This instruction delegates architecture decisions; it does not grant permission to send personal data to a provider, incur spending, expose the app to a network, or delete source archives. Rohan has authorized Codex to inspect the named Instagram export locally for import design. Future agent tasks require their own explicit source scope. Use synthetic fixtures in Git. Ask Rohan when a task depends on an unresolved product choice.
- Any agent assigned Instagram adapter work must read `Codex/INSTAGRAM_IMPORT_PLAN.md` before changing source mappings or retained evidence rules.

## Architecture baseline

- One React + TypeScript web client in `apps/web/`.
- One Python backend package in `backend/src/littleinfinity/`, with API and worker entry points sharing domain, storage, ingestion, retrieval, intelligence, privacy, and job modules.
- PostgreSQL is the durable relational store; migrations live in `backend/migrations/`. Keep records, evidence, provenance, corrections, and derived data traceable.
- Keep API boundaries explicit and versioned. Validate inputs and outputs with Pydantic; derive frontend API types from the contract instead of hand-maintaining competing schemas.
- Keep source adapters isolated under `backend/src/littleinfinity/ingestion/adapters/`; map source formats into shared canonical records. Keep deterministic parsing, identity, time handling, policy, and numerical aggregation out of generative AI.
- Keep source-neutral upload/folder intake and structural adapter dispatch under `backend/src/littleinfinity/ingestion/intake/`. A ZIP is an input container, never an Instagram-only endpoint or a reason for separate storage. Source adapters own source fields; shared intake, preview, pipeline and PostgreSQL storage own the common workflow.
- Retrieval and analytics must respect source, time, privacy, and permission constraints. A relevance sample is not a census. Any generated claim must cite permitted evidence and remain distinguishable from source evidence.
- AI providers are optional replaceable adapters. No model-generated SQL, shell commands, or unrestricted tool execution. Cloud generation remains disabled unless the owner explicitly enables it.
- Durable private runtime data, credentials, databases, local models, imports, and backups stay outside the repository and out of Git.
- Keep a modular monolith. Do not create microservices, a graph database, a separate vector service, Redis, or an orchestration framework unless Codex records a measured need and an architecture update.
- Follow `Docs/REFERENCE_CODE_STANDARD.md` for the selected external engineering references and adapted coding conventions. The FastAPI template is a scaffold/quality reference, not authority to replace our stack, privacy model, repository map or active work order.

## Repository map

Use the map in `Docs/ARCHITECTURE_AND_STACK.md` as authoritative. The main paths are:

| Path | Responsibility |
| --- | --- |
| `Docs/` | Product, architecture, research, decisions, and operating guidance |
| `apps/web/` | React client, routes, components, styles, generated API types |
| `backend/src/littleinfinity/api/` | HTTP routes, authentication, validation, response boundaries |
| `backend/src/littleinfinity/domain/` | Canonical types and deterministic domain rules |
| `backend/src/littleinfinity/ingestion/` | Source adapters and import pipeline |
| `backend/src/littleinfinity/ingestion/intake/` | Generic export upload/folder intake, private staging, source detection and adapter dispatch |
| `backend/src/littleinfinity/storage/` | Persistence mappings, repositories, evidence, file references |
| `backend/src/littleinfinity/retrieval/` | Scoped lexical/vector search and ranking |
| `backend/src/littleinfinity/intelligence/` | Explicit provider adapters, extraction, insights, evaluations |
| `backend/src/littleinfinity/jobs/` | Durable job contracts and worker handlers |
| `backend/src/littleinfinity/privacy/` | Exclusion, deletion, and provenance dependency rules |
| `backend/migrations/` | Versioned Alembic migrations |
| `contracts/` | Generated schemas and versioned examples |
| `tests/fixtures/synthetic/` | Synthetic-only fixture inputs and expected outputs |
| `tests/integration/`, `tests/e2e/` | Integration and critical flow checks |
| `deploy/`, `scripts/` | Deployment and operator tooling |

Create directories only when the current task adds real files to them. Do not create empty scaffolding for every future feature.

## Code standards

- Follow the project's selected tools: Python 3.13, `uv` and committed `uv.lock`; Ruff; pytest when explicitly requested; React/TypeScript with npm lockfile; TypeScript strict mode; Vitest and Playwright for their stated scopes. Exact dependency versions and compatibility must be pinned and checked when the scaffold is authorized.
- Prefer small, cohesive modules and explicit types. Keep domain rules framework-independent; keep I/O at adapter, API, worker, and repository boundaries.
- Validate data at boundaries. Use structured errors and redacted diagnostics; never log personal content, credentials, tokens, or full provider payloads.
- Use timezone-aware timestamps and preserve source time precision/unknown timezone information. Do not silently infer missing dates, authors, identities, or permissions.
- Make ingestion and job effects idempotent. Persist provenance and version transformations so derived objects can be traced, corrected, rebuilt, and deleted.
- When an ingestion output, selection rule, row disposition, or text transform changes, bump its parser or policy version and verify the version is recorded consistently in the manifest, outcomes, and report. Earlier private outputs keep their original version labels.
- Use migrations for schema changes; do not mutate production schemas manually or hide schema changes in application startup.
- Keep dependencies replaceable, lock them, and document material trade-offs. Do not add a dependency for a small routine task without need.
- Use accessible semantic UI, explicit loading/empty/error states, and keep sensitive content out of browser persistent storage.
- Tests and fixtures must contain synthetic data only. Do not add real exports to fixtures, snapshots, logs, screenshots, or documentation.
- Keep comments focused on why a non-obvious rule exists. Update public contracts and docs when they change.

## Agent workflow

1. Read this file, the current work order, backlog, `Codex/R1A_TASK_SPECS.md` for packages 1–29 or `Codex/R1B_R4_TASK_SPECS.md` for packages 30–56, `Docs/PROJECT_MASTER_PLAN.md`, `Docs/REFERENCE_CODE_STANDARD.md`, `Docs/SDLC_PLAYBOOK.md`, coordination protocol, and relevant source-specific pages.
2. Finish an active work order first. Then choose the next unblocked backlog item in dependency order, or define a small task grounded in the documented product plan. No fresh Codex assignment or review gate is needed to start it.
3. Make the smallest complete change in the proper existing path. Do not modify `Codex/` or change its architecture decisions.
4. Run focused checks appropriate to the selected task; avoid unrelated broad verification, installs, migrations, and network activity without a documented need and applicable authorization.
5. In each handoff, list changed paths, checks, limitations, and any architecture or product question. Record the next chosen task, then start it in the same active session when eligible; do not claim checks that were not run. If no task is eligible, record why each remaining path is blocked.
