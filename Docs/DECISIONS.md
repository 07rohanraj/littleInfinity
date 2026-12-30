# Decision Log

This file records decisions that have been explicitly agreed for the project. Ideas under discussion belong in topic documents until selected.

## Confirmed

### 2026-12-30 — Monthly life chronicle and historical self-assessments

**Owner requirement:** In addition to the existing chronological record timeline, retain a monthly evidence-backed account of recorded activities, achievements, challenges, new experiences, changes and emotional context from available eligible data. Make longer-term patterns and individual periods explorable with the underlying evidence. Also support importing historical 16Personalities self-assessment results from multiple past years and viewing/comparing later retakes.

**Scope:** Product planning only. The [feature design and roadmap extensions](LIFE_CHRONICLE_AND_SELF_ASSESSMENT.md) specify proposed delivery slices, explicit uncertainty and distinction between self-report and inference, coverage, provenance and sensitive-data controls. The owner has not supplied any actual results or authorized live account access, specific retention fields, external AI processing, spending, or bulk historical inference. Implementation and those decisions remain subject to the existing gates.

### 2026-12-13 - Retire Codex and consolidate engineering under OpenCode

**Decision from Rohan:** Codex is retired as a separate agent. OpenCode owns engineering implementation, task selection, self-review, and agent notes under `opencode/`. Former Codex planning, work orders, reviews, and handoffs moved to `opencode/archive/` as historical context; they are not a separate queue or acceptance gate. Rohan remains the final authority on product, privacy, and release choices.

**Scope:** This changes the agent workflow only. It does not authorize real-data import, cloud processing, spending, public deployment, source-archive deletion, Git-history changes, or a broader retained-data category.

### 2026-12-09 — Generated interpretations are usable without per-item confirmation

**Decision from Rohan:** AI answers and interpretations may be used when shown; Rohan does not have to confirm each one first. If Rohan rejects an interpretation, the application must reconsider any saved insight, link, goal or other conclusion that depended on it. Preserve the difference between source evidence and generated interpretation, and show the latter's provenance and uncertainty. Rejection changes derived conclusions, not the original source record.

**Scope:** This settles the per-item confirmation question raised by EGM finding M3. It does not enable a cloud provider, approve a retained personal-data category, set a budget, or waive citation and privacy checks. The precise support-check and invalidation contracts remain design work before generated answers are released.

**Deletion preference expressed:** Rohan wants deletion to use little space and described two acceptable intents: keep only minimal information needed to know an item was deleted, or remove it fully when requested. The default deletion mode and recovery behavior are still open; see `Docs/FEATURE_ARCHITECTURE_HANDOFF.md` and the EGM review. This paragraph records a preference, not approval of a particular backup-erasure mechanism.

### 2026-12-03 — OpenCode may choose work and set up local development tools

**Decision from Rohan:** OpenCode may take work directly from Rohan, the project plans, or its own judgment. OpenCode does not wait for a separate agent assignment or acceptance. A blocked task does not make the entire project idle. (Codex was retired on 2026-12-13; see the entry above.)

**Development authority:** Ordinary local toolchain and dependency setup needed for the project is authorized, including compatible Python/Node/uv tools, lockfiles, and isolated synthetic database checks. Prefer user-scoped, reversible setup and follow platform approval requirements. OpenCode records what it changed and verified.

**Still separate choices:** This does not choose which real personal fields to retain, authorize a new `Data/` source, send personal content to external AI, spend money, delete source archives, publish/deploy externally, or change Git history. The confirmed PostgreSQL and source-neutral import choices remain in force.

### 2026-11-27 — Keep project documentation in `Docs/`

**Decision:** Store project documents in the repository’s `Docs/` folder and record confirmed decisions in this log.

**Reason:** Keep agreed project direction easy to find and carry forward as work continues.

### 2026-11-27 — Explore and assess feasibility before implementation

**Decision:** The current phase is for exploration, research, and feasibility assessment. We will decide product scope, project structure, technologies, data handling, and architecture based on explanations and evidence before committing to implementation.

**Reason:** This is a complex project with long-term maintenance and cost considerations; foundational choices should be considered before building.

### 2026-11-27 — Treat suggestions as proposals to evaluate

**Decision:** The owner’s technical suggestions are inputs, not final technical conclusions. We will surface and compare potentially better approaches, and use existing projects as references without copying them blindly.

**Reason:** Choose approaches that fit this project’s requirements, supported by research and explicit trade-offs.

### 2026-11-27 — Keep personal source data separate and investigate deletion behavior

**Decision:** Personal source data should live in a dedicated data area, separate from application code and documentation. The intended workflow should allow source files to be removed after processing while the project remains usable.

**Qualification:** What processing means, what derived personal data remains, and how complete deletion works are open design questions. Removing source files alone must not be assumed to erase personal information from indexes, caches, logs, backups, or model parameters.

**Reason:** Preserve clear separation and user control over personal data while verifying the real retention and deletion behavior of the chosen approach.

### 2026-11-27 — Evaluate semantic representations as one candidate

**Decision:** Explore semantic data approaches alongside credible alternatives; do not assume semantic representation is the final or best choice.

**Reason:** Compare accuracy, source traceability, update and deletion behavior, privacy, cost, complexity, and maintainability before selecting an approach.

### 2026-11-27 — Prepare a consolidated recommendation for owner approval

**Decision:** The owner delegated preparation of the remaining product, research, and technical recommendations as a complete proposal to review and approve.

**Reason:** Make the choices concrete and reviewable without requiring the owner to choose every technical detail in advance.

### 2026-11-27 — Preserve accumulated knowledge and support new data sources

**Requirement:** Moving or removing verified original imports must preserve previously acquired knowledge without requiring those sources to be imported again. Keep application code, temporary imports, and durable private knowledge separate.

**Requirement:** New data sources should integrate through source adapters and shared record types, with versioned extensions or additive migrations when necessary. Adding a source must preserve existing evidence, record identity, corrections, and review history.

**Implementation status:** These are confirmed product requirements. The retention implementation and technology baseline remain proposed; this clarification is not approval of the complete baseline or permission to delete files.

**Details:** See [the retention design](DATA_AND_RETENTION.md#clarified-requirements-durable-knowledge-and-new-sources) for incremental processing, index rebuilding, portability, and acceptance cases.

### 2026-12-03 — Use one architecture and SDLC blueprint for synthetic development

**Decision:** Under Rohan's delegated technical-lead direction, the engineering agent will use the modular-monolith boundaries and staged delivery gates in the [master plan](PROJECT_MASTER_PLAN.md), with the [SDLC playbook](SDLC_PLAYBOOK.md) for work specification, verification and review. The original Instagram task IDs remain, with explicit platform, security, worker, privacy, backup, second-source, insight and release packages added to the backlog.

**Qualification:** This is a technical implementation direction for planning and synthetic work. It does not settle Rohan's choices about retained personal fields, remote access, external AI, spending, real import, deployment or archive deletion; the broader proposal below remains pending on those points. Runtime versions and export mappings need validation before release.

**Reason:** A single dependency-ordered blueprint keeps code in its intended modules and exposes missing recovery/privacy work before a product is called complete.

### 2026-12-03 — PostgreSQL and source-neutral export intake

**Decision from Rohan:** Use PostgreSQL as the application's durable database. Offer one modular import experience: upload a supported export or select a read-only local folder, detect the source from its structure, then hand it to a separate source adapter. ZIP is the first upload container, not an Instagram-only feature. All adapters map into the same versioned canonical records and shared import pipeline; no source gets its own database.

**Architecture consequence:** Shared intake owns validation, private staging and adapter dispatch. Instagram, Google, Notion and later adapters own only their source layouts and candidate mappings. Uploading starts a preview, not an automatic vault import. Unrecognized or ambiguous formats require review. The [master plan](PROJECT_MASTER_PLAN.md), [stack map](ARCHITECTURE_AND_STACK.md) and [intake task](../opencode/archive/TASK_BACKLOG.md) carry the implementation contract.

**Scope:** This confirms the database family and modular import design. It does not authorize importing a real archive, retaining a new personal-data category, cloud processing, archive deletion or deployment. The exact database/package versions and upload limits still require compatibility and capacity checks.

### 2026-12-03 — Adopt external engineering patterns selectively

**Decision from Rohan's direction and the earlier technical comparison:** Use the [FastAPI Full Stack Template](https://github.com/fastapi/full-stack-fastapi-template) as the main code-structure and quality reference, and [HPI](https://github.com/karlicoss/HPI) as the source-adapter organization reference. The [reference code standard](REFERENCE_CODE_STANDARD.md) defines the adapted conventions and license path. Timelinize remains a product/import behavior reference only.

**Reason and boundary:** The FastAPI template closely matches our API, React/TypeScript, PostgreSQL, generated-client, testing and Compose needs. Its current Python 3.14, SQLModel, Bun and hosted-app choices do not match our selected Python 3.13, SQLAlchemy, npm and one-owner local privacy model. We will pin and inspect a revision at scaffold time, adapt only compatible patterns or files with required notices, and keep our domain/adapter/storage boundaries. This does not change the active Instagram preview work order or authorize installation or personal-data import.

## Pending approval

The [recommended baseline](APPROVAL_PROPOSAL.md) contains proposals P01–P13 and links to their rationale. Rohan has selected PostgreSQL as the database family and the source-neutral intake design above; the other owner-dependent choices remain open. Saving the design documents does not approve real-data import, cloud data sharing, spending, deployment, or archive deletion.

## Review amendments awaiting approval

The [design review](DESIGN_REVIEW.md) recommends R1a/R1b staging, corpus-analysis coverage, generated-evidence lineage, and backup retention that preserves a recovery copy across inactivity while handling scoped erasure separately. Supporting proposals were revised for consistency; these are recommendations, not newly accepted owner decisions.

## Remaining questions and checks

- Purpose of raw-file removal: storage, privacy, or repository separation.
- Device/access expectations: laptop-only versus phone/remote use while the laptop is off.
- Whether selected cloud processing is acceptable or all generative answers must be offline.

- Owner approval or amendments to the remaining recommended scope, runtime details, retention agreement, and operating defaults; PostgreSQL as the database family is decided.
- Actual export availability, formats, coverage, and volume.
- Target-machine capacity and installed dependency compatibility.
- Measured multilingual retrieval, evidence quality, latency, and resource use.
- Explicit source/category permissions and provider enablement before real-data processing.

Scope, source priority, canonical design, related projects, repository structure, and longevity now have concrete recommendations in the proposal; sample-dependent claims remain unverified.
