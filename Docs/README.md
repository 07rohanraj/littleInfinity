# littleInfinity Documentation

## Start here

[Where we are](WHERE_WE_ARE.md) is the plain-language progress report. It explains what has been built, what is still an example, and what comes next.

[Recommended baseline for approval](APPROVAL_PROPOSAL.md) summarizes the proposed choices, assumptions, and approval scope. **Owner approval is pending; there is prototype code but no working personal-data application yet.**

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

## Project records

- [Data discovery: first five actions](DATA_DISCOVERY.md) — inventory status, sample selection, draft mappings, schema checks, and reconciliation gate.
- [Decision log](DECISIONS.md) — confirmed instructions and pending baseline approval.
- [Project exploration charter](PROJECT_CHARTER.md) — agreed goals and working rules.
- [Preparation plan](PRE_DATA_PLAN.md) — the original exploration sequence, now addressed by the approval package.
- [Original product and data specification](Digital_Self_Product_and_Data_Specification.docx) — planning baseline from 2026-11-26; some repository/status details are historical.

## Documentation practice

Record confirmed decisions separately from recommendations and assumptions. Link important choices to evidence, record what would trigger reconsideration, and update status after approval. Preserve historical context without presenting old proposals as current accepted decisions.

The documents in the design package are recommendations dated 2026-11-27, not measurements, test reports, or evidence of deployment.
