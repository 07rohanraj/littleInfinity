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

## Pending approval

The [recommended baseline](APPROVAL_PROPOSAL.md) contains proposed decisions P01–P13 and links to their rationale. They are **not yet accepted**. Saving the design documents does not approve implementation, cloud data sharing, spending, or archive deletion.

## Remaining questions and checks

- Owner approval or amendments to the recommended scope, stack, retention agreement, and operating defaults.
- Actual export availability, formats, coverage, and volume.
- Target-machine capacity and installed dependency compatibility.
- Measured multilingual retrieval, evidence quality, latency, and resource use.
- Explicit source/category permissions and provider enablement before real-data processing.

Scope, source priority, canonical design, related projects, repository structure, and longevity now have concrete recommendations in the proposal; sample-dependent claims remain unverified.
