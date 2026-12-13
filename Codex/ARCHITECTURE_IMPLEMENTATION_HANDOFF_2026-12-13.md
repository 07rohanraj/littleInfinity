# Architecture implementation handoff

**13 December 2026.** Codex directly owns critical identity, persistence, concurrency, privacy and retrieval contracts. OpenCode may implement the bounded tasks below independently. Keep existing personal-data/provider/release permissions. Synthetic implementation is authorized; no personal export reimport, cloud call, deletion or public deployment is performed by this handoff.

## What changed in code

- Reused scaffold `source_accounts`, `import_batches`, `source_files`, `source_records`, `source_evidences`; added document revisions, original byte/text retention, policy/corpus epochs and a transactional `vault_changes` outbox.
- Added the common read-only personal-capture reader with bounded decompression, schema/version/path checks, snapshot manifest and per-file SHA-256 validation. Takeout's different SQLite format is explicitly unsupported by this reader.
- Added standalone validated v3 document candidates and a Notion Markdown adapter. V1/v2 bundle dispatch remains unchanged. This is not a completed general v3 bundle implementation.
- Added preview-bound local import orchestration: verify every selected input before durable writes; persist one bounded unit transaction at a time; replay safely; retain CSV/other unsupported bytes explicitly; account for every file. Stable page IDs survive moves; a content change creates a revision. Different accounts remain separate.
- Added authenticated document search/open APIs. Literal substring search is the initial correctness baseline, not a claim of indexed hybrid-search performance. Search/open excludes suppressed records and returns retained evidence without depending on the original input.
- Added derivative evidence/parent edges and coarse account-epoch freshness. Publication checks expected epochs and support eligibility; repeated publication keys are idempotent; owner rejection blocks an exact equivalent payload and makes all account derivatives stale. This is infrastructure, not advanced knowledge extraction. Paraphrase rejection, fine-grained rebuild and full erasure remain later work.
- Added ID-only hybrid RRF with provenance-set deduplication and strict semantic embedding-generation checks. It does not create embeddings or apply permissions itself; repositories must supply eligible candidates.
- Corrected stale attempt-token propagation, live-lease checks, claimed-job missing-token bypass, guarded health-ping effects, cancel-after-completion race, exhausted-job false-idle and allowlisted diagnostic codes. Actual verification results belong in the final evidence section.

The existing [Knowledge Engine design](../Docs/KNOWLEDGE_ENGINE_DESIGN.md) and [durable import design](../Docs/DURABLE_IMPORT_CONTRACT.md) remain sufficient for the next slices. Do not start a second implementation from scratch.

## Canonical model review against F01–F11

Finalized for this slice: source account namespace, stable document identity, immutable ordinary evidence revisions with current revision pointer, batch/file observations, original bytes/text, unknown authorship/time, exclusion and scope epochs. PostgreSQL row locks serialize imports and policy changes. Legacy scaffold rows with revision zero remain outside document retrieval; nullable legacy account rows are not silently attributed to an owner. New document imports always use a non-null account namespace.

The full advanced schema is not declared production-final: model mappings currently cover the exercised document/job path, not every scaffold table. The authoritative expansion contracts below identify what is still missing rather than creating empty feature tables now.

| Feature | Authoritative data and implemented foundation | Required remaining extension/gate |
| --- | --- | --- |
| F01 memory/chat | Retained evidence revisions; scoped retrieval; future answers use derivative lineage | Chunk/embedding repositories, citation/support validation and optional provider permission |
| F02 graph | Evidence-linked entity/claim/relationship contract in Knowledge Engine | Validated canonical entity/mention/typed edge mappings; no automatic name merge or graph DB |
| F03 timeline | Source time/precision in shared records; documents stay unknown when undated | Conversation/event/measurement mappings and current-policy temporal queries |
| F04 patterns | Source-specific observations with unit/window contracts | Deterministic eligible-corpus metrics; avoid summing overlapping phone histories/aggregates |
| F05 belief evolution | Versioned evidence and derivative dependency infrastructure | Typed claims with modality/polarity/valid and system time; no latest-import-wins |
| F06 resurfacing | Retained evidence + exclusion | Selection/exposure ledger, snooze/hide, no invented forgetting |
| F07 interests | Classification/dossier design, scope epoch invalidation | Complete eligible denominator, copy-origin groups and measured topic assignments |
| F08 goals | Source tasks and explicit statement evidence | Proposed/committed/completed/unknown state transitions with outcome evidence |
| F09 decisions | Immutable source revisions and historical context | Contemporaneous reasons/alternatives/outcomes distinct from later reflections |
| F10 insights | Manual/synthetic artifacts, support/parent links, rejection freshness | Typed claims, scope manifests, incremental rebuild and usefulness/support gates |
| F11 historical simulation | Same permitted evidence and future temporal snapshot query | Revocable cutoff snapshot, simulation label and explicit provider/feature enablement |

No source text or numerical measure is to be copied into a separate feature database. Evidence hashes deduplicate bytes; they do not establish event or person identity. Cross-source matches require explicit IDs or reviewed mapping. Unknown-ID CSV/message snapshots remain separate until continuity is established.

## Direct Codex work versus bounded OpenCode work

Codex retains schema migrations, transaction guards, job-claim correctness, identity/revision semantics, dependent rejection/erasure, retrieval eligibility and model-evaluation decisions. OpenCode can deliver the following user-facing and adapter slices using these interfaces; Codex reviews code and evidence asynchronously.

### OC-DOC-UI-001 — Search and evidence screen

Own `apps/web/` only and consume `/api/v1/documents/search?account_id=...&q=...&limit=...` and `/api/v1/documents/{evidence_id}?account_id=...`. Generate types from OpenAPI rather than competing hand-written shapes. A configured/selected account is required; account discovery is a separate small API proposal, not a guessed private UUID in source code.

Acceptance: authenticated search -> result -> original text/source/digest/author-unknown display; empty/loading/error/expired-session states; keyboard navigation; Markdown rendered safely or plain text; no network fetches from embedded links; no browser persistent storage; exclusion makes previously open result unavailable on refetch. Use synthetic API fixtures and a meaningful browser journey. Do not put real notes in screenshots or snapshots.

### OC-NOTION-CSV-001 — Structured table candidates

Own a new Notion CSV adapter helper and synthetic tests. Preserve original positional headers/rows, duplicate headers, ragged/empty rows and source selectors. Do not edit the reader's integrity checks or durable transaction code. Return validated row candidates for a reviewed canonical extension; the current import retains CSV bytes as `unsupported_preserved` until that extension is implemented.

Acceptance: header-only/empty table, Unicode, duplicate headings, extra/missing cells, repeated identical rows and page-title collision. An explicit validated ID can link a page; title alone cannot. Report table/row/identity coverage separately. No silent inference of dates or completion.

### OC-DOC-WORKER-001 — Durable import job integration

Depends on reviewed worker/effect guard and this synchronous path. Current CLI imports are explicit local operations and do not claim a worker lease. Add a registered handler using a validated configured capture locator and plan digest; no browser-supplied arbitrary filesystem path. Use the shared account -> job -> object lock order, `guard_job_effects`, and unit commit in the same transaction. Existing service helpers that commit internally must not be called inside this transaction without refactoring the boundary.

Acceptance: cancellation between units, A-expired/B-reclaimed/A-late-write produces zero A effects, crash before/after unit commit, checkpoint+effect atomically persisted, changed snapshot refused, completion only after full dispositions reconcile. Multi-session PostgreSQL proof required. Keep the handler disabled by default until these pass. Do not blindly wrap the synchronous importer in an unbounded job.

### OC-CANONICAL-V3-001 — Bundle integration

Extend the existing canonical dispatcher through version 3 while preserving all v1/v2 round trips. Reuse `DocumentCandidate` validation but do not claim a storage object is the external wire schema. Add document, source task/table-row and measurement fixtures with evidence locators, typed values/units/windows, author roles, time precision and policy fields. Advanced claim structures follow the Knowledge Engine contract after this.

Acceptance: a Notion document, a phone measurement and an Instagram event coexist without pretending they are the same event kind. Bad versions, incompatible actor/role states and fabricated timestamps fail. Schema export and generated examples remain synthetic.

### OC-LOCAL-CAPACITY-001 — Workload estimator

Implement a local-only estimator over already permitted canonical text units: exact tokenizer revision and eligible roles/scopes; token-length histogram, source coverage, duplicate representation counts, new/changed/context-invalidated unit counts; input/output/retry/consolidation budget formulas. No model call or export upload. Accept a synthetic tokenizer adapter for CI.

Acceptance: Hindi/English/code lengths not inferred from bytes; assistant/plain-HTML/copied content not double-counted as independent owner facts; output cap and retry reserve included; rebuild peak disk includes old+new generations. Current hypothetical rate cards remain labelled assumptions until an actual provider is selected.

## Retrieval and MCP boundary

Existing hybrid architecture remains lexical + local semantic candidates + RRF + scoped SQL measures + optional evidence-grounded answers. New fusion is one primitive, not completed semantic search. The knowledge design supplies consolidation, evolution, incremental processing, costs and gates; implement KE-0/KE-1 foundations before broad extraction.

Future MCP wraps the same authenticated, bounded read services (`search_evidence`, `get_evidence`, `get_knowledge`, named `get_measure`). No arbitrary SQL, shell/filesystem tools or external mutations. Official capability research uses the [openai-docs skill](<C:/Users/rohan.raj.AXCEND/.codex/skills/.system/openai-docs/SKILL.md>): [ChatGPT MCP guide](https://learn.chatgpt.com/docs/extend/mcp), [custom connections](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt), [API guide](https://developers.openai.com/api/docs/guides/tools-connectors-mcp). Current documented surfaces distinguish local desktop/Codex transports from hosted connections and describe Secure MCP Tunnel as an alternative to public exposure. Recheck availability for Rohan's account at implementation time. Local transport still discloses returned text when a hosted model consumes it. No server, tunnel or personal-data disclosure was enabled here.

## Run and recovery boundaries

`scripts/import_notion_capture.py <capture>` previews and validates an entire supported capture without DB writes. Import requires `--import-snapshot <digest> --account-key <local namespace> --policy-version <selected policy>` and a separately migrated `LI_DATABASE_URL`. Run with the installed backend environment (or its uv project), and ensure `backend/src` is importable. Import outputs aggregate dispositions and opaque account/batch IDs, not personal text. Do not run against personal captures until the intended policy and runtime vault location are selected. A synthetic passing journey does not authorize archive deletion or prove backup restoration.

Migration 000004 adds retained document columns/index/outbox to the existing scaffold; 000005 adds derived artifact lineage. No existing migration was rewritten. Downgrade drops retained data and is for explicitly disposable tests; real rollback uses a verified backup. Full erasure, backup pruning/restore journal and cryptographic storage checks remain required before personal release. Exclusion is implemented as loss of eligibility, not described as physical erasure.

## Verification record

**Later execution supersedes this historical baseline:** see [the autonomous checkpoint](AUTONOMOUS_ENGINEERING.md) for PostgreSQL18.7 verification, additional worker audit fixes, migrations006–008, identity/processing/recovery, typed statements, web UI and MCP work. The 284-test PG17 count and unimplemented-component list below describe the earlier checkpoint. They are not the current project state. Personal release, full erasure and independent encrypted recovery still require their own acceptance evidence.

Tests use synthetic captures and a new disposable PostgreSQL 17 database on local loopback. PostgreSQL 18 remains the release baseline; a 17 pass does not prove every release-runtime version. No personal data was read or uploaded for this implementation.

- Python **3.13.18**, locked backend environment. With `LI_TEST_DATABASE_URL` pointed at the verified disposable target and `LI_ALLOW_DESTRUCTIVE_DB_TESTS=1`, `python -m pytest -q -rs -p no:cacheprovider --tb=short` completed: **284 passed, 2 skipped, 16 subtests passed** (333.16 seconds).
- Skips: SQLite variant of the real row-lock document concurrency test, and the old `test_core_db_jobs_c1_worker.py` placeholder. Actual PostgreSQL migration/claim tests and the new multi-session stale-attempt/concurrent-import tests ran. The old placeholder is not an accepted gate.
- Two warnings concern FastAPI/OpenTelemetry and Starlette/httpx deprecations. No package upgrade was introduced to suppress them.
- Focused worker changes also passed 20 affected tests after tightening pending-job completion. `mark_job_done` now requires a claimed running job/token/live lease for a new completion; terminal no-op reads remain unchanged. Synthetic terminal fixtures were updated to claim first rather than rely on fake pending completion.
- `git diff --check` passed. Document links were checked. Worker service SHA-256 after the final completion change was `A19C290A9A39C1ACBA54838EDBA6E98BD79D75D13A34DC4481555ECF0AF13B27`; repeated reads found it stable after the earlier concurrent edits. Tests prove the observed file state, not protection against future edits.

The final same-transaction invalidation flush refinement was additionally checked by rerunning `tests/integration/test_durable_documents.py` with the same disposable PostgreSQL environment: **11 passed, 1 skipped** (31.49 seconds), including the `autoflush=False` rejection case. No web build/browser journey, private import, PostgreSQL 18 run, provider/model inference, encrypted backup restore or full erasure rehearsal is claimed. Those remaining gates are intentional and must not be represented as completed by the full test count.
