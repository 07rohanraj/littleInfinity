# Little Infinity: completion roadmap

**Status checked:** 13 December 2026. **Purpose:** one ordered, checkable path from the current prototype to the planned releases. This is a delivery tracker, not permission to inspect `Data/`, import personal exports, use a cloud provider, delete an archive, or publish the app.

Read this with the [master plan](PROJECT_MASTER_PLAN.md), [56-package backlog](../opencode/archive/TASK_BACKLOG.md), [R1a briefs](../opencode/archive/R1A_TASK_SPECS.md), [R1b–R4 briefs](../opencode/archive/R1B_R4_TASK_SPECS.md), [feature handoff](FEATURE_ARCHITECTURE_HANDOFF.md), and [SDLC gates](SDLC_PLAYBOOK.md). The package IDs below retain those documents' scope and dependencies. OpenCode may split or reorder a package for a useful independent slice, record why in `opencode/WORK_LOG.md`, and continue without a separate agent assignment or review gate. A checked box here requires evidence and acceptance, not merely a handoff flag.

## Audit: what exists and what remains

The repository now has a working synthetic backend/API/web foundation: canonical v1-v3 records, bounded capture adapters, PostgreSQL migrations and a vault, checkpointed durable document import, exact/lexical retrieval, typed knowledge/history, identity/processing, privacy primitives, bounded owner authentication, a connected owner knowledge/search UI, a read-only MCP POC and an offline embedding pilot. The latest full PostgreSQL18 run at `92231f5` passed **630 tests, 23 subtests and 8 expected skips**; a real browser/API/PostgreSQL synthetic journey also passed.

This is still not a personal-data release. No real export has been imported into a durable vault. Source-specific save/like/collection and message/comment persistence, full multi-record reconciliation, encrypted independent backup, the chosen erasure modes, remote access, semantic production indexing and release acceptance remain open.

| Work range | Audit state | What would change the state |
| --- | --- | --- |
| 1-7, preview and canonical contract | Implemented drafts with synthetic coverage; acceptance not recorded | Review against each brief, close defects, record acceptance. |
| 8-11, runtime, security, schema and jobs | Largely implemented and PostgreSQL-tested; release/runtime acceptance remains open | Reproducible install/upgrade drill, final security review, migration/recovery acceptance. |
| 12-29, durable import through R1a release | Partial: document import/search and some source tooling exist; source libraries, messages, full intake, backup/erasure and release remain | Complete multi-record/source-specific persistence, generic intake, privacy/recovery and integrated acceptance. |
| 30-52, R1b-R3 | Partially prototyped (embeddings, knowledge views); mostly planned | Implement after the applicable release gates and evaluate usefulness. |
| 53-56, R4 | Optional experiment, not started | Rohan elects to build it after R3 and accepts its separate quality/privacy gate. |

**Audit limit:** this tracker records engineering state, not an independent acceptance review. Test counts are not a product-completion percentage. Real-data and release claims still require the gates below.

**Next execution sequence:** (1) finish multi-record ingestion/reconciliation for ChatGPT/CSV without flattening them into documents; (2) persist the first source-specific saved-post/library journey; (3) add message/comment text only after the retained-field and third-party choices; (4) close generic intake, privacy/erasure and encrypted recovery; (5) run integrated R1a acceptance and the local release decision. Independent synthetic work may proceed when a gate needs an owner choice.

## Ordered work, one package at a time

`[ ]` means the package is **not yet accepted as complete**, including packages with delivered drafts. Each line says what must be shown to close it. The detailed normal, adverse, privacy and rollback cases live in the linked briefs. Package numbers are the stable project sequence, not a claim that independent work must stop behind a blocked task.

### Preview and foundation

1. [ ] **`IG-STREAM-018`** — Review the streamed redacted preview outcomes. Prove row/count parity, bounded work, no private values in diagnostics, and preservation of the prior report after failure.
2. [ ] **`IG-MSG-019`** — Review one outcome per message row, including repeat rows, uncertain sender/time and unavailable parts; reconcile synthetic ledgers.
3. [ ] **`IG-MSG-020`** — Verify split message parts, repeated payloads, missing fields and row caps with malformed synthetic cases.
4. [ ] **`IG-MEDIA-021`** — Verify read-only media availability classification, safe paths/symlinks, size limits and cleanup; do not copy or fetch media as part of preview.
5. [ ] **`IG-REC-022`** — Independently verify selected-file and nested row counts, warnings, candidate counts and tampering rejection.
6. [ ] **`IG-BUNDLE-023`** — Verify complete versioned preview publication and checksum marker; interrupted writes must leave the previous verified generation usable.
7. [ ] **`IG-CONTRACT-024`** — Accept the source-neutral v2 canonical contract and `IG-CONTRACT-024-C1` correction. Verify like/save/comment/collection/message roles, unknown time, optional comment target and coherent owner attribution without breaking v1.
8. [ ] **`PLAT-001`** — Finish a reproducible Python/API/React/PostgreSQL local scaffold: pinned dependencies, generated API client, fresh startup, Compose smoke test and documented adopted upstream patterns. Confirm the actual target machine/toolchain.
9. [ ] **`SEC-001`** — Complete and test owner login/session, passphrase storage, CSRF, loopback binding, no-store responses, private error handling and configuration failures. A session scaffold is not a security acceptance.
10. [ ] **`IG-DB-025`** — Complete the PostgreSQL vault schema and reviewed migrations for source, batch, evidence, records, events, identity, aliases and review/policy state. Prove isolated upgrade, downgrade/restore, constraints and a contrasting source-neutral fixture. Preserve stable internal IDs across supported source-key policy upgrades (**EGM L1**).
11. [ ] **`JOBS-001` / `CORE-DB-JOBS-C1`** — Finish the worker and database correction. Run Alembic and concurrency tests on isolated PostgreSQL; prove claim/lease renewal, heartbeat, checkpoint, retry, cancellation, crash/reclaim and idempotent effects. Register only real bounded handlers; enable API creation only when a handler can commit effects truthfully. Establish a transaction guard shared by privacy mutations and worker commits (**EGM L3**).

### Durable intake and the first useful library

12. [ ] **`IG-IMPORT-026`** — Build idempotent staged import from verified adapter candidates into retained vault evidence. Bind approval to exact consumed bytes, account, mapping and field-policy versions; changed input or resume requires new review (**EGM L2**). Prove reimport, conflicts, partial retries and useful records after the original inbox is disconnected.
13. [ ] **`INTAKE-001`** — Build authenticated, source-neutral upload/folder intake with bounded private ZIP staging, source detection, adapter dispatch, cleanup and explicit preview-before-import. Reject unsafe paths, duplicate members, ambiguous source and changed files; no Instagram-only product contract.
14. [ ] **`IG-ACTION-027`** — Persist likes and saves as distinct evidence-linked events; prove the same post can have both and survive reimport.
15. [ ] **`IG-COLLECTION-028`** — Persist collection snapshots and memberships with ambiguous rename/identity review; never invent a membership date.
16. [ ] **`IG-SAVED-031`** — Deliver bounded exact saved-library queries by caption, creator, collection, date and overlap; keep unknown dates, empty captions, permissions and source links honest. This can produce an early useful pilot slice.
17. [ ] **`IG-TEXT-029`** — After a retained-field choice for real data, store approved original/normalized message and comment evidence with role, attribution and transform version. Keep third-party/shared text separate from Rohan-authored claims.
18. [ ] **`IG-ALIAS-030`** — Persist account identity and alias review/correction. Reimport must retain corrections; matching names alone cannot confirm authorship.
19. [ ] **`PRIV-001`** — Implement hide, exclude, correct and delete across records, retrieval, jobs and derivatives. Support Rohan's two desired deletion outcomes: minimal opaque suppression metadata or full erasure, with their different reimport/recovery effects. Prove concurrent worker/privacy commit ordering (**EGM L3**) and immediate read revocation. The default deletion mode remains Rohan's decision.
20. [ ] **`IG-SEARCH-032`** — Deliver policy-filtered exact message/comment search and timeline, with source/role/author/date filters before excerpts and an unknown-date bucket.
21. [ ] **`IG-API-033`** — Implement versioned intake/import/reconciliation, identity, saved-library, evidence, search and timeline endpoints. Generate and test the frontend client from OpenAPI; enforce sessions, policy, limits, cursors and safe errors.
22. [ ] **`IG-UI-034`** — Connect upload/folder selection, preview, retention/alias choices, import confirmation, partial progress and reconciliation to the real API; show unsupported and failure states.
23. [ ] **`IG-UI-035`** — Connect saved-post browsing and like/save badges to the real API with captionless, empty, error and evidence states.
24. [ ] **`IG-UI-036`** — Connect scoped text search, timeline and evidence drawer to the real API; expose unknown time, uncertain sender, source coverage and privacy state.
25. [ ] **`BACKUP-001`** — Build encrypted coordinated vault/file backup and isolated restore. Store a small opaque deletion journal and independently maintained freshness receipt; quarantine an old restore when freshness is unknown (**EGM L4**). Prove inbox-disconnected restore and backup cleanup. Choose recovery location/custody and offline deletion behavior before real use.
26. [ ] **`SOURCE2-001`** — Choose and authorize one contrasting real source, then build its adapter through the same intake/canonical/vault contracts. Start synthetically; verify actual format only with permission. Reimport and correction behavior must match the first source.
27. [ ] **`INSIGHT-001`** — Produce one narrow cross-source descriptive measure with explicit corpus, denominator, missing coverage, exclusions, method and linked examples. Use a corpus revision so new records or counterexamples invalidate an old conclusion (**EGM M1**).
28. [ ] **`IG-QA-037`** — Run the integrated R1a reference journeys: preview → approved import → search/evidence → privacy changes → inbox disconnect → backup/isolated restore, including failed and interrupted cases. Record reconciliation, accessibility, security and actual resource measurements.
29. [ ] **`RELEASE-001`** — Package the reproducible local loopback release, install/upgrade/restore runbook and manifest. Rohan accepts the visible product after gates G0–G6; no release claim from unit tests alone.

### R1b: more sources, retrieval and review

30. [ ] **`R1B-SOURCE-001`** — Add a further authorized source through the shared preview/import path, with annotated mapping, stable identity and reimport/correction checks. Repeat as a separate child task for each later chosen source.
31. [ ] **`R1B-EXPORT-001`** — Export a portable, versioned copy of approved vault records, provenance and review state; isolated round-trip must preserve links/policy and omit erased content.
32. [ ] **`R1B-LEX-001`** — Benchmark exact and PostgreSQL full-text search on reference questions; add indexes only where measured, preserving exact quote and policy behavior.
33. [ ] **`R1B-SEM-001`** — Create approved local chunks and embeddings with reproducible model/tokenizer/chunker revisions and rebuild jobs. Define exact retained-text revision and Unicode span coordinates so excerpts reopen correctly (**EGM M4**); deletion/exclusion removes vectors.
34. [ ] **`R1B-SEM-002`** — Combine lexical and semantic search with bounded ranking and measured recall/latency. Bind each query vector to one immutable embedding-set ID across index switches (**EGM M2**); show lexical fallback on model failure.
35. [ ] **`R1B-RESURFACE-001`** — Show older eligible records with source/date/reason and hide/snooze controls; honor exclusion and avoid claims about what Rohan mentally forgot.
36. [ ] **`R1B-INTEREST-001`** — Compute reviewable topic recurrence from the full eligible corpus, with source coverage, denominator, creator/shared-content treatment and corpus revision (**EGM M1**).
37. [ ] **`R1B-INSIGHT-001`** — Build evidence-backed insight cards with scope, method, examples, correction/rejection and automatic stale-state handling after new data or policy change.
38. [ ] **`R1B-AI-001` (optional)** — If Rohan enables cloud answers, build a disabled-by-default provider adapter with request preview, category permissions, current provider-retention review and spending cap. Local retrieval must work without it.
39. [ ] **`R1B-AI-002` (optional)** — If enabled, build bounded cited answers over permitted evidence and deterministic metrics. Check citation identity/permission/spans at runtime and evaluate sentence support separately (**EGM M3**). Generated interpretations are immediately usable without per-item confirmation; rejection must invalidate dependent conclusions. Do not silently promote them to source facts.
40. [ ] **`R1B-QA-001`** — Review source, export, retrieval, resurfacing and interest journeys; include chat only if enabled. Repeat privacy/restore checks, evidence-quality evaluation and measured resource/cost review before R1b acceptance.

### R2: graph, patterns and belief review

41. [ ] **`R2-GRAPH-001`** — Migrate typed entity/assertion/relationship and evidence-support records with review and dependency state; copied evidence is not independent corroboration.
42. [ ] **`R2-GRAPH-002`** — Generate reviewable candidate links and confirmation/rejection/correction flows; never merge ambiguous people automatically; invalidate links after source correction/deletion.
43. [ ] **`R2-GRAPH-003`** — Deliver a bounded, keyboard-accessible graph neighborhood with edge meaning, review status and evidence drawer.
44. [ ] **`R2-PATTERN-001`** — Compute source-specific frequencies/durations over explicit windows and denominators; show missing periods as unknown and test overlap rules.
45. [ ] **`R2-BELIEF-001`** — Compare dated confirmed owner statements with context, modality, alternatives and retractions; exclude other speakers and avoid unsupported current-belief claims.
46. [ ] **`R2-INSIGHT-001`** — Combine versioned measures, graph support, counterexamples and interpretation review; corpus/policy changes must suppress stale conclusions (**EGM M1/M3**).
47. [ ] **`R2-QA-001`** — Run identity/attribution, query-bound, accessibility, migration/restore and privacy regression checks; obtain owner usefulness review before R2 release.

### R3: goals and decisions

48. [ ] **`R3-GOAL-001`** — Extract evidence-linked candidate intentions with due-date precision and distinct stated, suggested, confirmed, abandoned and completed states; absent outcome stays unknown.
49. [ ] **`R3-GOAL-002`** — Build goal review/correction UI; user edits override extraction and privacy changes remove unsupported candidates.
50. [ ] **`R3-DECISION-001`** — Model choices, alternatives, reasons known then and later reflections as separate evidence-linked records; never backdate hindsight.
51. [ ] **`R3-DECISION-002`** — Build chronological decision review with original evidence, uncertainty, corrections, keyboard and empty states.
52. [ ] **`R3-QA-001`** — Review false positives, owner value, privacy invalidation and migration/restore before R3 release.

### R4: optional historical-response experiment

53. [ ] **`R4-SNAPSHOT-001`** — If Rohan chooses R4, create a cutoff-scoped, policy-filtered historical evidence snapshot; revoke it after deletion/correction and state source gaps.
54. [ ] **`R4-TWIN-001`** — Generate bounded hypothetical responses with citations and leakage evaluation; no autonomous actions or identity-replication claim.
55. [ ] **`R4-TWIN-002`** — Show cutoff, sources, evidence, uncertainty and a clear hypothetical label in the UI.
56. [ ] **`R4-QA-001`** — Run adversarial support, privacy, cost, recovery and rollback checks; Rohan decides whether this experiment ships. A recorded decision to omit R4 closes this optional branch without marking it implemented.

## Owner-requested roadmap extensions (30 December 2026)

The existing 56 baseline package IDs and release gates remain intact. Add these explicit child work items as planned, not accepted, without duplicating the timeline, Knowledge Engine or intake:

- [ ] **CHRONICLE-001 (R1b/R2 pilot)** — Build monthly corpus inventory, deterministic coverage and versioned personal-life dossiers on the durable timeline and scoped jobs.
- [ ] **CHRONICLE-002 (R2)** — Evaluate separately enabled evidence-backed emotional/context and personal-growth interpretation, support verification, corrections and incremental invalidation.
- [ ] **CHRONICLE-003 (R2)** — Show click-through monthly chronicles and long-term trends with gaps, attribution and evidence.
- [ ] **ASSESSMENT-001 (R1b or after intake/privacy gates)** — Add a source-neutral assessment history import/entry contract and preview, starting with historic 16Personalities reports and genuine retakes.
- [ ] **ASSESSMENT-002 (R2)** — Compare compatible reported scores/categories across years and link dated assessments into the timeline.

See [Personal Life Chronicle and Self-Assessment History](LIFE_CHRONICLE_AND_SELF_ASSESSMENT.md) for input/output, data boundaries, dependencies and acceptance examples. No change to the current implementation checkpoint; no personal data import or processing authorized by this roadmap.

## Research that shapes the implementation

This research was checked on 10 December 2026 against primary documentation. It supports implementation choices; it does not prove this application's performance or security. Recheck versions and prices when installing or releasing.

| Finding | Project consequence | Source |
| --- | --- | --- |
| PostgreSQL `SKIP LOCKED` is suitable for queue-like consumers but gives an inconsistent view. | Use it only to claim jobs. The lease, checkpoint, idempotency key, ownership and privacy guards are still application contracts; test them with concurrent PostgreSQL transactions. | [PostgreSQL 18 `SELECT`](https://www.postgresql.org/docs/18/sql-select.html) |
| Alembic autogeneration can miss or misrepresent constraints and renames. | Review migration files manually, run upgrade and downgrade/restore on an isolated database, and compare actual constraints to models. | [Alembic autogenerate](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) |
| Untrusted uploads can exhaust disk after decompression or escape the staging directory. | Cap compressed and expanded bytes, member count, depth and processing time; validate final paths, duplicates and links; fail closed while streaming. | [OWASP file upload](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html), [path traversal](https://cheatsheetseries.owasp.org/cheatsheets/Path_Traversal_Prevention_Cheat_Sheet.html) |
| A database dump is internally consistent, but this project also has private files and a deletion journal. | Coordinate a manifest across the database dump and referenced files, then prove an isolated restore and deletion replay. A successful backup command alone is insufficient. | [PostgreSQL 18 `pg_dump`](https://www.postgresql.org/docs/18/app-pgdump.html), [restic retention/pruning](https://restic.readthedocs.io/en/stable/060_forget.html) |
| pgvector defaults to exact nearest-neighbor search; approximate indexes trade recall for speed and filtered queries need evaluation. | Start with exact vectors as the correctness baseline, add HNSW only after measured need, and compare filtered recall/latency against exact results. | [pgvector README](https://github.com/pgvector/pgvector/blob/master/README.md) |
| The E5 candidate truncates long text and requires its documented query/passage treatment. | Record tokenizer/model revision and preprocessing, chunk on retained evidence boundaries, and measure multilingual reference queries before adopting it. | [multilingual-e5-small model card](https://huggingface.co/intfloat/multilingual-e5-small) |
| Existing personal-data tools show the value of source modules and resumable imports, while warning that original inputs should be kept during development. | Reuse adapter/checkpoint ideas, not another application's data model. Do not promise archive disposal until retained evidence and isolated restore are proved. | [HPI](https://github.com/karlicoss/HPI), [Timelinize imports](https://timelinize.com/docs/importing-data) |
| Lockfiles and security standards help reproducibility and review, but are not proof of a secure product. | Reproduce `uv` and npm installs on a fresh environment, then test the actual auth/upload/API controls against a scoped ASVS checklist. | [uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/), [OWASP ASVS 5](https://asvs.owasp.org/) |

The existing [research and feasibility study](RESEARCH_AND_FEASIBILITY.md) compares the chosen stack, model and related products. Its costs, version support and machine assumptions are dated estimates, not current release measurements. No external library should replace the confirmed PostgreSQL, modular application, source-neutral intake or evidence-first rules without a documented reason and migration path.

## Detailed execution notes for OpenCode

These notes turn each checklist item into a build/review unit. “Evidence” means a recorded command/result or inspected artifact, plus an adverse case, not a statement that work is probably done. Use only synthetic fixtures until Rohan authorizes a named real source and purpose.

### 1–7: close the existing preview drafts

| ID | Inspect or finish | Evidence needed to accept |
| --- | --- | --- |
| `IG-STREAM-018` | Trace selected input rows through outcome emission, total counters, truncation and atomic publication. Keep only redacted selectors/status in logs. | Inject malformed/oversized rows and a write failure; verify counter equations, memory bound and prior-target preservation. |
| `IG-MSG-019` | Audit the top-level message-row ledger separately from nested parts. Preserve repeated rows and provisional sender/unknown time. | Fixture with duplicate-looking messages, absent sender and unavailable part; no row is silently dropped or promoted to confirmed authorship. |
| `IG-MSG-020` | Inspect category selectors, split-file ordering and row/part caps; verify parser/version labels on every output. | Missing split file, repeated payload, mixed time precision and cap-exhaustion cases produce bounded truthful outcomes. |
| `IG-MEDIA-021` | Keep media as availability metadata at preview time. Resolve references only within the selected input boundary, with no copy/fetch. | Real symlink escape, malformed reference, large path/list and interrupted run fail closed without leaking a path. |
| `IG-REC-022` | Compare the manifest against selected files and independently recomputed row/part counts and warnings. | Tamper with a count, marker, selector and file; verifier rejects each and reports unknown counts honestly. |
| `IG-BUNDLE-023` | Check generation directory, checksums, publication order and last-written marker. | Kill the writer between files and before marker; previous verified bundle remains readable, incomplete one is rejected. |
| `IG-CONTRACT-024` | Review v1/v2 schema examples, event kinds, evidence IDs, role/time rules and the comment-target/owner-confirmed correction. Test one synthetic document/measurement against shared fields. | Round-trip valid v1/v2; reject contradictory roles, missing like/save target, invented comment target and unsupported extensions. |

### 8–13: make the durable core real

| ID | Build sequence | Evidence and stop condition |
| --- | --- | --- |
| `PLAT-001` | Pin Python/Node and the adapted template revision; finish lockfiles, example configuration, API startup, frontend build, OpenAPI-derived client and loopback Compose. Keep local database files and secrets outside Git. | Fresh checkout installs from locks, runs migrations, starts API/worker/web with synthetic data, and fails clearly for missing config. Report exact versions, copied notices and omitted template pieces. Do not count the health screen as the product UI. |
| `SEC-001` | Implement one owner account with Argon2id passphrase hash, same-origin session cookie, CSRF on mutations, logout/expiry and rate/size limits. Bound loopback exposure, errors, browser caching and logs. | Test unauthorized, expired, forged CSRF, bad passphrase, cross-origin and misbound host cases. Inspect headers/cookies and browser storage; private responses must not persist or appear in health/errors. |
| `IG-DB-025` | Define source/batch/file/record/evidence/event/observation/collection/identity/review tables, keys, indexes and policy/version columns. Add source-key aliases for identity-policy upgrades, and use reviewed Alembic files rather than startup table creation. | On isolated PostgreSQL: upgrade, insert two contrasting synthetic sources, challenge unique/FK/check constraints, restore/downgrade a disposable copy, and compare schema to models. Reimport after identity-rule change must retain internal ID, correction and deletion suppression (L1). |
| `JOBS-001` | Finish `CORE-DB-JOBS-C1`: use PostgreSQL claim with `FOR UPDATE SKIP LOCKED`, owner token/lease, heartbeat, bounded handler units, effect plus checkpoint transaction, retry policy, cancellation and redacted status. Make registered handler types explicit. | Two workers racing and crash-at-each-boundary tests prove one committed effect, safe reclaim and no false `done`. Repeat with deletion/exclusion racing a worker (L3). Keep enqueue 503 until supported handler and migration gates pass; a synthetic SQLite unit pass cannot close this item. |
| `IG-IMPORT-026` | Build source-neutral coordinator: approved preview manifest → immutable/verified source unit → adapter candidates → canonical validation → field-policy filtering → idempotent transaction → reconciliation/checkpoint. Preserve original approved text/evidence and stable IDs; report conflicts instead of overwriting corrections. | Same batch twice yields no new effects; changed digest, mapping version, field policy, ambiguous identity or changed folder during/resumed import stops the affected unit (L2). Search works after inbox disconnect; partial import is labeled and resumable. |
| `INTAKE-001` | Stream authenticated ZIP or selected read-only folder into bounded private staging; create structural manifest, detect exactly one source adapter, produce preview, and defer durable import until explicit approval. Inspect expanded bytes during reading, not only ZIP headers. | ZIP/folder parity on one synthetic source; reject traversal, symlink escape, duplicate names, forged type, oversize expansion, timeout, unknown/ambiguous source and interrupted staging. Cleanup must not remove a verified report in use. |

### 14–29: useful library, privacy and R1a release

| ID | Build sequence | Evidence and stop condition |
| --- | --- | --- |
| `IG-ACTION-027` | Map canonical `post_liked` and `post_saved` into separate events linked to one post entity and source evidence; preserve time precision and source selector. | Same post liked and saved has two actions but one appropriate entity; repeat import changes neither count nor attribution. Missing target stays a conflict, not a guessed post. |
| `IG-COLLECTION-028` | Persist collection snapshots, names and membership evidence independently of action dates. Represent rename ambiguity through review state instead of title-based automatic merge. | Rename, duplicate title, missing membership time and cross-export identity fixtures retain correct links and unknowns. |
| `IG-SAVED-031` | Build permission-aware SQL repository queries for saved items with caption/creator/date/collection filters, overlap flags, stable cursor and capped page size. Return evidence and source link without raw filesystem paths. | Captionless, Unicode, unknown-date, duplicate post and excluded-item cases; compare result/count parity with a small annotated synthetic corpus and explain query plan/latency. |
| `IG-TEXT-029` | Specify field policy first; then persist selected original text, normalized search text, representation/transform version and author role. Avoid storing multiple full copies of the same text for each feature. | Exact quote round-trip after inbox disconnect; messages/comments/quoted third-party content retain distinct role and permissions. No real text ingestion until Rohan selects fields. |
| `IG-ALIAS-030` | Store source-account identities, alias history and user corrections as durable review events. Keep uncertain match candidates separate from confirmed owner identities. | A name collision and handle change do not silently merge; correction survives reimport and changes affected search/insight attribution. |
| `PRIV-001` | Centralize policy evaluation and dependency invalidation for hide, exclude, correct and both delete modes. In each effect transaction recheck permission/lease against the same guard used by the privacy mutation (L3); read paths check current policy even before cleanup finishes. | Interleave exclude/delete with import and enrichment in both commit orders. Deleted/excluded content disappears from API, search, vectors, graph, jobs and backup replay as applicable. Full erasure removes suppression metadata and clearly states reimport risk. |
| `IG-SEARCH-032` | Use SQL exact/lexical filters over permitted evidence, author state, source, role and time. Build timeline from event time with original precision; keep an unknown-date bucket. | Search quotation and role/date filter cases, cursor stability, exclusion before excerpt, unknown time and provisional sender display. A raw preview outcome is never presented as a stored result. |
| `IG-API-033` | Split routes by domain under `/api/v1`; publish validated Pydantic request/response/error schemas, stable IDs, cursor limits, permission revision and evidence links. Generate frontend types from checked OpenAPI. | Contract fixture round-trip, unauthenticated/CSRF/invalid cursor/resource-limit checks, redacted errors and non-leaking 404/permission behavior. No endpoint promises a workflow still returning 501/503. |
| `IG-UI-034` | Connect intake → detection → preview → field choice → approval → import job → reconciliation, with explicit partial/failed/resume states and source/account context. Never initiate durable import on file selection alone. | Browser journey with synthetic ZIP and folder, ambiguous source, changed approval and failed job; owner can see what was stored and what was skipped. |
| `IG-UI-035` | Build saved-library list/detail and filters from API state, including collection navigation, like/save overlap, source link and evidence drawer. Keep server data in memory; clear it after logout/policy change. | Keyboard, screen-reader, small viewport, captionless/empty, loading and error flows. Compare badges and counts with API fixture. |
| `IG-UI-036` | Build scoped text search and timeline with current-policy evidence drawer, author-role labels, precision display and source coverage. Show no-date items separately. | Provisional owner, other speaker, deleted hit, unknown date, long text and stale result states render correctly; keyboard focus and no-store behavior checked. |
| `BACKUP-001` | Choose custody with Rohan, then coordinate database dump, referenced private files, manifest, encryption/key handling and opaque deletion journal. Snapshot records journal sequence; independent receipt is kept current and restore stays quarantined if freshness is unprovable (L4). | Restore into isolated vault with inbox disconnected, compare counts/checksums/reference queries, test missing key/file, corrupt backup, stale journal and deleted record. Measure backup size/time, prune time and peak restore disk. Backup success alone is not acceptance. |
| `SOURCE2-001` | Select a contrasting authored-text or other meaningful source only after source-specific permission. Write format/identity/time/role inventory and annotated private reference sample, then build adapter behind shared reader/preview/pipeline. | Synthetic and permitted small-sample mapping agree; same reimport, policy and correction behavior as Instagram; no source-specific API, DB schema fork or misleading cross-source identity merge. |
| `INSIGHT-001` | Select one owner-useful question; define eligible corpus SQL, source coverage, denominator, exclusions, metric/method version and example evidence. Advance a coarse corpus revision on relevant durable changes (M1). | Known synthetic answer plus missing-period, third-party and new-counterexample tests. A new input can make the old card stale even if it was not a cited support. |
| `IG-QA-037` | Assemble a release candidate and a traceability report from requirements to tests. Exercise upload and folder parity, import/reimport, saved browsing, text/timeline, privacy, disconnected source and isolated restore. | Record exact commands, pass/fail/skips, row reconciliation, reference questions, accessibility/security findings, p50/p95 latency, peak RAM/disk and unresolved defects. No release if G0–G6 stop conditions remain. |
| `RELEASE-001` | Package loopback API, worker and PostgreSQL with pinned versions, static frontend, example config, migration/backup/upgrade/recovery runbooks and redacted health. Prepare release manifest and owner walk-through. | Fresh install, upgrade from prior schema and isolated restore on target-like hardware; security scan/checklist and owner value review. Rohan makes the explicit release decision; no public binding or archive deletion is implied. |

### 30–40: R1b sources, retrieval and review

| ID | Build sequence | Evidence and stop condition |
| --- | --- | --- |
| `R1B-SOURCE-001` | Add each newly chosen source as a versioned adapter with structural detection, bounded preview, canonical mapping and source-specific identity/time rules. | Annotated permitted sample, malformed fixture, reimport and correction replay; add a child task for each source rather than one vague “all sources” ticket. |
| `R1B-EXPORT-001` | Define portable approved-vault schema, stable IDs, evidence, relationship/review history, permissions and explicit missing-media notes. Export only currently eligible content. | Isolated round-trip and schema-version upgrade; deleted/excluded content absent; compare key queries and record what cannot be reconstructed. |
| `R1B-LEX-001` | Build an annotated reference set across short/long, multilingual, literal and filtered queries. Compare exact `ILIKE`/trigram/full-text options and add only measured indexes. | Recall, false positives, p95 latency and query plans at declared corpus size. Exact quotation and policy filters remain correct even if full-text ranking misses a term. |
| `R1B-SEM-001` | Select approved evidence fields and immutable text revision; chunk without losing original span; record model, tokenizer, prefix and preprocessing revisions. Use a resumable local embedding job and separate embedding generation. | Emoji/combining-script span round-trip (M4), oversized text and failed rebuild; deletion/exclusion removes vectors. Measure CPU, RAM, disk and peak two-generation space; lexical search survives model loss. |
| `R1B-SEM-002` | Bind query to embedding-set ID before vector creation (M2), retrieve from only that set, filter by current policy and combine with lexical candidates using a documented ranking rule. Start from exact-vector baseline. | In-flight index switch, same-dimension incompatible model, filtered low-recall and unavailable model cases; report recall/precision/p95 versus exact reference and visible lexical fallback. |
| `R1B-RESURFACE-001` | Define eligible old-item selection with source/date/last-shown rules; store hide/snooze choices separately from exclusion. | Repeated display, snooze expiry, unknown date and policy change tests; card says why it appeared without asserting the owner forgot it. |
| `R1B-INTEREST-001` | Count topic appearances from declared eligible records, not top search hits; keep label review, source coverage, denominator and corpus revision (M1). | New counterexample, missing period and creator/shared text cases invalidate or alter counts correctly; show uncertainty where source coverage is weak. |
| `R1B-INSIGHT-001` | Make each card a derived object with metric/query version, policy/corpus revision, support examples, review state and dependency links. User rejection invalidates dependent conclusions. | Corrected/deleted input and newly imported counterexample suppress stale card; opening each card shows metric and evidence, not just prose. |
| `R1B-AI-001` (optional) | If enabled, keep provider behind a replaceable adapter with category permission, request preview, budget reservation, timeout and redacted usage. Review current provider retention at enablement. | Disabled default makes zero network calls; missing pricing, exhausted budget, provider outage and retry do not leak extra text or silently increase spend. |
| `R1B-AI-002` (optional) | Retrieve permitted bounded evidence, invoke generation only after preview/permission, mechanically validate citation IDs, spans, time scope and numeric results, then separately assess sentence support (M3). Show generated interpretation immediately under the selected policy with its support state and provenance. | Annotated unsupported/uncertain/contradictory questions, revoked evidence and bad citation cases; rejection recomputes dependent cards/graph claims. No model-produced SQL, shell or unrestricted tool calls. |
| `R1B-QA-001` | Re-run R1a privacy/recovery and source tests; evaluate lexical/semantic quality, resurfacing usefulness and interest coverage. Include optional chat only if enabled. | Versioned reference set, observed resources and owner review. Record a decision to omit optional AI without falsely marking its packages implemented. |

### 41–47: R2 graph, patterns and belief review

| ID | Build sequence | Evidence and stop condition |
| --- | --- | --- |
| `R2-GRAPH-001` | Add typed entity, assertion, relation, support and dependency tables with source/version/review state; keep graph inside PostgreSQL. | Migration/restore, FK/uniqueness and repeated-source-copy tests; no unsupported edge becomes a confirmed assertion. |
| `R2-GRAPH-002` | Generate candidate links with explicit method and evidence; persist confirm/reject/correct actions without mutating source evidence. | Same-name people, aliases, conflicting statements and deleted support; ambiguous links stay separate and reimport preserves review. |
| `R2-GRAPH-003` | Query bounded neighborhood by ID, relation type and depth; expose edge meaning, evidence and uncertainty in a keyboard-accessible view. | Cycle, high-degree node, denied edge and empty graph; result and depth caps hold without leaking filtered nodes. |
| `R2-PATTERN-001` | Define source-specific units, time windows, coverage and overlap rules for deterministic frequencies/durations. | Partial period, duplicate activity, uncertain time and missing-source cases; examples never stand in for corpus totals. |
| `R2-BELIEF-001` | Compare dated owner-confirmed statements, with modality, quote context, retractions and alternatives; keep a changed-belief claim as reviewable interpretation. | Other speaker, copied quote, sarcasm/conditional language and unknown present position cases; no diagnosis or unsupported current belief. |
| `R2-INSIGHT-001` | Combine metric, graph support and counterexamples with corpus/policy revision and user correction/rejection dependencies. | Newly added contradiction or deleted support invalidates the interpretation; evidence drawer explains why a card is current or stale. |
| `R2-QA-001` | Review graph, pattern and belief user journeys together, including migration from R1b and an isolated restore. | Identity/attribution reference set, bounded queries, accessibility, privacy race regression, owner usefulness and release manifest. |

### 48–56: R3 goals/decisions and optional R4

| ID | Build sequence | Evidence and stop condition |
| --- | --- | --- |
| `R3-GOAL-001` | Extract only candidate intentions from attributed statements; store status, date precision, evidence, extraction version and explicit unknown outcome. | Wish, plan, joke, third-party goal, abandoned/completed and missing-outcome examples; user statement is not automatically a current goal. |
| `R3-GOAL-002` | Build goal review that edits status and links outcome evidence while preserving original source and correction history. | Confirm/reject/undo, policy change, stale extraction, keyboard and empty states; user correction wins over reimport. |
| `R3-DECISION-001` | Model choice, alternatives, contemporaneous reasons, later reflections and outcomes as distinct evidence classes. | Ambiguous speaker/time and hindsight fixtures; later reason never appears as a reason known at decision time. |
| `R3-DECISION-002` | Show chronological decision/evidence review with editable interpretation, unknown outcomes and separate later reflections. | Correct/reject, missing alternatives, deleted support, keyboard and screen-reader flows. |
| `R3-QA-001` | Evaluate candidate precision and owner usefulness, then repeat policy invalidation, schema upgrade and isolated restore. | Annotated false-positive review, accepted end-to-end goal/decision journeys and explicit R3 release decision. |
| `R4-SNAPSHOT-001` (optional) | Build dated, policy-filtered evidence manifest with cutoff, coverage, revision and revocation; require an R4 election first. | Post-cutoff, imprecise-date, missing-source and subsequent deletion/correction tests; stale snapshot cannot answer. |
| `R4-TWIN-001` (optional) | Use a bounded provider/local generation adapter over the approved snapshot; forbid autonomous actions and identity claims. | Adversarial later-knowledge, unsupported assertion, provider failure and cost tests; citations must resolve within cutoff. |
| `R4-TWIN-002` (optional) | Display hypothetical label, cutoff, source gaps, evidence and uncertainty with correction/rejection controls. | User can distinguish source text from generated voice; revoked evidence hides the response and keyboard path works. |
| `R4-QA-001` (optional) | Compare benefit against privacy, maintenance and cost using an owner-reviewed benchmark; rehearse rollback and recovery. | Rohan explicitly accepts or declines this experiment. Declining closes the branch as omitted, never as implemented. |

## Decisions and cross-cutting completion rules

The [EGM review](Reviews/2026-12-06-EGM/goldfish_review_report.md) has eight open findings: L1–L4 and M1–M4. Their needed contracts are placed at the earliest relevant packages above; this roadmap does **not** apply those proposed architecture edits or claim the findings resolved. The 9 December decision on immediately usable generated interpretations takes precedence over older M3 wording requiring confirmation. Any consequential architecture/retention choice is discussed with Rohan before changing its contract. Routine synthetic implementation and checks continue around an open decision.

| Choice for Rohan | Safe work while open | Required before |
| --- | --- | --- |
| Retained message/comment, third-party and media fields | Synthetic schema/adapter/UI work; media metadata only by default | First real import of those fields |
| Normal Delete: tiny suppression identifier or full erasure | Implement and test both semantics synthetically; do not invent a default | Real deletion flow and backup policy |
| Independent backup/journal location and disconnected behavior | Isolated synthetic backup/restore design | Claiming real recovery protection or deleting real data |
| Actual target device and laptop-only versus remote access | Loopback development and benchmark harness | Remote design or target-machine release claim |
| Second source and first cross-source question | Source-neutral contract fixture | Private sample inspection and R1a cross-source acceptance |
| Cloud provider/categories/budget and R4 election | Local retrieval and fake-response tests | Any real cloud call, spending or historical-response release |
| Original archive removal purpose/timing | Retain original untouched | Any archive cleanup |

For **every** package, keep versioned contracts, synthetic fixtures, a normal and adverse case, privacy and recovery effects, exact checks/results and a handoff. For **every** release, repeat the SDLC G0–G7 gates that apply, test on the declared hardware and data scale, verify an isolated restore, check dependency/security support, and let Rohan accept the actual user journey. Keep private runtime data and secrets outside Git. Do not infer a completion date from this list; source formats, capacity and owner choices still need evidence.
