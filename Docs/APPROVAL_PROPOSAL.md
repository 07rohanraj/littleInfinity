# littleInfinity: Proposed Baseline for Approval

Date: 2026-11-27  
Status: **Recommended; awaiting Rohan's approval.**  
Scope of the original 2026-11-27 proposal: documentation and research. Synthetic preview code and a technical execution blueprint were added later; see [current status](WHERE_WE_ARE.md) and [master plan](PROJECT_MASTER_PLAN.md). This proposal is not a report of an implemented personal-data application.

Codex has selected the technical architecture for synthetic development under Rohan's delegated technical-lead direction. This does not approve the remaining owner-dependent retention, access, spending, cloud, real-import or release choices in this proposal.
On 3 December 2026, Rohan explicitly selected PostgreSQL as the database family and a source-neutral export upload/folder intake with separate source adapters. P04's database family is therefore confirmed; its exact version and supporting library revisions remain subject to compatibility checks. Other owner-dependent choices remain open; see [decisions](DECISIONS.md).

## Review amendments

The [design review](DESIGN_REVIEW.md) recommends a narrower R1a/R1b delivery split, separate corpus-analysis and evidence-retrieval paths, explicit generated-evidence lineage, and a corrected backup policy. These amendments are incorporated below and in the supporting documents. Three owner questions about raw-data cleanup, device access, and cloud generation remain open; no baseline approval is recorded.

## Recommendation

Build a private, local personal intelligence application that preserves approved historical evidence, makes it searchable, and develops reviewable insights over time. Keep personal knowledge in an owned data store. Use replaceable AI models to retrieve and interpret that knowledge.

All eleven previously selected capabilities remain in the vision. Deliver them in stages so reliability, evidence, and deletion behavior are established before advanced interpretation and simulation.

## Decisions submitted for approval

| ID | Recommended choice | Why |
| --- | --- | --- |
| P01 | One owner; local desktop web application; manual historical imports first | Useful without a hosted service or continuous account integration |
| P02 | R1a: two contrasting sources, evidence search, timeline, one descriptive discovery, and data controls; R1b: broader imports, resurfacing, interests, and optional chat | Proves usefulness and retention before broadening the feature set |
| P03 | React 19 + TypeScript + Vite 8 frontend; Python 3.13 + FastAPI backend | A familiar frontend and one backend language for ingestion, analytics, and AI |
| P04 | PostgreSQL 18 + pgvector; SQLAlchemy 2.1 + Alembic | Records, relationships, lexical search, vectors, and transactions in one database |
| P05 | One separate Python worker sharing the backend package; PostgreSQL job table | Durable imports and enrichment without an additional broker service |
| P06 | Local multilingual-e5-small embeddings; hybrid keyword/semantic search; SQL for counts | Meaning-based retrieval without sending the archive to an embedding service |
| P07 | Evidence-backed retrieval and derived memory; no model fine-tuning in the baseline | Personal knowledge remains inspectable, correctable, portable, and deletable |
| P08 | Removable import inbox plus a permanent private vault outside Git | Source archives can be removed after verification while retained evidence remains usable |
| P09 | Cloud AI disabled initially; optional OpenAI Responses adapter using gpt-6-luna | Core data access survives an outage; one economical generation option can be enabled deliberately |
| P10 | Proposed app usage limit: $5/month if cloud AI is enabled; no automatic upgrade or bulk enrichment | Controls exposure to recurring expense; this is a limit proposal, not permission to spend |
| P11 | Docker Compose for a reproducible release; lockfiles, pinned images/models, migrations, encrypted backups | Makes restart and recovery after a long pause practical |
| P12 | Build our small core using established libraries; learn from Timelinize, HPI, Khoj, and Mem0 | Their useful ideas do not collectively remove our evidence, temporal-analysis, and retention requirements |
| P13 | Preserve all eleven features; release sequence R1 → R2 → R3 → R4 | Limits simultaneous complexity without discarding the broader vision |

Exact patch versions and image digests will be locked during the first installation and compatibility check. Major choices above are concrete recommendations; untested patch combinations are not represented as working.

## The important data agreement

“Delete the imports and keep the system useful” is achievable by retaining approved content and evidence in the vault. The vault will contain personal information, including text and structured records in the database, relationships, embeddings, and any selected media.

Removing the inbox does **not** erase the vault. Removing all retained personal information would also remove the system's personal knowledge. Storing information in model weights would not make that privacy problem disappear.

The recommended agreement is:
- Incoming archive files are temporary and removable after a verified import and restore check.
- Approved source text and relevant fields are retained in the vault so quotations, corrections, and reindexing still work.
- Only explicitly selected media are copied into the vault. Metadata alone cannot reproduce a deleted photograph.
- Fields we deliberately discard cannot later be reconstructed without another export or retained original.
- Full erasure is a separate operation covering records and their derivatives, with backup and provider-retention limits displayed.

This agreement is a design proposal requiring approval, not a reinterpretation silently imposed on the original requirement.

## Proposed defaults where the owner has not yet set a preference

| Area | Default for this proposal | Validation |
| --- | --- | --- |
| Hardware | CPU-first profile aimed at a Linux laptop with 8 GB RAM; GPU not required | Actual target machine and capacity must be checked before installation; this is not a benchmark |
| Network | Loopback access only; no public hosting or phone-over-LAN access initially | Remote access requires a separate deployment decision |
| Privacy | Local processing, no telemetry, cloud disabled | Source/category permissions still required before real ingestion |
| Spending | No required hosting/API subscription; optional $5 app-controlled monthly usage limit | Taxes, exchange costs, other API clients, hardware, and electricity are outside that app limit |
| Import priority | ChatGPT → Notion → Google Search/YouTube → Android usage → photo metadata | Work on the first available supported export if delivery order differs |
| Media | Metadata first; original image retention is opt-in | Check storage before copying media |
| Repository | Private; documentation and synthetic fixtures only; no new public license chosen | Publishing/licensing is outside this approval |
| Time display | Asia/Kolkata, configurable | Unknown source timezones stay unknown |

## What approval enables next

Rohan has separately authorized OpenCode to choose project tasks and perform ordinary local development setup and synthetic scaffold work. The broader product/privacy baseline below remains pending; its approval is not required for those development steps.

Approval accepts the baseline and allows creation of the local development scaffold, synthetic fixtures, migrations, and the first import/search/timeline slice. It does not authorize sending personal data to a cloud model, buying services, deploying publicly, or deleting archives.

The following remain empirical checks, with an explicit response if they fail: actual export mappings, volume, machine memory, multilingual retrieval quality, and model answer quality. Failing a check changes the affected adapter or configuration first; a change to a major decision is brought back with evidence.

## Supporting documents

- [Product blueprint and UX](PRODUCT_BLUEPRINT.md)
- [Data, provenance, and retention](DATA_AND_RETENTION.md)
- [Architecture, stack, and interfaces](ARCHITECTURE_AND_STACK.md)
- [Research, cost, and feasibility](RESEARCH_AND_FEASIBILITY.md)
- [Delivery gates and recovery](DELIVERY_AND_RECOVERY.md)

## Approval record

Owner approval: **Pending**  
Approved version/commit: Pending  
Exceptions or changes requested: None recorded yet

The baseline becomes accepted only after the owner approves it. Until then, the existing confirmed decisions remain authoritative.
