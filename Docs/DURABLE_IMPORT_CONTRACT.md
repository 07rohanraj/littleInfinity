# Durable import contract and implementation slices

**Prepared:** 12 December 2026. **Status:** detailed technical proposal for synthetic implementation and review. This extends the chosen PostgreSQL/modular direction. It does not apply a migration or enable personal-data processing in OpenCode. The earlier authorization to preserve the named exports remains valid. Consequential retention and identity ambiguities remain visible rather than silently resolved.

Read with [the master plan](PROJECT_MASTER_PLAN.md), [retention design](DATA_AND_RETENTION.md), [Notion mapping](NOTION_ADAPTER_DESIGN.md), [capture results](PERSONAL_EXPORT_CAPTURE_STATUS.md), and [worker correction order](../opencode/archive/OPEN_CODE_FIX_ORDER_2026-12-10.md).

## Findings from the current code

- `domain/records.py` represents events and collection snapshots. A Notion page needs a document type; using a message event would invent an occurrence and speaker.
- The vault scaffold migration associates `source_records` with one batch and gives evidence a selector/checksum but no retained content. These are insufficient for revisions, repeated observations, or reading after inbox removal.
- Its unique record key has a nullable account. Import identity must always have a resolved local account namespace; missing account metadata must not allow repeated records to evade the constraint.
- SQLAlchemy models currently cover jobs and health pings, while the migration also creates vault tables. Implement mappings against the actual migrated schema rather than creating another competing set of tables.
- OpenCode has now added claim tokens and a unique health-ping job key. Its latest handoff reports synthetic passes, while PostgreSQL race proofs and diagnostics review remain open. Do not rely on the older claim that no fencing implementation exists.
- The private SQLite stores preserve source bytes; their indexed rows are derivatives with different granularities. Instagram JSON rows, WhatsApp candidate spans and CSV rows are not already canonical personal facts.

## 1. Input and trust boundary

Introduce a source reader interface in `ingestion/` with file inventory, bounded byte streaming and stable input-unit selectors. Folder, ZIP and SQLite capture readers implement this interface. An adapter consumes the interface, never a database-specific cursor or an arbitrary filesystem path supplied by a source field.

For capture input, open SQLite explicitly read-only, allowlist the known schema and parser versions, reject unfinished stores, and validate chunk order, lengths, reconstructed SHA-256 and size limits. Do not execute SQL from input values, load extensions, follow database-supplied external paths or trust integrity/verified labels alone. The labels indicate the original capture check, not protection from later alteration. Take a stable read transaction and bind the preview to a digest of that snapshot's manifest and consumed bytes. If the capture is being written, wait or obtain a consistent snapshot; do not assume filesystem immutability.

Reject path traversal, links outside the selected root, ambiguous duplicate ZIP members and decompression beyond explicit limits. Current preservation stores can contain such names as inert evidence; import readers must not extract them to disk. Nested ZIP boundaries and member ordinals are part of selectors. A failure must identify an opaque unit ID and safe error code without printing its name/content.

## 2. Identity, bytes, interpretation

Maintain three distinct concepts:

| Concept | Stable meaning | Change behavior |
| --- | --- | --- |
| Source object | A page, source message or observation within a source/account namespace | Keeps its internal UUID through renames, new exports and parser changes when source identity is established |
| Evidence revision | Exact retained source bytes/selected fields with source selectors, attribution and versioned transformations | Changed bytes create a revision; unchanged bytes reuse retained content under the same policy |
| Derived record | Validated document, event, table-row observation or measurement from evidence | Rebuildable for a specific evidence revision, parser and policy version; corrections remain separate |

Database constraints, not process-local lookup alone, arbitrate duplicate identities. On uniqueness conflict, compare the canonical request before returning an existing result. A matching key with different source/account/type is a conflict. A parser version change is a new derivation, not a new person/page. Explicit key-alias migrations map improved source keys onto existing object UUIDs; collisions need review.

Use a non-null local account namespace even when the provider account ID is unknown. Never collapse two accounts because their display names match. Content hashes deduplicate retained bytes only; they do not establish that two messages or people are the same. Two identical repeated messages can be two occurrences.

Where a reliable provider ID is absent, use an export-scoped occurrence key and retain ambiguity across exports. Fingerprint plus duplicate ordinal can make the *same snapshot* repeatable; it cannot safely match edits or prove continuity between snapshots. A revised CSV row or WhatsApp line stays separate until a supported mapping or correction links it. Do not claim cross-export deduplication for these cases.

## 3. Proposed additive persistence delta

Reconcile these responsibilities with the existing scaffold; names below describe contracts and may reuse existing tables. Do not alter an already-applied migration to implement this proposal.

| Responsibility | Required fields and constraints |
| --- | --- |
| Source identity | Non-null account UUID, source family, key scheme/version, source key; unique account + family + key scheme + key; internal UUID stable |
| Input units | Batch ID, hierarchical selector/member ordinal, byte count/digest, format, reader version, terminal disposition; unique batch + input-unit key |
| Evidence content | Content ID, policy/security scope, digest, byte length, encoding/type, retained bytes or verified private blob reference; digest deduplication restricted to a compatible scope |
| Evidence revisions | Object ID, revision digest, source metadata, attribution/time precision, evidence content reference; unique object + revision digest + retained-field policy version |
| Observed-in-batch | Batch + evidence revision + input selector; many batches may observe one revision; no destructive reassignment of an object's first batch |
| Derived records | Record UUID, kind, evidence revision, canonical/parser version, policy epoch, validated source extension; uniqueness over evidence revision + derivation identity/version |
| Documents | Derived record ID, title/body evidence references, MIME/format, source-declared dates or unknown, parent/link references with resolution state |
| User corrections | Target object/field, correction version, replacement or rejection state; deterministic precedence over generated derivations |
| Dependencies | Parent evidence/record/correction revision, child derivative, method/version and validity state; supports later rejection/deletion propagation |

Keep source text and canonical records in PostgreSQL under the existing architecture. Optional retained media uses private content-addressed files. Decide and measure text-size limits with synthetic large documents before using a blob fallback. Do not retain several full copies for each index or each import. Full original revision retention is subject to policy and deletion; revision history must not become a mechanism for keeping erased content.

The v3 canonical extension adds `document` and `table_row_observation` without changing v1/v2 parsing. Define a discriminator, evidence references, source identity, original/normalized text mapping, attribution, privacy scope and unknown-time behavior. A phone measurement fixture must fit the envelope even if measurement persistence ships later. No unvalidated catch-all JSON: source extensions have adapter/version-specific validation and unknown-field preservation in evidence.

**Implementation update (13 December 2026):** `domain/records.py` now accepts `schema_version: 3` with `document` and `table_row_observation` records, while `event`, `document` and `table_row_observation` are supported in v3; collection snapshot/membership remain v2-only. v1/v2 dispatch, evidence-link invariants and unknown-version rejection remain intact. Documents preserve `original_text` and normalized `content` and validate UTF-8 text, BOM-normalized equality and the supported text media types without borrowing adapter-candidate identity limits. Table rows preserve ordered headers/cells, explicit row numbers, optional validated page IDs and typed measurements with explicit units and optional windows. Known measurement windows are ordered by parsed dates/instants; reversed or structurally incompatible bounds are rejected, while unknown bounds stay explicit. Oversized measurement integers fail validation instead of raising an unexpected overflow, and source extensions reject non-finite numeric values so retained metadata remains valid JSON. `tests/fixtures/synthetic/canonical_bundle_v3.json` (mirrored at `contracts/examples/canonical_bundle_v3.json`) proves a Notion document, a phone measurement row, a source task row and an Instagram event coexist as different kinds. A pure Notion CSV-to-v3 row mapper (`canonical_table_rows`) now exists using a validated base record and preserves cells without inferring dates or metrics; versioned row-fingerprint/occurrence helpers support rows without explicit page IDs without replacing them, and a candidate identity helper prefers an explicit page ID before falling back to fingerprint plus occurrence. A non-persistent table plan exposes linked/unlinked/duplicate counts and rejects repeated explicit page IDs. Persistence, reconciliation, end-to-end typed CSV import and measurement aggregation remain unimplemented.

## 4. Source mapping and unresolved semantics

| Source | Object and navigation identity | Rules that prevent silent data loss or false facts |
| --- | --- | --- |
| Notion Markdown | Account + validated page-ID suffix; document revision from retained bytes | Preserve short/empty pages, Unicode and Markdown. Folder nesting is export organization, not automatically a confirmed semantic parent. Resolve links using parsed/decoded targets and verified IDs; keep missing/ambiguous references explicit. No title-only merges or filesystem creation-time inference. |
| Notion CSV | Explicit validated source ID when available; otherwise snapshot + row ordinal/fingerprint | Preserve ordered headers including duplicates, ragged rows, original values and CSV bytes. Count row dispositions separately. Confirm a page link before attaching row properties to it. Header-only tables remain represented. |
| ChatGPT | Account + conversation ID + node/message ID with validated namespace | Preserve all tree branches and structural nodes; source current-node pointer chooses a branch view, not a deletion rule. User/assistant roles remain separate. Internal reasoning stays excluded from ordinary memory extraction. Source hidden/deleted flags govern projection, never silently disappear from reconciliation. |
| Instagram | Follow the existing Instagram adapter specification | Separate like/save/comment/message semantics and creator/other/user text. Keep comments with unknown target; never invent authorship or dates. Generated analysis reports are not independent source evidence. |
| WhatsApp | Chat export scope + candidate span until reliable message IDs exist | Preserve system messages, multiline text and original spans. Validate boundary parsing against source examples before calling spans messages. Date order/timezone remain unknown until established. Chat title/contact card alone does not identify the owner. Missing-media notices do not imply attachment bytes were exported. |
| Google Takeout | Service/account namespace + service record ID when supported | Each service has its own adapter. Preserve repeated representations as evidence until identity is proved. Photos sidecars do not preserve visual content. Mail plain/HTML alternatives are one message's representations, not two independent statements. |
| Phone | Package/device scope + source record identity/window | Confirm units, timezone, event type, foreground/background and daily totals before aggregating. Overlapping histories and aggregates must not be summed together. Installed apps do not establish active use or endorsement. |

## 5. Transaction, resume and privacy contract

An import plan binds account, exact unit manifest, retained-field policy, mapping/parser/canonical versions and policy epoch. Existing owner authorization can be reused for an unchanged scope; it is not a requirement to ask for confirmation on every record. Changed scope or bytes requires a fresh plan, not silent continuation under the old digest.

Process bounded chunks. Inside each commit transaction, lock/check the shared policy guard, confirm the live attempt token and lease, reject cancellation, upsert identity/revision under constraints, persist effects and outcomes, and advance the checkpoint atomically. A stale worker writes nothing. Privacy mutations use the same guard and lock order (policy scope before job before source objects, with object IDs ordered). A separate pre-commit check without shared locking is insufficient. Retry deadlocks safely and record only redacted codes.

Crash before commit repeats the chunk; crash after commit resumes beyond its checkpoint. A retry must reproduce the same identity/effect keys. The checkpoint binds plan digest and deterministic unit order, never a bare row offset in mutable input. Partial batches can expose only committed, policy-eligible units with a partial-coverage badge. Final publication changes batch coverage state; it does not recreate records.

Committed document-unit replay now verifies the candidate against its original batch observation and retained evidence before returning the terminal outcome. A changed title, identity, adapter/family or preservation-versus-document mapping in the same batch is a conflict. An unchanged retry remains valid after a later batch advances the record revision; it compares the observed revision, not the new active one. Preserved bytes and currently suppressed identities are checked separately. Missing/ambiguous historical observations return `unit_outcome_unverifiable` rather than guessed success and require explicit reconciliation.

The account guard flushes prior already-guarded transaction effects before refreshing ORM state, including when application sessions disable autoflush. Unit/record/cursor and identity-policy/accepted-edge reads refresh mutable cached state after acquiring their guards. A lock alone does not refresh an ORM identity map. Regressions cover discarded corpus increments, duplicate latest revisions, cursor rewind, stale policy eligibility and owner reacceptance across independent sessions.

Newer source revision does not erase user correction. Rejected interpretations immediately become ineligible and invalidate every dependent conclusion; usable generated interpretations need no per-item approval. Deletion removes retained content and derivatives according to the selected erasure mode, with restore enforcement. If the owner chooses minimal deletion metadata, retain only the permitted locator needed to prevent resurrection. If total erasure removes that locator, do not promise automatic suppression on a later deliberate reimport.

## 6. Reconciliation and acceptance

Every discovered unit has exactly one terminal disposition: imported-new, observed-unchanged, conflict/review, excluded-by-policy, unsupported-preserved, empty-preserved, or failed. Attempt events are separate from terminal outcomes. File, record, message, branch and attachment counts have separate denominators; never add them as a single import percentage. Failed or unreadable containers report unknown inner counts.

The Notion pilot must account for all 4,667 Markdown and 136 CSV source files in this snapshot. If CSV typed import is deferred, retain the CSV evidence and state that explicitly. Completion of Markdown search alone is not completion of every source mapping. Counts are baseline expectations; exact digests and unit manifests define a particular plan.

| Synthetic case | Required evidence |
| --- | --- |
| Same batch imported twice and concurrently | One object/revision; two batch observations if distinct batches; no duplicate effects |
| Notion page renamed/moved, same ID | Stable object UUID, new location observation; unchanged text reused |
| Same title, different page IDs; repeated identical messages | Distinct objects/occurrences survive |
| CSV row changes without reliable ID | Ambiguity visible; no invented overwrite of an earlier row |
| Unicode normalization changes string length | Original citation spans still select original evidence, or mapping explicitly unavailable |
| ZIP/capture digest changes after preview | Old plan refused; no mixed-snapshot import |
| A expires, B reclaims, A commits late | A creates zero effects and advances no checkpoint |
| Rejection/deletion while chunk is running | Guard serializes mutation; forbidden content cannot reappear through commit, search or restore |
| Mid-chunk and post-commit crashes | Resume is repeatable and outcome counts reconcile |
| Export/capture disconnected | Retained Notion text and citations still open from PostgreSQL/private blobs |
| Partial corrupt input or oversized chunk | Safe code, bounded memory and disk, prior committed evidence still usable |
| New generated interpretation after correction | Owner correction remains authoritative; dependent stale results suppressed |

### Multi-record unit contract (required before ChatGPT/CSV persistence)

One source unit may produce many records without duplicating the retained unit bytes. The unit is
the exact imported file/shard identified by selector, complete-unit digest and approved manifest
entry. Every derived record carries:

- a stable source kind and source key (not an array position);
- a context key for the conversation/table/tenant scope that disambiguates otherwise equal keys;
- an exact `SourceSlice` binding (unit selector, unit digest, start/end bytes, payload digest);
- a role/branch/status projection only where the source supports it;
- a validated namespaced extension for source-specific detail;
- a derivative/version key so changed mapping or context creates a reviewable revision, not a
  silent overwrite.

The coordinator records one batch observation per unit and a record-level disposition for every
planned record. Replaying a committed unit verifies the manifest, unit digest, slice binding,
context key and mapping version before returning a terminal outcome. A changed unit, slice,
context, role/branch projection or mapping version is a conflict; an unchanged replay remains
idempotent. Checkpoints bind deterministic plan order, never an array offset in mutable input.

ChatGPT shards produce conversation and message records with the source tree and alternate
branches preserved; owner/assistant roles remain projections, not confirmed personal identity.
CSV tables produce table/schema and row observations; cells stay text unless a reviewed field
policy establishes a typed value, and table titles never establish identity. Shared evidence is
deleted or excluded coherently with every dependent record; a record must not outlive the only
retained bytes that support it.

Required synthetic acceptance: multi-conversation shard with BOM/Hindi/emoji and reordered
conversations; duplicate/ambiguous explicit IDs; changed slice/context/mapping replay;
interrupted multi-record checkpoint and resume; input-disconnected reads; shared-container
exclusion/deletion; and proof that no whole shard is copied once per record.

## 7. OpenCode slices and evidence to return

1. `IMPORT-CONTRACT-001`: implement the v3 document/row envelope and synthetic Notion/document/measurement fixtures; maintain v1/v2 compatibility. No persistence change yet.
2. `IMPORT-READER-001`: implement the read-only capture reader against synthetic stores, including corruption, unfinished capture, changed bytes, decompression limit and duplicate-member tests. Support both existing capture schema families explicitly; no table-name guessing.
3. `IMPORT-SCHEMA-001`: reconcile mappings with the scaffold and add additive migrations for identity/revisions/content/batch observations/outcomes. Prove uniqueness including unknown-account namespaces and isolated PostgreSQL upgrade/restore.
4. `IMPORT-COMMIT-001`: implement bounded coordinator/checkpoint, shared privacy guard and fencing with real multi-session PostgreSQL race tests. Finish outstanding worker corrections before enabling this handler.
5. `IMPORT-NOTION-001`: synthetic Markdown plus CSV evidence reader and reconciliation; identity/link ambiguity stays visible. Add exact evidence retrieval after input removal.
6. Return schema diff, input/output examples using synthetic data, exact test commands, failures/skips, disk measurements and acceptance-case matrix. Then complete a focused review against the named real snapshot under existing authorization before any real import run.

The first usable outcome is a searchable retained Notion library. Broader source adapters reuse these contracts. No graph, embedding model or AI extractor is required to prove the import foundation.

## Current acceptance evidence

| Area | Focused command | Current evidence |
| --- | --- | --- |
| Canonical v1/v3 records, windows, extensions, accessors/summary | `pytest tests/unit/test_canonical_records.py tests/unit/test_canonical_v3_records.py -q` | 81 passed, 7 subtests |
| Notion CSV candidates, mapper, fingerprints, identities, plans | `pytest tests/unit/test_notion_csv_adapter.py -q` | 24 passed |
| Canonical validator/diff tools | `pytest tests/unit/test_validate_canonical_bundle.py tests/unit/test_compare_canonical_bundles.py -q` | 4 passed |
| Auth bounds, body limit, cookies, headers | `pytest tests/unit/test_auth_resource_bounds.py tests/unit/test_request_limits.py tests/unit/test_api_security.py -q` | 21 passed |
| PostgreSQL jobs/import/replay/freshness gate | `scripts/run_jobs_postgres_gate.ps1 -DatabaseUrl <isolated-url>` | 20 passed, 14 SQLite variants deselected |
| Full backend suite | `pytest tests -q` with isolated PostgreSQL18 and `LI_PG_BIN` | 630 passed, 8 skipped, 23 subtests |

Counts are a snapshot, not release acceptance. Real-data import, source-specific libraries, encrypted recovery and owner release gates remain open.

## Reference checks

**Multi-record byte-binding implementation, 13 December 2026:** `domain/source_slices.py` binds a payload's exact byte interval/digest to an immutable bounded input's selector and complete-unit digest. It hashes a unit once and refuses a slice from changed bytes, another locator or a forged payload. These digests establish byte binding, not identity or authorization; the coordinator must still match the approved manifest. The ChatGPT adapter now emits `chatgpt-conversation-v2` with these references and tracks UTF-8 BOM/separators/multibyte offsets without repeatedly rescanning the entire prefix. Reordering a shard changes provenance locations while source conversation IDs and unchanged payload digests remain stable. Unrepresentable source message timestamps remain in original JSON and become unknown in the projection with a warning. Unknown channel encodings are preserved but cannot enter searchable user projections.

This is not persisted ChatGPT ingestion. Shared retained-unit storage, per-record reconciliation/checkpointing, source-role/branch citation mappings and shared-container erasure handling still need implementation before enabling it. Do not duplicate whole shards per conversation, flatten assistant text into owner statements or use a JSON-array position as record identity. Existing capture parser/version labels are unchanged; the adapter mapping version is separate. Synthetic byte-binding/ChatGPT regression:37 passed, including BOM/Hindi/emoji, changed unit/locator/slice, reordering, timestamp outliers and malformed channels. No original personal input was opened.

SQLite supports read-only opening with `mode=ro`; its `immutable` flag disables locking/change detection and must not be used to pretend a writable file cannot change. See [SQLite URI documentation](https://www.sqlite.org/uri.html). PostgreSQL uniqueness constraints and `ON CONFLICT` provide the database arbitration mechanism; they do not define whether two source records are semantically equivalent. See [PostgreSQL INSERT](https://www.postgresql.org/docs/18/sql-insert.html). These references support implementation mechanics; source identity rules above are project design decisions.
