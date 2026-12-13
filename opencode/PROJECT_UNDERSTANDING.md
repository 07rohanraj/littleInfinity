# Project understanding (agent notes)

Consolidated from the repository documentation on 2026-11-29 and updated as the implementation moved. Authoritative text remains in `Docs/` and `AGENTS.md`; `opencode/archive/` preserves retired planning and handoffs. This file is a reading aid, not a new decision record.

## What littleInfinity is

A private, local-first personal intelligence application for evidence-backed self-discovery. It should let the owner ask questions about historical records and see the retained evidence behind every significant claim. "What supports this?" is as important as the answer itself.

The repository now contains the modular backend, React client, migrations, synthetic fixtures, and tests described in `Docs/` and documented in `opencode/README.md`; `Data/` remains private and gitignored.

Product principles: evidence before interpretation; event time vs recording time vs inference time kept separate; absence of records is not proof of absence of behavior; owner can inspect, correct, exclude, and delete; local-first processing; no settled claims about personality, mental health, values, or motivation from sparse activity.

## Features and staging

Eleven capabilities remain in the vision (IDs from the original specification and `Docs/PRODUCT_BLUEPRINT.md`):

| ID | Capability | Release |
| --- | --- | --- |
| F01 | Personal AI Chat | R1; generated answers only with an enabled provider |
| F02 | Knowledge Graph | R2 |
| F03 | Personal Timeline | R1 |
| F04 | Behavioral Patterns | R2 |
| F05 | Belief Evolution | R2 |
| F06 | Forgotten Memories | R1 text; selected media later |
| F07 | Interest Mapping | R1 basic; R2 richer |
| F08 | Goal Tracking | R3 |
| F09 | Decision Analysis | R3 |
| F10 | Personal Insights | R1 descriptive observations; R2 deeper |
| F11 | Digital Twin | R4, experimental and explicitly hypothetical |

First useful engineering slice: synthetic source → canonical record → evidence search → timeline. After the design review, R1 was split into **R1a** (two contrasting sources, import preview/reconciliation, retained evidence, exact plus basic semantic search, timeline, one narrow descriptive insight, correction/exclusion/deletion, backup/restore) and **R1b** (broader adapters, resurfacing, richer interests, optional cited chat). Later feature pages should appear only when implemented.

Standalone contradiction detection is excluded. No continuous device monitoring, autonomous impersonation, medical assessment, public multi-user hosting, or live account integrations.

## Delegated architecture baseline

From `AGENTS.md` and `Docs/ARCHITECTURE_AND_STACK.md`:

- One React 19 + TypeScript (Vite) client in `apps/web/`; one Python 3.13 + FastAPI backend package in `backend/src/littleinfinity/` with API and worker entry points sharing the same modules.
- PostgreSQL is the durable relational store; migrations in `backend/migrations/` via Alembic. Records, evidence, provenance, corrections, and derived data must stay traceable.
- API contracts are explicit, versioned, validated with Pydantic, and generate frontend types. No hand-maintained competing schemas.
- Source adapters are isolated under `ingestion/adapters/`; they map source formats into shared canonical records. Deterministic parsing, identity, time handling, policy, and numerical aggregation stay out of generative AI.
- Retrieval and analytics respect source, time, privacy, and permission constraints. A relevance sample is not a census. Generated claims cite permitted evidence and remain distinguishable from source evidence.
- AI providers are optional replaceable adapters. No model-generated SQL, shell commands, or unrestricted tool execution. Cloud generation stays disabled unless the owner explicitly enables it.
- Private runtime data, credentials, database, local models, imports, and backups stay outside the repository and out of Git.
- Modular monolith only: no microservices, graph database, separate vector service, Redis, or agent orchestration framework without a measured need and a recorded architecture update.
- Create directories only when the current task adds real files to them; no empty placeholder scaffolding for future features.

Proposed stack details (pins and compatibility still unverified): pgvector for meaning-based retrieval, `multilingual-e5-small` (384 dimensions, 512-token limit) via Sentence Transformers on CPU, SQLAlchemy 2.1 + psycopg 3, uv + uv.lock, Node 24 + npm lockfile, Docker Compose with API/worker/PostgreSQL, restic-encrypted backups, Ruff/pytest/TypeScript/Vitest/Playwright for the stated scopes. SQLite is a credible deferred alternative, not a bug to fix; no switch is proposed without evidence.

## Data lifecycle and storage boundary

- Git repository: code, documentation, synthetic fixtures. `Data/` is gitignored and holds personal exports.
- Logical areas for implementation: `LI_INBOX_DIR` (read-only imports, removable after verification), `LI_VAULT_DIR` (durable canonical records, retained evidence text, selected media, model files, redacted logs), `LI_BACKUP_DIR` (encrypted recovery snapshots), external secrets location.
- The app must reject inbox/vault/backup paths inside the repository, including symlink resolutions.
- The vault is **not** data-free: retained source text and structured records are personal information. Removing the inbox does not erase the vault; erasing the vault removes the personal knowledge.
- Summaries, chunks, and vectors are rebuildable derivatives of retained evidence; model weights are not a substitute for inspectable evidence.
- Stable record IDs, portable versioned exports, and migrations preserve continuity across reimports, new adapters, reinstalls, and schema upgrades. Reimport must be idempotent; repeated real events are not deduplicated away.
- New sources integrate through versioned adapters and additive migrations into shared types: source/account, import batch, evidence, event, entity, observation/measurement, assertion, relationship, retrieval chunk, insight/metric. Unknown formats go to review, not silent reinterpretation.
- Inbox cleanup only after field-level checks, working evidence links, media checks, and a verified restore. Importer never auto-deletes source files.
- Hide, exclude, correct, delete, and erase vault are distinct operations with different effects. Deletion must propagate through chunks, vectors, media, assertions, cached answers, insights, pending jobs, and a minimal deletion journal; backups need separate scoped cleanup. Keep the newest three verified recovery snapshots; age alone must not remove the last good copy.

## Retrieval, analysis, and AI boundary

- Apply source/date/author/privacy filters first, then lexical candidates and local query embeddings, combine with reciprocal rank fusion, deduplicate chunks, and compute counts with validated SQL. No model-generated SQL or tools.
- Separate evidence retrieval from corpus analysis: totals and trends use a declared eligible dataset with analyzed/eligible counts, coverage, exclusions, and method version. A top-k sample cannot establish a census.
- Keep source-origin evidence, owner corrections, generated claims, and quoted material distinguishable. Store dependency lineage; never treat a generated claim or its copies as independent corroboration. New evidence invalidates affected outputs while preserving review history.
- Offline lexical retrieval must work with no model and no provider. Cloud generation is disabled by default; enabling needs explicit opt-in, an external key, a budget, and allowed scopes. Proposed app-controlled cap is $5/month with an 80% warning; local search survives provider outages. The cap controls this app's requests only, not the provider's whole invoice.

## Decisions and state

Confirmed in `Docs/DECISIONS.md`: docs live in `Docs/`; exploration precedes implementation; owner suggestions are evaluated proposals; personal source data has a separate lifecycle with deletion behavior still to design; semantic representations are one candidate, not a settled requirement; a consolidated recommendation was prepared for approval; knowledge must survive import removal and new sources must integrate without redesign.

Awaiting owner approval: P01–P13 in `Docs/APPROVAL_PROPOSAL.md` (single owner local desktop app, R1 split, React/Python/PostgreSQL stack, one worker, local embeddings, evidence-backed memory without fine-tuning, removable inbox plus permanent vault, optional cloud adapter, $5/month proposal, reproducible release, reference projects, staged features).

Design review amendments awaiting approval: DR01–DR10 in `Docs/DESIGN_REVIEW.md`, notably field-level validation before archive deletion, R1a/R1b split, corpus-analysis separation, evidence lineage, backup retention by count instead of age, bounded job subsystem, and explicit offline-retrieval vs narrative-generation distinction.

Open owner questions: purpose of raw-file removal (storage, privacy, or repository separation); laptop-only vs phone/remote access while the laptop is off; whether any selected excerpts may go to a cloud AI provider or all generation must stay offline.

Empirical checks still pending: real export schemas/volume, target-machine memory and compatibility, multilingual retrieval quality, generated-answer quality, actual latency/resource use, and real monthly cost. Nothing in the docs is a benchmark, test report, or deployment evidence.

## Reading map

`Docs/README.md` is the index. Start with `APPROVAL_PROPOSAL.md`, then `DESIGN_REVIEW.md`, `PRODUCT_BLUEPRINT.md`, `DATA_AND_RETENTION.md`, `CONNECTING_SCATTERED_INFORMATION.md`, `ARCHITECTURE_AND_STACK.md`, `RESEARCH_AND_FEASIBILITY.md`, `DELIVERY_AND_RECOVERY.md`, `PROJECT_CHARTER.md`, `DECISIONS.md`, and `PRE_DATA_PLAN.md` (historical). The original specification is `Docs/Digital_Self_Product_and_Data_Specification.docx` (planning draft, 2026-11-26; some repository/status details are historical). It was observed at the repository root earlier in the 2026-11-29 session and in `Docs/` at the end of it; the move was not made by this agent.
