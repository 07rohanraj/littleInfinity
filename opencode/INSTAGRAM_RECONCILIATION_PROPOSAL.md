# Instagram full-preview reconciliation proposal

**Queue item:** `Q-IG-007`  
**Date:** 2026-11-29  
**Status:** Revised proposal for Codex review; not an architecture change.  
**Basis:** `opencode/archive/INSTAGRAM_IMPORT_PLAN.md` (adapter boundary and “Reconciliation decisions for the full preview”), current `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, and `opencode/INSTAGRAM_PREVIEW_REVIEW_ADDENDUM.md`.

## Scope

This proposal defines an additive full-preview reconciliation contract. It does not change the canonical schema, add dependencies, implement the adapter, or write to PostgreSQL. No private export was inspected, no script was run, and every value below is invented.

The current adapter already has parser/resource constants, redacted diagnostics, category statuses, and collection counters. The remaining reconciliation gap is C6/A1: no per-file manifest, no per-record outcome record, ambiguous `records` semantics, and no complete output-set commit for review (A3). Codex decisions require every discovered file to be inventoried, selected files only to be hashed and parsed, separate top-level and nested ledgers, eligible share-bearing messages, preview-only candidate records, and one verified completion marker.

## Count definitions

- **Source file**: every discovered file plus every expected selected path, identified only by export-root-relative path. Each gets a private manifest entry with relative path, byte size, category, discovery/selection state, and inventory status. Only selected files are hashed and parsed by default; excluded files record `checksum_status: not_computed_by_policy`.
- **Top-level ledger**: selected JSON array elements such as messages, likes, saves, comments, and saved-collection rows. Nested collection media references are not counted here.
- **Nested ledger**: collection media references only. A valid collection row can be eligible while one of its nested members fails; both facts are reported in different ledgers.
- **Attempted**: the parser visited the source row in one ledger. `attempted` is an audit record, not a success state.
- **Eligible**: the row passed validation and selected category policy in the preview. Eligible produces candidate records, not durable IDs or PostgreSQL writes.
- **Intentionally skipped**: the row was valid enough to identify but excluded by an explicit preview policy or versioned deduplication rule.
- **Failed**: the row could not be validated or interpreted; it produces no candidate record and must not be silently treated as a skip.
- **Unavailable file**: a selected file that cannot be read because it is absent, unreadable, oversized, non-regular, or outside the export root. Its row counts are `null`, never zero.
- **Candidate record**: a preview-only record kind with a deterministic source key. It is not a durable ID and does not imply a vault write.
- **Durable import outcome**: a later reconciliation stage with its own equation: `enumerated = newly_imported + matched_or_updated_existing + intentionally_skipped + failed`. It must preserve corrections and detect conflicts across reimports; it is not computed by this preview.
- **Source-row count is not event count**: each ledger reconciles independently; many rows may be skipped or failed; one eligible row may emit an event candidate plus entity candidates; collection rows emit snapshot candidates, while nested members emit membership candidates; a like and a save on the same post remain two event candidates.

## Proposed output set

Write a versioned private output directory and only replace or point the current result set at it after exactly one versioned completion marker is present:

- `manifest.json`: one entry per discovered file and expected selected path.
- `outcomes.jsonl`: one audit line per attempted source row in either ledger, plus file-level unavailable entries.
- `reconciliation.json`: separate top-level and nested ledger totals, candidate counts, invariants, and overall status.
- Existing private preview products, such as saved library and overlap lists.
- `COMPLETE.json`: the single versioned completion marker, written last, containing batch ID, output checksums, parser version, and policy versions. Consumers must verify it before using outputs.

This addresses A3 without requiring a new import schema.

## Per-file manifest contract

Each `manifest.json` entry uses these fields:

| Field | Contract |
| --- | --- |
| `file_id` | Stable batch-local identifier. |
| `relative_path` | Export-root-relative POSIX path; never an absolute inbox path. |
| `category` | `profile`, `messages`, `liked_posts`, `saved_posts`, `saved_collections`, `post_comments`, `reel_comments`, or `unselected`. |
| `discovery` | `discovered` or `expected_selected_missing`. |
| `selection` | `selected_for_preview` or `excluded_by_policy`. |
| `inventory_status` | `available`, `absent`, `unreadable`, `oversize`, `non_regular`, or `path_escape`. |
| `byte_size` | Integer when known; `null` for absent files. |
| `checksum_status` | `computed`, `not_computed_by_policy`, or `unavailable`. Excluded files are not hashed by default. |
| `source_sha256` | `sha256:<hex>` only for selected readable files; `null` otherwise. |
| `parser_version` | Proposed full-preview parser version for selected files, e.g. `instagram-preview-2-proposal`; `null` for excluded files. |
| `policy_versions` | Version IDs for selected files: category, alias, text repair, timestamp, post key, media availability, identity, payload role, and redaction policies. |
| `ledgers` | Separate `top_level` and `nested_media_refs` objects. Each has `attempted`, `eligible`, `intentionally_skipped`, `failed`, and `unavailable_file_rows`. Use `null` when a file was not parsed or cannot be counted truthfully; use `0` only when zero was actually observed. |
| `candidate_counts` | Counts by candidate kind and candidate event type, including `collection_snapshots`, `collection_memberships`, `entities`, and `media_refs`; never durable import counts. |
| `diagnostics` | Redacted diagnostic objects only. |
| `completeness` | `reconciled`, `partial`, `incomplete`, or `excluded_by_policy`. |

Invented selected-file manifest example:

```json
{
  "file_id": "MSG-007",
  "relative_path": "your_instagram_activity/messages/inbox/invented_thread/message_7.json",
  "category": "messages",
  "discovery": "discovered",
  "selection": "selected_for_preview",
  "inventory_status": "available",
  "byte_size": 2048,
  "checksum_status": "computed",
  "source_sha256": "sha256:1111111111111111111111111111111111111111111111111111111111111111",
  "parser_version": "instagram-preview-2-proposal",
  "policy_versions": {
    "category": "selected-categories-2026-11-29",
    "alias": "owner-alias-unconfirmed-v1",
    "text_repair": "latin1-utf8-clear-only-v1",
    "time": "raw-unit-preserve-v1",
    "identity": "selector-fingerprint-v1",
    "payload_role": "authored-shared-boilerplate-v1",
    "redaction": "redacted-diagnostics-v1"
  },
  "ledgers": {
    "top_level": {
      "attempted": 3,
      "eligible": 3,
      "intentionally_skipped": 0,
      "failed": 0,
      "unavailable_file_rows": 0
    },
    "nested_media_refs": {
      "attempted": 0,
      "eligible": 0,
      "intentionally_skipped": 0,
      "failed": 0,
      "unavailable_file_rows": 0
    }
  },
  "candidate_counts": {
    "message_sent_candidates": 3,
    "conversation_candidates": 1
  },
  "diagnostics": [],
  "completeness": "reconciled"
}
```

Invented excluded-file manifest example:

```json
{
  "file_id": "UNSELECTED-004",
  "relative_path": "your_instagram_activity/story_views/invented_story_view.json",
  "category": "unselected",
  "discovery": "discovered",
  "selection": "excluded_by_policy",
  "inventory_status": "available",
  "byte_size": 512,
  "checksum_status": "not_computed_by_policy",
  "source_sha256": null,
  "parser_version": null,
  "policy_versions": null,
  "ledgers": null,
  "candidate_counts": {},
  "diagnostics": [],
  "completeness": "excluded_by_policy"
}
```

Invented unavailable-file example:

```json
{
  "file_id": "MSG-008",
  "relative_path": "your_instagram_activity/messages/inbox/invented_thread/message_8.json",
  "category": "messages",
  "discovery": "discovered",
  "selection": "selected_for_preview",
  "inventory_status": "unreadable",
  "byte_size": null,
  "checksum_status": "unavailable",
  "source_sha256": null,
  "parser_version": "instagram-preview-2-proposal",
  "policy_versions": {
    "redaction": "redacted-diagnostics-v1"
  },
  "ledgers": {
    "top_level": {
      "attempted": null,
      "eligible": null,
      "intentionally_skipped": null,
      "failed": null,
      "unavailable_file_rows": null
    },
    "nested_media_refs": {
      "attempted": null,
      "eligible": null,
      "intentionally_skipped": null,
      "failed": null,
      "unavailable_file_rows": null
    }
  },
  "candidate_counts": {},
  "diagnostics": [
    {
      "category": "messages",
      "code": "unavailable_file_unreadable",
      "selector": "your_instagram_activity/messages/inbox/invented_thread/message_8.json"
    }
  ],
  "completeness": "incomplete"
}
```

## Per-record outcome contract

Every visited source row emits one `outcome: "attempted"` line in its ledger with a terminal disposition. Unavailable files emit one file-level line with `outcome: "unavailable_file"` and `source_row_key: null`.

Required outcome fields:

| Field | Contract |
| --- | --- |
| `outcome` | `attempted` for visited source rows; `unavailable_file` for file-level blocking conditions. |
| `ledger` | `top_level` or `nested_media_refs`; never a combined denominator. |
| `terminal_disposition` | `eligible`, `intentionally_skipped`, or `failed` for attempted rows; `null` for unavailable files. |
| `source_row_key` | `relative_path#json-pointer` plus deterministic occurrence for repeated payloads; `null` for file-level unavailable entries. |
| `relative_path` | Export-root-relative path. |
| `selector` | JSON pointer or declared nested selector. |
| `category` | Source category. |
| `parser_version` | Parser version used for this row. |
| `policy_versions_ref` | Reference to the manifest's policy version object. |
| `source_sha256_ref` | Reference to the manifest entry's file checksum. |
| `deterministic_source_keys` | Preview source keys for candidates where needed; never durable IDs. |
| `payload_roles` | Roles such as `authored_text`, `shared_content`, or `boilerplate`; a share-bearing message remains eligible. |
| `candidate_records` | Empty for skipped/failed/unavailable; list of `{kind, deterministic_source_key, candidate_event_type}` for eligible rows. |
| `reason_code` | Required for skipped, failed, and unavailable outcomes. |
| `redacted_diagnostics` | Code-oriented diagnostics with field names and selectors only. |

Invented outcome examples:

```json
{"outcome":"attempted","ledger":"top_level","terminal_disposition":"eligible","source_row_key":"your_instagram_activity/messages/inbox/invented_thread/message_7.json#/messages/1#1","relative_path":"your_instagram_activity/messages/inbox/invented_thread/message_7.json","selector":"#/messages/1","category":"messages","parser_version":"instagram-preview-2-proposal","policy_versions_ref":"MSG-007.policy_versions","source_sha256_ref":"MSG-007.source_sha256","deterministic_source_keys":["candidate:message:2222"],"payload_roles":["authored_text","shared_content"],"candidate_records":[{"kind":"candidate_event","deterministic_source_key":"candidate:message:2222","candidate_event_type":"message_sent"}],"reason_code":null,"redacted_diagnostics":[{"code":"share_role_separated","field_names":["content","share"]}]}
{"outcome":"attempted","ledger":"top_level","terminal_disposition":"eligible","source_row_key":"your_instagram_activity/saved/saved_collections.json#/0#1","relative_path":"your_instagram_activity/saved/saved_collections.json","selector":"#/0","category":"saved_collections","parser_version":"instagram-preview-2-proposal","policy_versions_ref":"COL-001.policy_versions","source_sha256_ref":"COL-001.source_sha256","deterministic_source_keys":["candidate:collection:4444"],"payload_roles":[],"candidate_records":[{"kind":"candidate_collection_snapshot","deterministic_source_key":"candidate:collection:4444","candidate_event_type":null}],"reason_code":null,"redacted_diagnostics":[]}
{"outcome":"attempted","ledger":"nested_media_refs","terminal_disposition":"failed","source_row_key":"your_instagram_activity/saved/saved_collections.json#/0/label_values/4/dict/1#1","relative_path":"your_instagram_activity/saved/saved_collections.json","selector":"#/0/label_values/4/dict/1","category":"saved_collections","parser_version":"instagram-preview-2-proposal","policy_versions_ref":"COL-001.policy_versions","source_sha256_ref":"COL-001.source_sha256","deterministic_source_keys":[],"payload_roles":[],"candidate_records":[],"reason_code":"invalid_post_url","redacted_diagnostics":[{"code":"invalid_post_url","field_names":["URL"]}]}
{"outcome":"attempted","ledger":"top_level","terminal_disposition":"intentionally_skipped","source_row_key":"your_instagram_activity/likes/liked_posts.json#/2#1","relative_path":"your_instagram_activity/likes/liked_posts.json","selector":"#/2","category":"liked_posts","parser_version":"instagram-preview-2-proposal","policy_versions_ref":"LIKES-001.policy_versions","source_sha256_ref":"LIKES-001.source_sha256","deterministic_source_keys":[],"payload_roles":[],"candidate_records":[],"reason_code":"duplicate_shard_replay_suppressed_v1","redacted_diagnostics":[{"code":"duplicate_source_key","field_names":[]}]}
{"outcome":"attempted","ledger":"top_level","terminal_disposition":"failed","source_row_key":"your_instagram_activity/comments/post_comments_1.json#/2#1","relative_path":"your_instagram_activity/comments/post_comments_1.json","selector":"#/2","category":"post_comments","parser_version":"instagram-preview-2-proposal","policy_versions_ref":"COMMENTS-001.policy_versions","source_sha256_ref":"COMMENTS-001.source_sha256","deterministic_source_keys":[],"payload_roles":[],"candidate_records":[],"reason_code":"invalid_action_time","redacted_diagnostics":[{"code":"invalid_time","field_names":["timestamp"]}]}
{"outcome":"unavailable_file","ledger":null,"terminal_disposition":null,"source_row_key":null,"relative_path":"your_instagram_activity/messages/inbox/invented_thread/message_8.json","selector":null,"category":"messages","parser_version":"instagram-preview-2-proposal","policy_versions_ref":null,"source_sha256_ref":null,"deterministic_source_keys":[],"payload_roles":[],"candidate_records":[],"reason_code":"unavailable_file_unreadable","redacted_diagnostics":[{"code":"unreadable","field_names":[]}]}
```

Redacted diagnostics must never contain raw message text, creator captions, sender or profile names, URLs, absolute paths, media bytes, or raw field values. They may contain category, code, relative path, JSON pointer, field names, and value-omission markers.

## Reconciliation report contract

`reconciliation.json` reports separate totals for each ledger and for the batch. Invariants:

1. For every selected readable file, each ledger with observed rows satisfies `attempted = eligible + intentionally_skipped + failed`.
2. Top-level and nested ledgers are never added into one denominator. A collection row and its media references are counted in different ledgers.
3. For every category, sum of manifest ledger counts equals the count of outcome lines with the same ledger and terminal disposition.
4. Every candidate record has at least one `eligible` source-row ancestor in the matching ledger; no candidate record points to a skipped, failed, or unavailable row.
5. `candidate_counts_by_kind` and `candidate_event_types` count preview candidates only. They are not durable import counts and do not imply PostgreSQL writes.
6. The durable import reconciliation is a separate future report: `enumerated = newly_imported + matched_or_updated_existing + intentionally_skipped + failed`, with corrections preserved and conflicts detected.
7. Files with `inventory_status != "available"` appear in both `manifest.json` and the outcome stream. If their row count is unknown, the corresponding ledger counts are `null`, never zero, and batch status cannot be `reconciled`.
8. Excluded discovered files have `checksum_status: not_computed_by_policy`, `ledgers: null`, and `completeness: excluded_by_policy`; they are inventoried but not hashed or parsed by default.
9. Batch status is `reconciled` only when every discovered file and expected selected path is represented, selected files have computed checksums and reconciled ledgers, all intentional skips have versioned reason codes, no unresolved failures or unknown counts remain in selected ledgers, and exactly one verified `COMPLETE.json` matches the written outputs.
10. Otherwise batch status is `partial` or `incomplete`, with unresolved files and reason codes listed. Incomplete or unreconciled selected files block a clean import decision.

Invented arithmetic example, not from any real export:

| Ledger | Category | Attempted | Eligible | Skipped | Failed | Candidate output |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Top-level | Messages | 5 | 5 | 0 | 0 | 5 `message_sent` candidates, including share-bearing messages |
| Top-level | Liked posts | 3 | 3 | 0 | 0 | 3 `post_liked` candidates |
| Top-level | Saved posts | 4 | 3 | 1 | 0 | 3 `post_saved` candidates |
| Top-level | Comments | 2 | 1 | 0 | 1 | 1 `comment_posted` candidate |
| Top-level | Saved collections | 2 | 2 | 0 | 0 | 2 collection snapshot candidates |
| **Top-level total** |  | **16** | **14** | **1** | **1** | **12 event candidates plus 2 snapshot candidates** |
| Nested | Collection media refs | 3 | 2 | 0 | 1 | 2 membership candidates |
| **Nested total** |  | **3** | **2** | **0** | **1** | **2 membership candidates** |

The arithmetic reconciles separately: top-level `16 = 14 + 1 + 1`; nested `3 = 2 + 0 + 1`. The denominators are not combined. No message is skipped merely because it carries a `share`; shared text is separated into a payload role while the message remains eligible.

## Reviewer verification before inbox removal

The reviewer should run a local, read-only reconciliation check against the versioned output set:

1. Confirm `manifest.json` includes every discovered file and every expected selected path with relative path, byte size, category, discovery, selection, and inventory status. Confirm selected files have SHA-256, parser version, outcomes, and failure details, while excluded files have `checksum_status: not_computed_by_policy` and were not hashed or parsed.
2. Recompute every per-ledger equation from the manifest and outcome stream. Any mismatch or combined denominator blocks reconciliation.
3. Confirm unavailable selected files have `null` row counts, never zero, and that incomplete or unreconciled selected files block a clean import decision.
4. Confirm share-bearing messages remain eligible; authored text, shared text, and boilerplate are separate payload roles; and no entire message is skipped because it contains a share.
5. Confirm collection parent rows and nested media references are reported in separate ledgers, including cases where a parent is eligible while a nested member fails.
6. Confirm candidate records use deterministic source keys and preview-only kinds, with no durable IDs or PostgreSQL writes. The durable import equation is a separate future report.
7. Confirm exactly one versioned `COMPLETE.json` was written last, its output checksums match the written set, and consumers verify it before using outputs.
8. Confirm diagnostics are redacted and that private outputs are inside the operator-selected private directory. Inspect a small local sample of each high-value field via relative selectors while keeping notes and samples outside Git.
9. Only after `reconciliation.json` says `reconciled` should Codex treat the preview as ready for an import decision. Inbox removal remains a separate explicit user decision after retained evidence and backup/restore are verified; reconciliation alone never authorizes deletion.
