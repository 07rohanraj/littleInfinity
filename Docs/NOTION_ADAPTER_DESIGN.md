# Notion as the first contrasting document adapter candidate

**Prepared:** 11 December 2026. **Status:** implementation-ready design for synthetic development, not a decision to import real Notion content. Rohan authorized the previous agent to inspect `Data/` for export planning; that permission does not extend to OpenCode's raw-data access or a durable import. This document records aggregate structure only and contains no page body, title or database row value.

Read with the [export inventory and value plan](EXPORT_VALUE_AND_INGESTION_PLAN.md), [source-neutral architecture](PROJECT_MASTER_PLAN.md), [canonical contract](DATA_AND_RETENTION.md) and [R1a package briefs](../opencode/archive/R1A_TASK_SPECS.md). The first contrasting source can be chosen by Rohan from Notion, ChatGPT or another available export. Notion is a strong **candidate** because it has owner-useful authored notes, a small footprint and a different shape from Instagram activity.

## Observed format and limits

- The available export has **4,667 Markdown pages**, **136 CSV database files** and about **4,356 CSV rows**, about **2.25 MiB** in total. These are files/rows, not unique records.
- Every Markdown filename has a 32-character hexadecimal suffix that can be parsed as a candidate Notion page ID. Directory nesting reaches nine path components. Use the suffix as a source ID only after a synthetic parser check for malformed/duplicate IDs and collision behavior.
- CSV filenames and parent folders lack that suffix; only one CSV has an explicit ID-like column, and 12 have a URL/link-like column. The CSV rows cannot safely inherit a stable page identity from their title or path alone. Treat row-to-page matching as **unresolved** until corroborating structure is found.
- The CSVs contain mixed property names, including title-like, date, status and tag-like fields. Some pages are very short (only 263 Markdown files exceed 1 KiB). Page count alone is not a content-quality measure.
- Export file modification times are not Notion creation/edit times. If source timestamps are absent, the canonical time is unknown. Embedded links may point to non-retained content; the adapter must preserve availability rather than claim a working citation.

## Recommended first slice: Markdown evidence search

Build the first Notion slice as a **document adapter** over Markdown files only. It proves the common source-neutral pipeline accepts authored documents without forcing them into Instagram events or messages. The CSVs still appear in the manifest as discovered and intentionally deferred; a preview must not call the entire Notion export imported.

| Boundary | Proposed contract |
| --- | --- |
| Detect | Verify a bounded sample of Notion-style Markdown filenames/structure and avoid relying on the folder name alone. If a plain Markdown folder has ambiguous identity, return unsupported/ambiguous for review. |
| Inventory | Record every selected Markdown and CSV file, byte size, relative selector, status and digest for selected input. Preserve unknown counts for unreadable files. Do not copy absolute paths into retained evidence. |
| Preview | Count candidate pages, duplicate/malformed IDs, empty or navigation-only pages, link references, discovered CSVs and failed files. Redact titles/body from progress reports. |
| Candidate | `document` source record with stable internal ID, source page ID, original approved Markdown, separately derived searchable text, hierarchy/parent path as provenance, role/owner-review state, source time precision and privacy scope. Keep a namespaced Notion extension for source-specific details. |
| Import | Bind approval to exact file digests, adapter/canonical/field-policy versions and account scope. Persist one approved evidence revision per page, make reimport idempotent and preserve corrections/deletions. |
| Retrieval | Exact text search with source and owner/role filters, original Markdown excerpt and evidence selector. A selected note must reopen after the source folder is disconnected. |

The shared canonical schema currently supports event and collection records but needs a source-neutral **document** kind before this slice can persist. Add it only through a versioned contract and migration with a contrasting synthetic fixture; do not insert a Notion-only `message_sent` event. This is already required by the project's source-neutral design, not a change to the PostgreSQL/modular direction.

For time, prefer a source-declared page creation/edit value when one exists in the selected input; otherwise set time precision to unknown. Never use filesystem timestamps as a stand-in. Store raw Markdown once as evidence; derive normalized search text under a versioned transform. Escape/render Markdown safely in the UI and do not fetch external links automatically. Distinguish a page's own text from quoted or embedded content where the structure makes that possible; do not automatically assert that every sentence is Rohan's belief.

## Second slice: CSV databases and property review

After Markdown search works, preview CSV tables and add typed database-row candidates only when stable identity can be established. A row with an explicit reliable source ID may use it; otherwise use a versioned row fingerprint plus deterministic occurrence number for reimport, with edits and ambiguous matches requiring review. A title match alone never merges a CSV row with a Markdown page. Preserve the original row values under a selected field policy and map only semantically clear properties to common date/status/tag fields. Other properties stay in a validated Notion extension.

**Implementation note (13 December 2026):** `ingestion/adapters/notion_csv.py::canonical_table_rows` now maps verified table rows into validated v3 `table_row_observation` records given a caller-supplied base record and record-ID function. It preserves headers, cells, row numbers and explicit page IDs, clears measurements and never infers dates or metrics. Versioned row fingerprint, zero-based occurrence and candidate identity helpers now exist for rows without explicit IDs; explicit page IDs still take precedence. `plan_canonical_table` returns validated records plus linked/unlinked/duplicate counts and fails closed on repeated explicit IDs. The full identity policy, persistence and reconciliation remain open, so CSV bytes still stay `unsupported_preserved`.

CSV/Markdown overlap is a measurement problem: count candidate matches, confirmed matches, ambiguities and unmatched rows separately. If a page is both a Markdown file and a database row, model one page entity plus a database-membership/property observation only after a confirmed ID/link. Keep the CSV as independent source evidence even when linked; do not double-count it as independent corroboration of the page's claims.

## Synthetic acceptance set

1. A plain Markdown folder and a Notion-shaped folder are distinguished structurally; ambiguous format returns review, not forced parsing.
2. Two pages with the same title but different IDs remain distinct; one page moved/renamed across exports keeps its internal ID and correction.
3. Malformed/duplicate page ID, unreadable file, path traversal/link escape and changed bytes after preview fail closed with redacted outcomes.
4. Original Markdown, normalized text and an evidence span round-trip; emoji, mixed scripts and length-changing normalization do not point to the wrong quotation.
5. A Markdown page and CSV row with the same title remain separate until a verified source identifier links them. A changed row does not silently overwrite a corrected item.
6. Import twice yields no duplicate page; disconnect source and search still opens retained evidence; exclusion/delete removes it from search and queued enrichment.
7. Reconciliation distinguishes selected Markdown, deferred CSV and unreadable files. It never labels an incomplete export as fully imported.

**Implementation order:** `IG-CONTRACT-024` source-neutral document extension → `IG-DB-025` schema migration → `JOBS-001` safe worker → `IG-IMPORT-026` common persistence → `INTAKE-001` shared folder/ZIP reader → Notion Markdown adapter → CSV identity review. The first four gates may be developed with synthetic documents now. Real Notion sample mapping and retained-field policy are a separate owner-scoped step. OpenCode can use this design without a separate agent acceptance gate to start synthetic contract tests.
