# R1a implementation brief

Date: 2026-11-29  
Status: Historical decision-ready brief. Not approved product scope, not a report of measured behavior. No code was written for this brief. Later instructions allow OpenCode to select work and perform ordinary local setup without a separate agent order; older assignment/installation gates in this brief are superseded.

This brief builds on the blocker inventory in [R1A_READINESS_REVIEW.md](R1A_READINESS_REVIEW.md) (MD1–MD11, C1–C5); it does not repeat that inventory. R1a is proposed in [DESIGN_REVIEW.md#L27](DESIGN_REVIEW.md#L27), [APPROVAL_PROPOSAL.md#L22](APPROVAL_PROPOSAL.md#L22), and [PRODUCT_BLUEPRINT.md#L32](PRODUCT_BLUEPRINT.md#L32). Architecture is delegated in [opencode/archive/AGENT.md#L15](../opencode/archive/AGENT.md#L15) and [ARCHITECTURE_AND_STACK.md](ARCHITECTURE_AND_STACK.md).

## 1. User value and first journey

**Concrete task (illustrative, not a claim about the owner):** “What did I record about watercolor, and where is each item recorded?” using two synthetic sources — a conversation/note export and an activity/measurement snapshot — with cloud AI disabled.

1. **Preview:** owner selects two local synthetic exports. The app lists detected files, categories, date coverage, and an import preview; nothing is ingested yet.
2. **Import:** owner approves allowed categories and fields. The worker imports into the vault and reports `enumerated = newly imported + matched/updated + intentionally skipped + failed` ([DATA_AND_RETENTION.md#L147](DATA_AND_RETENTION.md#L147)).
3. **Search:** owner searches an exact phrase with source/date filters. Results are retained excerpts with source, author/role, time precision, and evidence IDs; no generated narrative is required.
4. **Inspect:** the evidence drawer shows exact retained text, speaker role, source category, time precision, parser version, and a stable record ID. Disconnecting the inbox does not remove the result ([PRODUCT_BLUEPRINT.md#L63](PRODUCT_BLUEPRINT.md#L63), [DATA_AND_RETENTION.md#L53](DATA_AND_RETENTION.md#L53)).
5. **Timeline:** records appear in day/month/year groups with source badges, plus an unknown-date bucket and visible coverage indicator. Missing periods are not rendered as zero activity.
6. **One narrow insight:** a card states “records matching the configured topic by month, split by source,” with denominator, analyzed/eligible counts, method version, exclusions, and supporting records. It does not claim motivation or cause ([DESIGN_REVIEW.md#L33](DESIGN_REVIEW.md#L33)).
7. **Control and recover:** owner can exclude a source, correct an interpretation, delete a record, preview affected derivatives, and verify a backup/restore in an isolated vault.

Useful offline because exact retrieval, deterministic counts, attribution, and coverage do not depend on a provider. With generation disabled the app says so explicitly and never presents a templated result as a reasoned answer ([PRODUCT_BLUEPRINT.md#L73](PRODUCT_BLUEPRINT.md#L73), [CONNECTING_SCATTERED_INFORMATION.md#L51](CONNECTING_SCATTERED_INFORMATION.md#L51)).

## 2. Feature mechanics

| Capability | Input | Processing | Visible output | Failure / empty behavior | R1a vs R1b |
| --- | --- | --- | --- | --- | --- |
| Import preview / reconciliation | Synthetic export parts, allowed categories | Local detect → preview → stream records → reconcile counts; no model call | File/record counts, coverage, skipped/failed items, parser version | Unreadable files listed separately; partial batches stay partial; no cleanup eligibility | R1a: two contrasting adapters. R1b: broader adapters |
| Retained evidence | Approved source text/fields | Copy into vault with stable IDs, evidence refs, provenance, privacy flags; exclude disallowed fields | Evidence drawer with exact text, speaker role, time precision, source, parser version | Discarded fields reported as not retained; no reconstruction from vectors or summaries | R1a: text. R1b/R later: selected media |
| Exact search | Query + source/date/author/privacy filters | Deterministic lexical candidates, policy filter, dedupe, rank | Ranked excerpts with evidence links and coverage; semantic status shown separately | “No evidence in scope”; never an invented answer; keyword search works if model absent | R1a: exact plus basic semantic. R1b: richer ranking |
| Timeline | Canonical events and observations | Group by declared precision; keep unknown dates separate; show coverage | Groups, source badges, unknown-date bucket, filter controls | Date-only stays local date; unknown zone stays unknown; no fabricated midnight | R1a: two sources. R1b: more sources |
| One narrow descriptive insight | Declared eligible dataset and configured topic rule | Deterministic SQL count by month/source; record analyzed/eligible counts, exclusions, method version | Reviewable card with denominator, examples, alternatives, review state | Insufficient data → “insufficient evidence,” not zero; rejected insight is not regenerated | R1a: one deterministic metric. R1b: richer and interpretive |
| Correction / exclusion / deletion | Record or claim + action | Preview affected derivatives; invalidate caches/insights; cancel jobs; append opaque deletion journal | Scope preview, confirmation, retention implications | Recovery-vs-erasure conflict surfaced; no silent deletion or silent rewrite of quoted evidence | R1a: all three. R1b: extends to more source scopes |
| Backup / restore | Consistent logical dump, manifest, selected files | Encrypt with restic; verify snapshot; restore to isolated vault; replay deletion journal | Verified snapshot list and restore comparison | Stale backup flagged; restore quarantined if journal missing/stale; no cleanup offered | R1a: synthetic-vault proof. R1b: broader scope |

**Common display rules:** every result and card exposes source attribution, author/role, time precision (or unknown), declared scope with analyzed/eligible counts, and links to retained evidence. Source archive paths are historical metadata only. Assertions, measurements, owner statements, and interpretations are visually and structurally distinct ([CONNECTING_SCATTERED_INFORMATION.md#L16](CONNECTING_SCATTERED_INFORMATION.md#L16), [ARCHITECTURE_AND_STACK.md#L75](ARCHITECTURE_AND_STACK.md#L75)).

## 3. Vertical slices and gates

| Slice | Code areas from delegated map | Deliverable | Acceptance evidence | Proof type |
| --- | --- | --- | --- | --- |
| S0 — canonical contract | `backend/src/littleinfinity/domain/`, `contracts/`, `tests/fixtures/synthetic/` | Versioned record/evidence envelope, time-precision helpers, one synthetic fixture | Fixture validates; event vs recorded vs import time separate; unknown zone stays unknown; no real content | Synthetic |
| S1 — visible read path | `backend/src/littleinfinity/storage/`, `retrieval/`, `api/`, `apps/web/`, `backend/migrations/` | Persist synthetic records; lexical search; timeline; evidence drawer | Exact phrase returns expected record; evidence resolves with inbox disconnected; unknown-date bucket; filters applied | Synthetic |
| S1b — semantic sub-slice | `retrieval/`, `jobs/`, `backend/src/littleinfinity/domain/` | Pinned local embeddings over retained text; exact vector query; keyword fallback; visible status | Reference queries retrieve expected evidence; semantic status distinct from import status; fallback works without model | Synthetic; quality unproven |
| S2 — two adapters | `ingestion/adapters/`, `ingestion/pipeline/`, `jobs/`, `api/` | Synthetic conversation/note adapter + activity/measurement adapter; preview and reconciliation report | Reconciliation identity holds; reimport adds no duplicate event; genuinely repeated events survive; unreadable item visible | Synthetic |
| S3 — insight and controls | `intelligence/`, `privacy/`, `api/`, `apps/web/` | One deterministic topic-by-month metric; hide/exclude/correct/delete with scope preview and journal | Denominator and method shown; excluded content absent from search/timeline/insight; rejected insight stays rejected | Synthetic |
| S4 — backup/restore | `scripts/`, `deploy/`, `storage/` | Encrypted backup of synthetic vault; restore to isolated vault; journal replay | Counts/checksums match; restore works; no cleanup offered | Synthetic |

**Real-export validation is a separate gate, not part of the synthetic proof:** inspect small owner-approved samples, check field-level coverage, attribution and timestamps, implement/version real adapters, measure device memory/disk/latency and retrieval quality, then validate backup/restore against a populated vault ([DELIVERY_AND_RECOVERY.md#L19](DELIVERY_AND_RECOVERY.md#L19), [DESIGN_REVIEW.md#L41](DESIGN_REVIEW.md#L41), [APPROVAL_PROPOSAL.md#L69](APPROVAL_PROPOSAL.md#L69)). Arrival of real exports does not bypass these checks ([DELIVERY_AND_RECOVERY.md#L26](DELIVERY_AND_RECOVERY.md#L26)).

## 4. Feasibility and dependencies

| Category | Content |
| --- | --- |
| **Confirmed choices** | Docs in `Docs/`; explore before implementing; owner suggestions evaluated; source data separated with deletion behavior still open; semantic representation is a candidate, not a settled requirement; knowledge must survive import removal and accept new adapters ([DECISIONS.md#L5](DECISIONS.md#L5), [DECISIONS.md#L45](DECISIONS.md#L45)). |
| **Delegated technical direction** | React/TypeScript client, Python/FastAPI backend package, PostgreSQL, modular monolith, isolated adapters, scoped retrieval/analytics, provider disabled, no model-generated SQL/tools ([opencode/archive/AGENT.md#L19](../opencode/archive/AGENT.md#L19)). |
| **Assumptions, not measurements** | 8 GB CPU-first laptop, loopback-only, PostgreSQL/pgvector fit, `multilingual-e5-small` quality for Hindi/English mixing, version compatibility, 100k-chunk latency targets, and v1 retained-field coverage ([APPROVAL_PROPOSAL.md#L52](APPROVAL_PROPOSAL.md#L52), [RESEARCH_AND_FEASIBILITY.md#L37](RESEARCH_AND_FEASIBILITY.md#L37), [DELIVERY_AND_RECOVERY.md#L59](DELIVERY_AND_RECOVERY.md#L59)). No measurement has been run. |
| **Owner decisions** | MD1–MD10 in the [readiness review](R1A_READINESS_REVIEW.md#L14): baseline approval, three open questions, data agreement, R1a sources/permissions, insight rule, evaluation targets, hardware, install authorization, backup target/secret custody/conflict rule, login bootstrap. MD11 needs owner confirmation. |

Per-slice dependencies: S0 needs the retained-field agreement (MD8); S1 needs version pins and the persistence decision (MD7, MD11); S1b needs model pinning and measured multilingual retrieval (MD6, MD7); S2 needs named sources and field-level sample coverage (MD3); S3 needs the exact insight rule and evaluation targets (MD4, MD5); S4 needs backup target, recovery-secret custody, and restore scope (MD9). Real parser coverage and resource profile cannot be validated before small approved samples and target-device checks exist.

## 5. Existing solutions

This section uses only the verified scope, fit assessment, and license metadata already recorded in [RESEARCH_AND_FEASIBILITY.md#L12](RESEARCH_AND_FEASIBILITY.md#L12); it makes no new claim about current capabilities and proposes no code reuse.

| Project | Design idea to adopt | Gap for littleInfinity | License implication |
| --- | --- | --- | --- |
| Timelinize | Importer boundaries plus unified timeline and portable stored data | Does not establish our removable-import promise, evidence lineage, or review flow; keep originals during unstable development | AGPL-3.0; learn from documentation, do not copy code into the core without compliance review |
| HPI | Typed Python adapters that hide parser details and keep source-specific errors visible | Not our UI, canonical record, insight, or review system | MIT; individual parser reuse would need format/license regression checks and attribution; no code copied so far |
| Khoj | Self-hostable search/chat interaction and explicit local/online model boundary | Does not establish event semantics, import reconciliation, or source-removal guarantees | AGPL-3.0; do not fork its full application as the starting architecture |
| Mem0 | Memory extraction/update ideas and attention to what changes over time | Extracted memories cannot be our sole evidence; deletions must be observable and exact history retained | Apache-2.0; isolated reuse would require NOTICE/attribution; do not add the framework by default |

## 6. Recommended immediate coding task

**S0 — canonical record contract and synthetic fixture only.** This is bounded and does not depend on MD7, MD11, backup, network, or personal data. If the owner prefers the API/client shell first, that is MD11's call; this task is the safer default because it defines the contract every later slice needs.

Exact paths:

- `backend/src/littleinfinity/domain/__init__.py`, `backend/src/littleinfinity/domain/records.py`, `backend/src/littleinfinity/domain/time.py` — stdlib dataclasses/enums; no framework dependency pending install authorization.
- `contracts/examples/canonical_record_v1.json` — one synthetic example following [DATA_AND_RETENTION.md#L98](DATA_AND_RETENTION.md#L98).
- `tests/fixtures/synthetic/minimal_note.json`, `tests/unit/test_canonical_records.py` — synthetic-only fixture and checks.

Expected behavior: load the fixture into typed structures; keep record/evidence/source IDs; keep occurred, recorded, and imported times separate; preserve date-only and unknown-timezone cases; carry privacy flags and parser/version provenance; reject a record with no evidence reference. No database, API, UI, worker, provider, real file path, or network access.

Meaningful checks (run only when the work order requests them): fixture round-trip; date-only record has no fabricated midnight; unknown offset stays unknown; assistant-authored message is not attributed to `self`; missing evidence ID is rejected; repository contains no real personal content. Do not claim idempotency, deletion propagation, retrieval quality, or backup here — those belong to later slices.

## 7. Open questions

Defaults below apply only to reversible scaffolding; they are not approval of product decisions.

| Question | Recommended default for now | Consequence |
| --- | --- | --- |
| MD1 baseline approval: accept or amend P01–P13 and DR01–DR10? | None; no default | No scaffold or import work beyond contract design until recorded approval |
| MD2 raw-file removal purpose; laptop-only vs remote; cloud opt-in vs offline only | Treat cleanup as code separation for planning, loopback/laptop-only, provider disabled | Retention, deployment, and generation choices may change before real data; no cleanup or cloud call now |
| MD8 which fields are retained, media opt-in, erasure scope | Retain approved text/provenance, no media | A later need for a discarded field or image requires another export; must be surfaced, not silently assumed |
| MD3 two R1a sources and permissions | Two synthetic stand-ins: conversation/note + activity/measurement | Real adapters and categories remain unvalidated and unapproved |
| MD4 exact descriptive insight rule | Configured topic-phrase matches per month, source breakdown, analyzed/eligible counts | No causal or motivational claim; rule change requires method version bump |
| MD9 backup target, secret custody, conflict rule | No cleanup; preserve newest three verified snapshots once implemented | Deletion cleanup and recovery-versus-erasure conflicts stay unresolved |
| MD10 login bootstrap/recovery | Defer authentication until a later slice; loopback only | Not suitable for any networked deployment; lost-passphrase behavior still undecided |
| MD7 install and pin authorization | No installs; stdlib-only contract task | Lockfiles, model files, and image digests remain unpinned |
| MD11 DB/worker in first slice | Defer both; health view can report `database not configured` | Differs from stage 1 wording in [DELIVERY_AND_RECOVERY.md#L17](DELIVERY_AND_RECOVERY.md#L17); the owner must confirm |
| MD5 evaluation targets | Synthetic checks only; 90% top-10 target not claimed | Semantic quality remains unmeasured until a reference sample is approved |

## Handoff

Changed path: `Docs/R1A_IMPLEMENTATION_BRIEF.md`. Checked: all documents named in the work order, plus `opencode/WORK_LOG.md`. Not run: tests, builds, installs, migrations, benchmarks. No `opencode/archive/` edit, no `Data/` inspection, no real content copied, no implementation started. Unresolved: MD1–MD11 above; owner decision on MD11 is required.
