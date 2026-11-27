# Decision Log

This file records decisions that have been explicitly agreed for the project. Ideas under discussion belong in topic documents until selected.

## Confirmed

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

## Pending approval

The [recommended baseline](APPROVAL_PROPOSAL.md) contains proposed decisions P01–P13 and links to their rationale. They are **not yet accepted**. Saving the design documents does not approve implementation, cloud data sharing, spending, or archive deletion.

## Review amendments awaiting approval

The [design review](DESIGN_REVIEW.md) recommends R1a/R1b staging, corpus-analysis coverage, generated-evidence lineage, and backup retention that preserves a recovery copy across inactivity while handling scoped erasure separately. Supporting proposals were revised for consistency; these are recommendations, not newly accepted owner decisions.

## Remaining questions and checks

- Purpose of raw-file removal: storage, privacy, or repository separation.
- Device/access expectations: laptop-only versus phone/remote use while the laptop is off.
- Whether selected cloud processing is acceptable or all generative answers must be offline.

- Owner approval or amendments to the recommended scope, stack, retention agreement, and operating defaults.
- Actual export availability, formats, coverage, and volume.
- Target-machine capacity and installed dependency compatibility.
- Measured multilingual retrieval, evidence quality, latency, and resource use.
- Explicit source/category permissions and provider enablement before real-data processing.

Scope, source priority, canonical design, related projects, repository structure, and longevity now have concrete recommendations in the proposal; sample-dependent claims remain unverified.
