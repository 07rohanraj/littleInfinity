# littleInfinity: Codex-owned agent instructions

**Owner:** Codex. Other agents are authorized to read this file and follow it. They must not edit anything in `opencode/archive/`.

## Standing collaboration instructions from Rohan

- Rohan is the client and sets product goals, preferences, and constraints. Codex contributes architecture, complex planning and review; OpenCode can execute, choose tasks and make routine implementation decisions independently. Codex is not an approval authority over OpenCode's day-to-day work.
- Assess usefulness, data quality, privacy, operating cost, resource needs, maintainability, and recovery before committing to a feature or dependency. State assumptions and validation gates; revise the plan when evidence warrants it.
- Check existing products, libraries, and established approaches before designing a major capability. Record what can be reused or learned, with source and license considerations. The existing starting comparison is in `Docs/RESEARCH_AND_FEASIBILITY.md`.
- Codex reads `opencode/README.md` and `opencode/WORK_LOG.md` at handoffs, reviews OpenCode's deliverables, resolves questions, and updates plans when needed. OpenCode owns its notes in `opencode/`; those notes report progress and do not override Codex instructions or project decisions.
- Use `opencode/archive/COORDINATION.md` for task IDs and the completion flag. The plans and work orders are recommendations OpenCode can use, not a queue that controls when it may work. OpenCode may act on Rohan's prompt or choose useful work itself; Codex reviews asynchronously and suggests corrections.
- During an active OpenCode session, move to another useful project task after each handoff. If one task hits a real obstacle, record it and choose a different implementation, research, fixture, documentation or prerequisite task. A `ready_for_review` or `blocked` flag is not a reason to sit idle. Stop only when work is genuinely exhausted, the session/tool limit is reached, or every remaining action would require a personal decision or unavailable external capability.
- OpenCode may define bounded tasks from `Docs/PROJECT_MASTER_PLAN.md`, revise its own execution order and make evidence-backed routine design choices. Record each choice and its checks in `opencode/WORK_LOG.md`; Codex's tasks do not limit that autonomy.

## Project direction

littleInfinity is a private, local-first personal information application. The repository is currently in the planning/scaffold stage. The modular monolith and repository layout in [`../Docs/ARCHITECTURE_AND_STACK.md`](../../Docs/ARCHITECTURE_AND_STACK.md) are the starting design. OpenCode can improve routine structure when evidence supports it and records the change in `Docs/`; it does not need Codex to edit this file first. Rohan's confirmed PostgreSQL and source-neutral import choices remain project requirements.

### Source-neutral design rule

Instagram is the first available sample, not the shape of the product. Future sources may include Notion, Google, WhatsApp and formats we have not seen. Keep intake, API, jobs, persistence, retrieval, privacy and UI contracts independent of any one provider's export layout or terminology. A ZIP or folder is an input container; a source is identified from its contents. Put format detection and field mapping behind a source adapter in `ingestion/adapters/`; adapters produce versioned, validated canonical candidates for the shared pipeline. Do not add an Instagram-only database, upload route, job flow or retrieval path.

The shared model must represent different kinds of information without forcing every item into an Instagram-style message, post or event. Preserve source provenance and source-specific details through validated extensions when needed. Add a common field only when its meaning is useful across sources; otherwise keep the detail in the adapter or a namespaced extension. Before changing a shared schema or service, check how at least one contrasting synthetic source (for example a document or measurement) would use it. Record the result and update the contract and tests when the change is implemented. This is a design check, not a requirement to build every future adapter now.

### Architecture and quality rule

Follow the responsibility map below and the detailed boundaries in [`../Docs/ARCHITECTURE_AND_STACK.md`](../../Docs/ARCHITECTURE_AND_STACK.md). Keep HTTP handling, domain rules, source parsing, orchestration, persistence and UI in their respective modules. Dependencies should flow toward shared contracts and domain rules; shared modules must not import an Instagram adapter or know source JSON paths. Avoid duplicate representations and catch-all helper modules. Split a module when it has distinct responsibilities, and add folders only when real code needs them.

For each feature, identify its owning module, input/output contract, validation, failure behavior, provenance/privacy implications and focused verification before implementation. Update the relevant contract, migration and documentation when behavior changes. Use the conventions in [`../Docs/REFERENCE_CODE_STANDARD.md`](../../Docs/REFERENCE_CODE_STANDARD.md) and the quality gates in [`../Docs/SDLC_PLAYBOOK.md`](../../Docs/SDLC_PLAYBOOK.md); apply them proportionately to the task rather than treating them as permission gates. If a proposed feature cannot fit these boundaries cleanly, document the evidence and adjust the design deliberately before spreading source-specific behavior through shared code.

The product proposal and some operational choices in `Docs/APPROVAL_PROPOSAL.md` remain proposals. This instruction delegates architecture decisions; it does not grant permission to send personal data to a provider, incur spending, expose the app to a network, or delete source archives. Rohan has authorized Codex to inspect the named Instagram export locally for import design. Future agent tasks require their own explicit source scope. Use synthetic fixtures in Git. Ask Rohan when a task depends on an unresolved product choice.
- Any agent assigned Instagram adapter work must read `opencode/archive/INSTAGRAM_IMPORT_PLAN.md` before changing source mappings or retained evidence rules.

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

- Follow the project's selected tools: Python 3.13, `uv` and committed `uv.lock`; Ruff; pytest for meaningful checks; React/TypeScript with npm lockfile; TypeScript strict mode; Vitest and Playwright for their stated scopes. Rohan authorizes ordinary local development setup and dependency installation to make the scaffold runnable. Check compatible versions and pin them; use user/workspace-scoped installs where practical and follow platform approval requirements.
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

1. Read this file, the current work order, backlog, `opencode/archive/R1A_TASK_SPECS.md` for packages 1–29 or `opencode/archive/R1B_R4_TASK_SPECS.md` for packages 30–56, `Docs/PROJECT_MASTER_PLAN.md`, `Docs/REFERENCE_CODE_STANDARD.md`, `Docs/SDLC_PLAYBOOK.md`, coordination protocol, and relevant source-specific pages.
2. Follow Rohan's current prompt. Otherwise choose the next useful backlog, correction, prerequisite or self-defined task; dependency order is guidance for technical safety, not a requirement for Codex assignment or review.
3. Make a complete, focused change in the proper path. Do not edit `opencode/archive/`, but make and document routine design improvements elsewhere when justified.
4. Run focused checks and ordinary local setup needed for the selected task. Do not treat a missing runtime as a permanent blocker when a project-scoped install can solve it; respect actual sandbox/tool limits.
5. In each handoff, list changed paths, checks, limitations, and any architecture or product question. Record and start another useful task during the same active session; do not claim checks that were not run. If a task needs Rohan's personal choice, continue independent work and describe the choice when it becomes necessary.
