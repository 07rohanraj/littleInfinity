# littleInfinity Documentation

## Start here

[Where we are](WHERE_WE_ARE.md) is the plain-language progress report. It explains what has been built, what is still an example, and what comes next.

[Master product and architecture plan](PROJECT_MASTER_PLAN.md) is the build blueprint. [SDLC playbook](SDLC_PLAYBOOK.md) defines work-item, review, testing, security and release gates. These two documents connect the feature proposals to the execution queue.

[Completion roadmap](PROJECT_COMPLETION_ROADMAP.md) audits OpenCode's current delivery and lists the remaining project work in order, with a check for closing each package.

[Export value and ingestion plan](EXPORT_VALUE_AND_INGESTION_PLAN.md) inventories the available export families without copying personal content and proposes what each source could contribute, in priority order.

[Google Takeout extraction status](GOOGLE_TAKEOUT_EXTRACTION_STATUS.md) records the verified private capture, storage saved by removing exact duplicate unpacked folders, and the remaining checks before any original ZIP can be removed.

[Other export preservation](PERSONAL_EXPORT_CAPTURE_STATUS.md) records complete private captures of Notion, ChatGPT, Instagram and WhatsApp, including original attachments, source attribution and outstanding normalization work.

[Durable import contract](DURABLE_IMPORT_CONTRACT.md) defines how captures become PostgreSQL evidence and records, with identity/revision rules, source mappings, privacy transactions and implementation acceptance cases.

[Knowledge Engine proposal](KNOWLEDGE_ENGINE_DESIGN.md) defines classification, extraction, consolidation, temporal evolution, incremental processing and knowledge views within the existing PostgreSQL application, with research comparisons, inventory-based cost scenarios and acceptance gates.

[Architecture implementation handoff](../opencode/archive/ARCHITECTURE_IMPLEMENTATION_HANDOFF_2026-12-13.md) records the implemented retained-document path, worker corrections, canonical feature coverage and bounded OpenCode tasks.

[Notion document adapter design](NOTION_ADAPTER_DESIGN.md) turns one contrasting source candidate into a synthetic-first contract and acceptance plan without treating CSV rows as confirmed page duplicates.

[Feature architecture handoff](FEATURE_ARCHITECTURE_HANDOFF.md) expands all eleven capabilities into behavior, evidence, failure and acceptance guidance for OpenCode. It records the 9 December generated-interpretation choice and points to decisions still needed for real data. The [EGM architectural review](Reviews/2026-12-06-EGM/README.md) contains the eight open contract findings and proposed wording.

[Reference code standard](REFERENCE_CODE_STANDARD.md) identifies the external project patterns and coding conventions that implementers should adapt when the scaffold is built.

[Whole-project task list](../opencode/archive/TASK_BACKLOG.md) names the 56 known work packages from the current preview through the optional historical Twin, including dependencies and completion evidence. The archived [work order](../opencode/archive/WORK_ORDER.md) and backlog are historical planning context; current work is tracked in `opencode/HANDOFF.json` and `opencode/WORK_LOG.md`.
The [foundation and R1a task briefs](../opencode/archive/R1A_TASK_SPECS.md) expand the first 29 packages into implementation scope and review checks.
The [R1b–R4 task briefs](../opencode/archive/R1B_R4_TASK_SPECS.md) do the same for the remaining 27 packages, while marking source and AI decisions that must be checked when those releases become ready.

[Recommended baseline for approval](APPROVAL_PROPOSAL.md) summarizes proposed owner choices and assumptions. **The technical architecture is selected for synthetic development; privacy, access and real-use choices remain pending. There is prototype code but no working personal-data application yet.**

## Developer prototype

The [synthetic read demo](../scripts/demo_synthetic_read.py) is a developer prototype, not an implemented R1a product. It loads the checked-in synthetic fixture, prints exact-search hits with evidence excerpts, and shows timeline groups as JSON. Run `python scripts/demo_synthetic_read.py watercolor` from the repository root; optional filters are `--source`, `--date`, and `--author`.

## Design review

[Design review and proposed amendments](DESIGN_REVIEW.md) records identified gaps, corrections to the proposed backup policy, a narrower first release, and three questions that affect the final architecture.

## Design package

| Document | Contents |
| --- | --- |
| [Product blueprint](PRODUCT_BLUEPRINT.md) | All eleven features, release order, screens, interactions, and acceptance questions |
| [Data and retention](DATA_AND_RETENTION.md) | Source priorities, canonical records, provenance, removable imports, privacy, and deletion |
| [Connecting scattered information](CONNECTING_SCATTERED_INFORMATION.md) | How statements, searches, activity, and notes become evidence-backed answers |
| [Architecture and stack](ARCHITECTURE_AND_STACK.md) | Recommended technologies, module boundaries, repository layout, worker, and API contracts |
| [Research and feasibility](RESEARCH_AND_FEASIBILITY.md) | Existing-project comparison, official sources, costs, support windows, and remaining empirical checks |
| [Delivery and recovery](DELIVERY_AND_RECOVERY.md) | Build stages, verification gates, backups, restoration, and dependency replacement |
| [Master product and architecture plan](PROJECT_MASTER_PLAN.md) | System boundaries, durable data model, workflows, API, phased build and unresolved decisions |
| [SDLC playbook](SDLC_PLAYBOOK.md) | Roles, work-item lifecycle, definition of done, test strategy and release gates |
| [Reference code standard](REFERENCE_CODE_STANDARD.md) | Selected FastAPI/HPI references, repository mapping, code rules, reuse boundaries and scaffold instructions |

## Project records

- [Data discovery: first five actions](DATA_DISCOVERY.md) — inventory status, sample selection, draft mappings, schema checks, and reconciliation gate.
- [Decision log](DECISIONS.md) — confirmed instructions and pending baseline approval.
- [Project exploration charter](PROJECT_CHARTER.md) — agreed goals and working rules.
- [Preparation plan](PRE_DATA_PLAN.md) — the original exploration sequence, now addressed by the approval package.
- [Original product and data specification](Digital_Self_Product_and_Data_Specification.docx) — planning baseline from 2026-11-26; some repository/status details are historical.

## Documentation practice

Record confirmed decisions separately from recommendations and assumptions. Link important choices to evidence, record what would trigger reconsideration, and update status after approval. Preserve historical context without presenting old proposals as current accepted decisions.

The documents in the design package are recommendations dated 2026-11-27, not measurements, test reports, or evidence of deployment.
