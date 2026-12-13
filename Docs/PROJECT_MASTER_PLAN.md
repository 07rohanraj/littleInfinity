# littleInfinity master product and architecture plan

**Prepared:** 3 December 2026  
**Status:** Technical blueprint for staged implementation. Product/privacy choices listed in section 13 remain Rohan's decisions. This is a plan, not evidence that the application or its security has been implemented.

## 1. Purpose and source of truth

littleInfinity is a private, local-first application that turns selected personal exports into durable, searchable, attributable evidence. It should help Rohan find records, see what changed over time, and inspect support for any interpretation. It must keep working after an approved source archive is disconnected. An archive is an input; a retained vault is the product's memory. An AI model is optional and never the source of truth.

This document proposes **system boundaries, delivery order, and acceptance gates**. [Product blueprint](PRODUCT_BLUEPRINT.md) defines the eleven feature intentions and screen journeys; [data and retention](DATA_AND_RETENTION.md) defines evidence, identity, and deletion semantics; [architecture and stack](ARCHITECTURE_AND_STACK.md) gives the selected technical baseline; [Instagram import plan](../opencode/archive/INSTAGRAM_IMPORT_PLAN.md) documents that source's mapping; the [SDLC playbook](SDLC_PLAYBOOK.md) describes delivery quality. If two documents disagree, preserve data, record the conflict, and make an evidence-backed correction in the relevant design document. Archived [suggestions](../opencode/archive/WORK_ORDER.md) and [backlog](../opencode/archive/TASK_BACKLOG.md) remain available as historical planning context but do not control when work may proceed.
The [reference code standard](REFERENCE_CODE_STANDARD.md) names the external full-stack and importer patterns to adapt during scaffold work; it does not change the architecture or work-order priority.

**Design principle:** freeze responsibilities and evidence rules early; version source mappings, interfaces, models, and migrations as new evidence appears. No plan can guarantee that an uninspected export, dependency, or future model will never require change.

## 2. Product scope and release definitions

| Milestone | User-visible outcome | Required evidence to call it done |
| --- | --- | --- |
| Instagram pilot | Read-only preview, then approved local import; saved posts, collections, liked/saved overlap, exact caption search, source links | Correct source attribution, complete selected-file/row reconciliation, retained evidence after inbox disconnect, verified backup; no claim of a full account history |
| R1a | Two contrasting sources, exact evidence search, timeline, one narrow descriptive discovery, import/data controls | Cross-source provenance, unknown-date handling, owner/other-speaker separation, correction/exclusion/deletion, isolated restore, measured resource use |
| R1b | More sources, resurfacing, richer interests, optional cited generated answers | Reference-query and citation review, scope/coverage reporting, explicit provider enablement and cost control |
| R2 | Typed graph, patterns, belief-change review, richer insights | Links and aggregate claims trace to independent allowed inputs; corrections and coverage changes invalidate derivatives |
| R3 | Goal and decision review | Candidate intentions and reasons are distinct from confirmed outcomes; owner edits take precedence |
| R4 | Experimental historical Twin | Date cutoff, bounded evidence, hypothetical label, no autonomous action or claim of faithful replication |

The Instagram pilot is a useful intermediate product, not R1a. The existing HTML preview is a design reference with synthetic content, not a connected release. A feature remains absent from navigation until its backend, privacy behavior, empty/error states, and critical flow have passed acceptance.

## 3. Quality attributes and operating assumptions

- **Privacy:** one owner, local processing and loopback access by default; no telemetry, cloud generation, public hosting, or real-data upload by default. Third-party messages have separate permissions. Every returned excerpt is filtered against current policy.
- **Correctness:** source counts, date precision, authorship, event identity, and provenance are explicit. Missing source periods are unknown, not zero. An `eligible` preview row is not a persisted record or verified import.
- **Resilience:** imports are resumable and idempotent; the original archive is never modified; a backed-up vault can be restored in isolation. Read-only search works when optional models or providers are unavailable.
- **Portability:** versioned data export, schema migrations, locked dependencies, recoverable backups, and replaceable source/model adapters. A future source should add an adapter rather than a second application.
- **Performance:** target CPU-first use on an assumed 8 GB Linux laptop, to be measured on the actual machine. Initial release targets from [delivery and recovery](DELIVERY_AND_RECOVERY.md): p95 exact search under 1 second and semantic search under 3 seconds at a declared 100,000-chunk test scale, with imports paused. Targets are acceptance goals, not present benchmarks.
- **Accessibility:** keyboard, screen-reader names, contrast, focus, and responsive evidence panels should be checked against [WCAG 2.2](https://www.w3.org/TR/WCAG22/) for implemented UI flows.

## 4. System context and component ownership

```mermaid
flowchart LR
    U["Owner supplies supported export in local web app"] --> T["Shared source-neutral intake"]
    I["Read-only import inbox"] --> T
    T --> R["Source detection and adapter dispatch"]
    R --> P["Source adapter and preview"]
    P --> V["Verifier and import plan"]
    V --> W["Python worker: bounded jobs"]
    W --> D["PostgreSQL private vault"]
    W --> F["Approved retained media files"]
    D --> A["Python API: policy, retrieval, controls"]
    F --> A
    A --> U["React web client on loopback"]
    D --> B["Coordinated encrypted backup"]
    F --> B
    A -. "explicit opt-in only" .-> G["Optional generation provider"]
```

Use one modular monolith: `backend/src/littleinfinity/` contains domain rules, ingestion adapters/pipeline, storage, retrieval, privacy, jobs, intelligence, and API; `apps/web/` contains one React/TypeScript client; `backend/migrations/` contains Alembic migrations; `contracts/` contains generated schemas/examples. The API and worker are separate processes using the same package and database. Do not add a graph database, Redis, a separate vector store, or a general agent framework without a measured need and an architecture decision.

| Component | Owns | Must not do |
| --- | --- | --- |
| Shared intake/dispatcher | Accept a supported export upload or selected read-only folder, stage uploads privately, validate container structure, identify supported source and choose its adapter | Parse Instagram/Google/Notion fields, trust a filename or client-selected source, persist evidence as an import side effect |
| Source adapter | Detect format; enumerate safely; parse source-specific fields; emit versioned source candidates, redacted diagnostics | Write vault records, confirm identity, invent missing dates, execute embedded content |
| Canonical domain | Typed event/entity/observation/assertion/evidence contracts; time, role, identity, policy invariants | Depend on FastAPI, SQLAlchemy, a specific export shape, or an AI provider |
| Ingestion pipeline | Verify preview, apply allowed scope, reconcile, transform, stage and persist in bounded units | Treat a preview marker as import success; silently skip unreadable files |
| Storage | Transactions, unique constraints, provenance, retained evidence, media references, migration state | Use the import inbox as the only evidence location |
| Worker/jobs | Leases, checkpoints, retry/backoff, cancellation, indexing and backup jobs | Run long imports inside an HTTP request or untracked `BackgroundTasks` |
| Retrieval/analysis | Exact and optional semantic candidates; deterministic aggregates over declared eligible corpus | Use top search hits as a census or bypass role/privacy filters |
| API | Validate input/output; enforce session, policy and versioned contracts; redact errors | Expose private paths, raw logs, unrestricted SQL or provider payloads |
| Web client | Review choices, progress, search, timeline, evidence, corrections and status | Keep private responses in localStorage or imply synthetic previews are real |
| Intelligence adapters | Optional embeddings/generation with model revision, bounded evidence and citations | Reclassify source evidence as owner belief or invoke tools/SQL proposed by a model |

[FastAPI's guidance](https://fastapi.tiangolo.com/tutorial/background-tasks/) distinguishes small in-process tasks from heavy work; a durable local worker is justified by import and recovery requirements. [PostgreSQL documents `SKIP LOCKED`](https://www.postgresql.org/docs/18/sql-select.html) for queue-like tables, but it does not implement leases or idempotency for us.

## 5. Durable data model

The first migrations should create only fields needed for the pilot and R1a. Add later feature tables through explicit migrations. All personal content stays in the private vault outside Git. IDs are internal opaque IDs; source selectors and checksums preserve provenance; display names are aliases, not stable identities.

| Group | Records and essential fields | Invariant |
| --- | --- | --- |
| Source | `source_account`, `actor_alias`, source/category permissions | Alias review state is explicit; name equality alone never confirms owner |
| Import | `import_batch`, `import_file`, preview generation/checksum, parser/policy versions, counts, status | A file with unknown row count is not zero; partial batches cannot be marked verified |
| Evidence | `source_record`, `evidence` with source selector, file checksum, original and normalized approved text, transform version, text role, privacy scope | Every displayed quote resolves to retained evidence even if inbox is absent |
| History | `event`, `entity`, `event_entity`, `observation` with source link, actor, raw time/unit, normalized time or unknown, precision | Like and save are separate events; repeated real occurrences survive deduplication; snapshots are not fabricated actions |
| Collections/media | `saved_collection`, `collection_member`, `media_ref`, optional hash-addressed retained file | Membership time is not inferred from collection update time; a source URI alone is not retained media |
| Review/control | `correction`, `exclusion_policy`, `deletion_journal`, `derived_dependency` | Source evidence is not silently rewritten; deleted/excluded input cannot return through a derived object or restore |
| Operations | `job`, `backup_snapshot`, schema/version manifest, optional embedding set | Checkpoint follows committed effects; backup is verified by restore; vectors carry model/chunker revision |

Canonical source records require a schema version; source/account and batch IDs; stable or explicitly provisional identity; source selector; role and privacy; and time with **original value, semantic meaning, precision and timezone status**. Unknown, day-only, and millisecond times are distinct states. The current S0 event prototype accepts only `message_sent`; `IG-CONTRACT-024` must extend it before durable Instagram import. A retrieval chunk is not an event. Assertions and relationships are derived objects with support, method/version, review state, and dependency edges.

For rows without provider IDs, use a versioned fingerprint of meaningful source fields scoped to account, plus occurrence disambiguation where genuinely identical records repeat. Keep source-file/array selectors separately because shard boundaries can change. A changed payload under the same proposed key is a conflict for review, not an automatic overwrite. PostgreSQL `ON CONFLICT` can make a database operation atomic, but it cannot decide historical identity for us ([official SQL reference](https://www.postgresql.org/docs/18/sql-insert.html)).

**Initial key and index rules:** `source_account` has many batches; a batch has many files; a file has many source-record attempts; a source record can carry multiple retained evidence fields and materialize distinct supported events; events and entities use an explicit link table. A collection snapshot belongs to one account and import batch, with members identified by their source selectors. Enforce foreign keys and named uniqueness for `(account, source kind, identity-policy version, fingerprint, occurrence)` after collision review; keep the original selector and file checksum as separate provenance, not part of a fragile cross-export identity. Index `(account, event time, opaque ID)` for dated pages and `(account, role, source, date)` for scoped search. Unknown-time rows use a separate indexed null-time path. Exact text search starts with bounded parameterized queries; add an index only after measuring query plans and multilingual false negatives. A derived object records its upstream evidence/policy/model revision so corrections can invalidate it.

## 6. Data lifecycle and recovery semantics

**Intake and preview:** upload a supported export in the local web app or choose a read-only export folder → stream an upload into private bounded staging outside Git, or open the folder without modifying it → verify container type, entries and resource limits → detect source from structure, match exactly one supported adapter or ask for review → adapter inventories and parses → write redacted outcomes and counts → independently verify every selected-file and row ledger → publish one complete preview generation. ZIP is the first supported upload container, not an Instagram-specific route; standalone files or other containers need an explicit validated format rule before being enabled. A client label or filename never establishes the source. A completion marker proves those output files match each other, not that an export is complete or all desired fields were retained. Unreadable files, unsafe media references and malformed rows remain visible. Uploading only stages input; it does not import or grant retention permission.

**Archive safety:** the shared intake validates paths, duplicate/colliding names, symlinks/special entries, supported compression, compressed and expanded bytes, entry count, nesting and processing time before an adapter reads a member. It streams selected members under bounded limits and does not blindly extract the ZIP into the filesystem. Reject encrypted or unsupported entries with a clear status. The staged upload has an opaque name, is inaccessible as a web asset, is excluded from backups, and is cleaned after the job or a bounded failure/abandonment period. The owner's original ZIP is never modified or automatically deleted. The Python [ZIP documentation](https://docs.python.org/3/library/zipfile.html) warns about untrusted extraction and decompression resource use; the [OWASP file-upload guidance](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html) calls for authentication, type validation, size limits and private storage. Final numeric limits follow synthetic capacity testing and the actual target machine.

**Import:** show field-retention plan and permissions → explicit local import choice → worker stages records/evidence → transactionally writes bounded batches with idempotency and checkpoints → reconciles `enumerated = new + matched/updated + skipped + failed` → checks retained fields and links → marks batch verified only when failures and coverage are understood. An import can be partially useful without being verified. Do not block the UI while the worker runs; provide polling/progress and cancellation.

**Use:** API filters by account/source, role, author status, privacy, date and policy revision before returning excerpts. Search supports exact literal matching first; optional PostgreSQL full-text and local vector search add recall only after reference evaluation. SQL computes counts/denominators. Unknown time has its own bucket. A cited answer opens retained evidence and names whether it is Rohan's confirmed statement, another speaker, copied content, creator content, observation, or interpretation. [PostgreSQL full-text search](https://www.postgresql.org/docs/18/textsearch-controls.html) normalizes query terms, so it cannot replace literal exact quotation search; [pgvector](https://github.com/pgvector/pgvector) warns that approximate-index filtering can reduce result count.

**Correct/forget:** hide changes display; exclude blocks retrieval and future enrichment; correction adds a reviewed interpretation or metadata override while preserving source evidence; delete removes scoped evidence and derivatives, cancels related jobs, and records opaque tombstones for reimport/restore; erase vault is a separate operation. All read paths recheck policy after long-running work. Never call inbox removal full personal-data erasure.

**Backup:** coordinate database snapshot and retained-file manifest while writes are paused or consistency is otherwise guaranteed; encrypt backup outside the repo; restore into a new isolated vault; compare counts/checksums and run reference queries. Keep the newest three verified recovery snapshots until replacements pass verification. Deletion requires separately identifying and expiring affected backup copies and pruning unused data; [restic](https://restic.readthedocs.io/en/stable/060_forget.html) separates forgetting snapshots from pruning bytes. [PostgreSQL `pg_dump`](https://www.postgresql.org/docs/18/app-pgdump.html) produces a consistent database export, but it does not synchronize external media files automatically. Never offer source-archive cleanup before field checks, inbox-disconnect test and restore test.

## 7. API and UI contracts

All app routes are same-origin `/api/v1/`. Generate TypeScript types/client from the checked OpenAPI document; [FastAPI documents client generation](https://fastapi.tiangolo.com/advanced/generate-clients/). Inputs use bounded lengths and validated enums; outputs use explicit schemas and stable codes. Errors return `{code, message, request_id}` with no raw input/path/content. Pagination uses a stable sort key plus cursor, never unbounded arrays. Sensitive responses use `Cache-Control: no-store`.

| API group | Planned operations, added only in the owning phase | UI state required |
| --- | --- | --- |
| `/health`, `/session` | readiness without private detail; local login/logout/session | locked, ready, degraded, expired |
| `/imports` | authenticated generic export upload or local-folder selection, source detection, preview, verify, choose scope, start, progress, cancel, reconcile | uploading, unsupported/ambiguous source, previewing, incomplete, awaiting choice, importing, verified, failed |
| `/sources`, `/aliases` | categories/permissions, alias candidates and confirmations | unresolved identity visible; correction history |
| `/saved`, `/collections`, `/search` | exact query and source/creator/role/date filters; saved overlap | loading, results, empty, partial coverage, error |
| `/timeline`, `/evidence/{id}` | known/unknown-date groups; retained evidence and provenance | date precision, author, role, source, unavailable retained item |
| `/corrections`, `/exclusions`, `/deletions`, `/backups` | privacy controls after `PRIV-001`; backup/restore status after `BACKUP-001` | explicit affected scope and irreversible-action confirmation |
| `/insights`, `/chat` | later deterministic metrics and optional bounded generation | evidence lineage, method/model, unsupported, provider disabled |

The React interface follows the existing sample's navigation, central workspace and evidence drawer, but real controls appear only after their API and policy tests pass. The browser stores only session-safe, in-memory query state; it never persists personal excerpts in localStorage. Use semantic HTML, keyboard focus, responsive layout and accessible error announcements. Actual visuals are refined during implementation without changing the contracts above.

## 8. Runtime, security and deployment

Selected technical family: React 19/TypeScript/Vite 8; Python 3.13/FastAPI/Pydantic; PostgreSQL 18/SQLAlchemy 2.1/Alembic; one PostgreSQL-backed worker; optional pgvector and local multilingual-E5 embeddings; Docker Compose for a Linux release. The baseline is consistent with current [PostgreSQL support policy](https://www.postgresql.org/support/versioning/), [SQLAlchemy 2.1 documentation](https://docs.sqlalchemy.org/en/21/), [Node LTS status](https://nodejs.org/en/about/previous-releases) and [Vite's Node requirements](https://vite.dev/guide/). Pin exact compatible package/image/model revisions **during scaffold validation**, not from a planning date. The recorded Windows environment lacks usable baseline Python 3.13, Node 24 on PATH, PostgreSQL 18, and a running Docker daemon; see [runtime plan](SCAFFOLD_RUNTIME_PLAN.md). Resolve this before claiming a runnable release.

**Why this shape:** one modular monolith keeps one policy and provenance model across import/search/UI. PostgreSQL adds operational work compared with SQLite, but gives the selected transactional schema, server-side concurrent API/worker access, built-in text facilities and optional pgvector in one vault. SQLite remains a credible fallback if the measured single-owner deployment cost outweighs those benefits; do not build both or silently switch. The exact technology trade-offs are in [architecture and stack](ARCHITECTURE_AND_STACK.md) and [design review](DESIGN_REVIEW.md). One worker and database jobs avoid a second broker until measured throughput or scheduling needs justify it. This is an architecture choice, not a claim that every library combination has already been installed together.

Release mode serves built web assets from the API and runs API, one worker and database as three Compose services. Bind only to loopback, keep the DB port private, validate external inbox/vault/backup paths, use an owner passphrase with Argon2id, same-origin `HttpOnly`/`SameSite` session cookies and CSRF protection, and keep keys outside Git. Set the cookie `Secure` flag when HTTPS is configured; test the actual loopback HTTP browser behavior before release. Validate host/origin headers as well as the bind address. Check untrusted archive paths and expansion, JSON limits, symlink/path races and resource exhaustion. Avoid raw-content logs, analytics SDKs and provider calls by default. Apply a targeted checklist from [OWASP ASVS 5.0](https://asvs.owasp.org/) and incorporate secure-development practices from [NIST SSDF](https://csrc.nist.gov/pubs/sp/800/218/final); neither standard is satisfied merely by naming it.

Cloud generation is a separate adapter behind explicit owner enablement, per-category scope, request preview and budget. Recheck provider terms at enablement; setting `store=false` is not a claim of zero retention ([OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data)). No model-generated SQL, shell commands or unrestricted tool calls. Local exact search remains available during model/provider failure.

## 9. Build order with required exit gates

The original 20 Instagram tasks remain identifiable by ID; the missing platform, privacy, recovery and second-source work is added as explicit prerequisite packages in [the backlog](../opencode/archive/TASK_BACKLOG.md). The [foundation/R1a task briefs](../opencode/archive/R1A_TASK_SPECS.md) give scope, implementation and acceptance details for packages 1–29. The full work-item and review process is in [SDLC playbook](SDLC_PLAYBOOK.md).

| Phase | Work packages, in dependency order | Exit gate and product result |
| --- | --- | --- |
| 0. Requirements/design baseline | This plan, retention/operating decisions, second-source shortlist, reference questions | Traceable product choices; unresolved real-data permissions identified; no fake architecture approval |
| 1. Preview closure | `IG-MEDIA-021` → `IG-REC-022` → `IG-BUNDLE-023` | Redacted media classifications, independent reconciliation, verified complete preview set; no vault claims |
| 2. Contract/runtime | `IG-CONTRACT-024` → `PLAT-001` → `SEC-001` | Expanded types, locked synthetic app shell, local session/security baseline; toolchain tested |
| 3. Durable core | `IG-DB-025` → `JOBS-001` → `IG-IMPORT-026` → `INTAKE-001` | Isolated migrations, worker leases/checkpoints, idempotent import, bounded source-neutral intake and retained evidence |
| 4. Instagram value | `IG-ACTION-027` → `IG-COLLECTION-028` → `IG-SAVED-031` | Searchable saved library with distinct actions, provenance, and unknown dates; synthetic first |
| 5. Private text/control | `IG-TEXT-029` → `IG-ALIAS-030` → `PRIV-001` → `IG-SEARCH-032` | Attributed text, alias review, exclusion/correction/deletion, scoped exact search |
| 6. Product interface | `IG-API-033` → `IG-UI-034` → `IG-UI-035` → `IG-UI-036` | End-to-end import review, saved library, search and timeline on versioned API |
| 7. Recovery and R1a | `BACKUP-001` → `SOURCE2-001` → `INSIGHT-001` → `IG-QA-037` → `RELEASE-001` | Verified restore, second contrasting source, one defensible insight, acceptance report and local release |
| 8. Later releases | R1b packages 30–40 → R2 packages 41–47 → R3 packages 48–52 → optional R4 packages 53–56 in `opencode/archive/TASK_BACKLOG.md` | Each feature earns support from real use and reference evaluation; optional AI remains opt-in |

OpenCode may change implementation order or define tasks when doing so advances a useful, reviewable product slice. A blocked package does not prevent independent work; personal-data, security and release decisions still apply to the relevant action. `IG-SAVED-031` can be implemented before message-text retention is decided; real text import cannot. The second-source adapter begins with a permissioned sample and source contract; do not reuse the Instagram parser or infer source semantics from filenames.

**Second-source selection rule:** prefer an available export containing Rohan-authored notes or conversation text, so it contrasts with Instagram saved/liked activity. ChatGPT or Notion is a candidate, not a presumed delivered file. Choose by actual availability, permission, stable IDs/times, field-retention value, and ability to make a small manually annotated private sample. Google/YouTube activity is an alternative if an authored-text source is unavailable, but would prove a different cross-source question. A different folder of Instagram data is not a second source.

## 10. Later feature architecture

- **R1b resurfacing, interests and insight cards:** deterministic eligible-set queries with explicit denominator, source coverage, date window, exclusions, method revision and evidence links. Hide/snooze affects presentation, exclusion affects the eligible set. Retrieved top hits are illustrative examples, not the count basis.
- **Optional chat:** bounded allowed evidence and validated metric functions feed a provider adapter. Store output as a derived claim with citation IDs, input set, model/prompt version and review state. Validate that cited items exist **and support the sentence**; unsupported answer stays uncertain. No cloud request until owner-approved scope and cost guard are active.
- **R2 graph and belief change:** typed relationship table and review state over source-backed entities/assertions. A quoted or generated copy is not independent corroboration. Belief change compares dated confirmed owner statements with alternative interpretations and unknown current status.
- **R3 goals/decisions:** extract only candidate intentions/reasons from attributed statements, maintain explicit outcome/confirmation state, and separate reasons known at the time from later hindsight. User corrections override extraction.
- **R4 Twin:** a bounded, dated hypothetical response over eligible historical evidence. Show cutoff, citations and limitations; no automatic external actions or identity impersonation. A pretrained model cannot prove it has no later-world knowledge.

| Feature ID | Owning capability and implementation path | Required gate |
| --- | --- | --- |
| F01 | Exact search ships first; optional cited chat calls a bounded provider adapter over permitted evidence and metric functions. | Alias/privacy filters, citation-support evaluation, explicit provider choice |
| F02 | SQL typed edges between entities/assertions/evidence, with link method, confidence description and review history; graph UI reads a bounded neighborhood. | No automatic person merge or unsupported edge shown as fact |
| F03 | Time projection over events/observations with source, precision and an unknown-date bucket. | No export or import time substituted for event time |
| F04 | Deterministic source-specific frequencies/durations over declared windows and denominators. | Coverage and overlapping-window review before pattern language |
| F05 | Compare dated, confirmed owner statements about a topic; show context and possible changes, not a diagnosis or current-belief claim. | Speaker and statement modality review, contradiction/alternative examples |
| F06 | Select older eligible evidence not recently shown in this app, with hide/snooze and exclusion behavior. | Resurfacing is not presented as a forgotten mental memory |
| F07 | Count supported topic appearances across permitted sources; labels are reviewable and method-versioned. | Creator and shared content excluded from owner-interest counts by default |
| F08 | Candidate goals from owner-authored intentions, with user-confirmed status and dated evidence. | Missing completion remains unknown; no inferred success |
| F09 | Link a decision to contemporaneous reasons, alternatives and later reflections as separate evidence classes. | Hindsight not backdated as a reason known then |
| F10 | Reviewable insight cards combining deterministic measures and cited interpretation. | Corpus analysis over eligible records, not top search hits |
| F11 | Experimental cutoff-scoped hypothetical response over approved evidence. | Clear hypothetical label, citation review, no autonomous external action |

### Later release work packages

The following are **epics** mapped to numbered future packages 30–56 in [the backlog](../opencode/archive/TASK_BACKLOG.md) and expanded in the [later-release task briefs](../opencode/archive/R1B_R4_TASK_SPECS.md), not permission to start a real-data or cloud task. Split a package into reviewable work orders with the [SDLC template](SDLC_PLAYBOOK.md) when its input evidence and owner choices are available. Reuse the R1a account, evidence, policy, job, API, and UI contracts; do not create a second history store or a second agent application.

| Release and sequence | Concrete deliverable | Dependency and acceptance gate |
| --- | --- | --- |
| R1b.1 source expansion | Add one source at a time through detection, bounded preview, reconciliation, retained evidence, identity review, and reimport tests. | R1a restore and privacy gates; source-specific permission and a small annotated sample; no silent cross-source merge. |
| R1b.2 evidence retrieval | Measure literal and optional full-text search against a reference set; add semantic chunks/embeddings only for approved fields, with model/chunker revision and rebuild job. | Search must still work without vectors; role/privacy filters precede excerpts; measured recall, latency, memory, and false positives. |
| R1b.3 resurfacing and interests | Add eligible-corpus queries, reviewable topic labels, hide/snooze/exclude actions, and cards naming period, denominator and coverage. | No claim that a resurfaced item was mentally forgotten; shared/creator material excluded from owner-interest counts unless explicitly reviewed. |
| R1b.4 optional cited chat | Add a disabled-by-default provider interface, request preview, budget cap, bounded evidence bundle, deterministic metric functions, citation-support review and unsupported-answer state. | Rohan approves provider, categories and spending; local search remains usable on provider failure; no unsupported claim shown as established fact. |
| R2.1 typed graph | Add versioned entity/assertion/relationship tables, candidate-link review, support and dependency edges, then a bounded graph neighborhood UI. | Identity and quotation independence checks; corrected/deleted input invalidates affected edges; large or circular neighborhoods stay bounded. |
| R2.2 patterns and belief review | Add declared-window aggregate jobs and dated confirmed-statement comparison, with missing periods, counterexamples and alternative readings. | Reference set includes sparse data, conflicting speakers, copied text, and retractions; no diagnosis or present-belief inference. |
| R2.3 insight review | Store candidate insight cards with metric query, corpus/policy/method revision, cited examples, human review state and invalidation job. | Recompute on import/policy change; card is suppressed when its denominator or evidence becomes invalid. |
| R3.1 goal review | Extract candidate owner intentions into evidence-linked records; add user status, due-date precision, outcome evidence and corrections. | An old stated goal is not automatically current; missing completion is unknown; synthetic false-positive review. |
| R3.2 decision review | Link choices, options, reasons known then, and later reflections as different typed records; show a chronological comparison UI. | Hindsight never backdates an original reason; attribution and original text are inspectable. |
| R4.1 historical snapshot | Create a policy-filtered, date-cutoff evidence snapshot and manifest with source/coverage/model revisions; verify that evidence after the cutoff is excluded. | Explicit supported date range, missing-source warning, revocation/invalidation after deletion or correction. |
| R4.2 hypothetical response | Use the optional bounded generation adapter over that snapshot; display cutoff, citations, uncertainty and hypothetical label; evaluate leakage and unsupported claims. | Rohan enables this experiment; no autonomous external action, impersonation claim, or promise that the model itself lacks later knowledge. |

Each later release still requires the G4 privacy/recovery gate, relevant G5 usefulness checks, and G7 for any generation. Build the simplest deterministic version before adding a model-dependent interpretation. A card, graph edge, or generated sentence is a derived object and inherits the exclusion and deletion behavior of all supporting evidence.

## 11. External patterns and reuse boundary

[Posy](https://github.com/theacmajor/posy) demonstrates a focused local Instagram saved-post library; its parser expects a different JSON shape from the inspected export, so reuse the interaction ideas, not an unchecked parser. [Timelinize](https://timelinize.com/docs/importing-data) demonstrates local imports and checkpoints, and explicitly advises retaining originals during development. [HPI](https://github.com/karlicoss/HPI) illustrates source-specific adapters over personal exports. These references support our small adapter plus durable-evidence approach; none proves our cross-source identity, deletion or archive-removal guarantees. Existing license/source review is recorded in [research and feasibility](RESEARCH_AND_FEASIBILITY.md). Do not copy third-party code without a deliberate license and format review.

## 12. Change control and plan stability

An implementation may adjust a parser for a new export shape, a patch version for a security fix, or an index for measured latency while preserving these boundaries. A change to primary database, deployment exposure, personal-data retention, AI sharing, source attribution or canonical identity requires a short architecture decision record: question, evidence, alternatives, consequences, migration/recovery path, tests, and owner decision where it is a product/privacy choice. Version contracts and migrate data; never silently reinterpret old records. [Alembic warns](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) that generated migrations need manual review.

## 13. Decisions and evidence still needed before real use

| Decision/evidence | Recommended default while undecided | Required before |
| --- | --- | --- |
| Why and when source archives may be removed | Keep originals untouched during pilot; no automatic deletion | Archive cleanup workflow |
| Which message/comment, third-party and creator fields remain in vault | Synthetic only; keep third-party text out of owner claims and external AI; media metadata only | Real text/media import |
| Laptop-only versus phone/remote use | Loopback on one machine | Any remote-access design |
| Cloud excerpts and monthly budget | Disabled, zero cloud requests | Generated answers on personal data |
| Exact target machine and toolchain | Use selected families; defer patch locks until validated | Scaffold lockfiles, DB migration or release claims |
| Second contrasting source and permission | No source chosen; inspect only an explicitly authorized sample | Claiming R1a |
| Evidence quality/performance | Synthetic reference set first; then a small owner-approved private sample and measured benchmarks | Real-data quality and release claims |

Rohan's request delegates architecture planning and synthetic development. It does not itself authorize cloud processing, spending, public deployment, deleting archives or opening a new personal-data category. OpenCode should present the concrete retained-field proposal and operating profile for final choice after synthetic import/search/recovery flows are reviewable.

**Proposed private-field defaults for that review:** keep saved/liked action type, raw time, validated post link/key, creator attribution/caption, collection snapshot and provenance for a searchable library; never label creator text as Rohan's. For message/comment evidence, preserve original and safely normalized text, raw time/unit, thread/selector and sender attribution **only for categories Rohan chooses to retain**. Keep shared content and another person's words separate; exclude third-party text from owner claims and external AI by default. Copy no media bytes by default; store only safe availability metadata until Rohan opts into selected copies. These are proposed field choices, not permission to persist the real export.
