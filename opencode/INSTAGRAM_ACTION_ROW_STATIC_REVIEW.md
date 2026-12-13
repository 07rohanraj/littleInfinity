# Instagram action-row static review

**Queue item:** `Q-IG-011`  
**Date:** 2026-11-29  
**Status:** Static review for Codex; no application code, fixtures, tests, or private data were changed.  
**Boundary:** Compared the action-row implementation and focused checks against `opencode/archive/WORK_ORDERS/IG-ROW-011.md`, `opencode/archive/WORK_ORDER.md`, the reconciliation decisions in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, and `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`. No `Data/` path was accessed or enumerated. No parser, CLI, test, formatter, build, install, migration, network call, branch, commit, or push was run.

## Summary

- No concrete privacy leak was found in the action-outcome payloads or CLI stdout.
- The core contract points are present: scoped phase/status, separate ledgers, null unknown counts, ledger independence for likes/saves versus saved collections, `partial`/`incomplete` status only, inventory-only manifest, and no completion marker.
- Four findings can affect correctness or user trust: one warning-count mismatch, one unavailability-reason ordering issue, one unrepresented malformed nested-media case, and focused coverage gaps. One stale plan statement is recorded separately for Codex documentation follow-up.

## Findings

### 1. `unknown_time` can be counted without a corresponding outcome warning

**Type:** Correctness / reconciliation mismatch.  
**Severity:** Medium.

For a liked or saved row, the adapter increments `warning_counts["unknown_time"]` as soon as the action timestamp is invalid (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:614-619`). If the row then fails because its post URL is invalid, the emitted failed outcome is built without `warnings=warnings` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:622-637`), while eligible outcomes do include those warnings (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:642-655`). `reconciliation.json` copies the global counter into `warning_counts` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:1062`) but its `outcome_counts` only reports `attempted` and `unavailable_file` (`:1063-1066`).

A reader therefore sees an `unknown_time` warning in the reconcile report that cannot be traced to any outcome. The focused tests do not catch this because the core invalid-URL rows have valid timestamps (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/likes/liked_posts.json:15-20`) and the invalid-time case uses only valid URLs (`tests/unit/test_instagram_action_rows.py:239-266`).

**Impact:** The warning ledger is not attributable to emitted outcomes, which can mislead a review that uses outcomes as the row-level oracle. Codex should decide whether a failed row should carry `unknown_time` or whether the global counter should only include warnings on emitted rows.

### 2. Broken-symlink unavailability can be reported as `absent`

**Type:** Correctness / reason-code accuracy.  
**Severity:** Medium.

`_unavailable_reason` calls `path.exists()` before it consults the manifest entry (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:315-332`). A broken symlink returns `False` from `exists()`, so the function returns `"absent"` even when inventory marked the entry `path_escape` or `non_regular` (`:130-139`). `_read_json` separately rejects non-regular files (`:195-197`), but its error is never reached in this path because the wrong reason has already been selected.

This conflicts with the action-row contract's requirement for a redacted reason code for unavailable files and with the plan's distinction between absent, unreadable, non-regular, and path-escape files (`opencode/archive/WORK_ORDERS/IG-ROW-011.md:12`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:94`).

**Impact:** An operator could "fix" the wrong problem by restoring a missing file when the actual issue is a symlink or non-regular source entry. The row counts remain null, so the failure is not silently counted as zero, but the reason is misleading.

### 3. Malformed nested collection media shape has no outcome and no reconciliation count

**Type:** Completeness / count transparency.  
**Severity:** Medium.

For a `Media` field whose `dict` is not a list, the adapter increments `collection_counts["unknown_media_shape"]` and appends a diagnostic, then skips the nested loop (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:860-867`). That counter is not carried into `reconciliation.json`, which reports category ledgers, candidate counts, warning counts, outcome counts, and unavailable files but no `unknown_media_shape` field (`:1043-1082`). The aggregate summary does mark collections `partial` for this counter (`:965-972`), but there is no row-level outcome or nested-ledger entry explaining what was not attempted.

The synthetic map already identifies the non-list `Media.dict` branch as unexercised (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:88`), and every synthetic collection fixture has a well-formed `Media` list with two entries (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json:8-22`).

**Impact:** A nested denominator can appear complete while a malformed container was silently excluded from the nested ledger. This weakens the claim that every relevant nested row has been accounted for.

### 4. Focused checks do not cover several required unavailability and observed-zero branches

**Type:** Completeness / verification gap.  
**Severity:** Medium.

The five focused tests cover core ledgers, absent and wrong-shape likes, JSON `null` roots, one invalid-time case, and CLI private outputs (`tests/unit/test_instagram_action_rows.py:54-297`). They do not cover parsed empty action arrays, invalid JSON, true permission/read failure, oversize files, non-regular files, path escape, non-object rows, wrong-shape saved posts, wrong-shape saved collections, or a second collection with a parent-level failure. The prior fixture map records these as concrete gaps (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:84-91`).

The invalid-time case writes an empty saved-collections array (`tests/unit/test_instagram_action_rows.py:248`) but asserts only saved-library/outcome/warning fields (`:249-266`), not that a parsed empty array produces observed zeros rather than nulls. That is the specific behavior protected by the IG-ROW-012 correction (`opencode/archive/WORK_ORDER.md:12-14`).

**Impact:** High-risk branches are implemented but unproven by the focused oracle. In particular, a regression that turned an observed zero into unknown, or that mislabeled a non-regular/path-escape file, would not be detected by the current suite.

### 5. Plan still lists an outdated private output set

**Type:** Documentation / operating-procedure mismatch.  
**Severity:** Low.

`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:5` says the CLI writes `preview.json`, `manifest.json`, `saved_post_library.json`, `saved_collections.json`, and `both_liked_saved.json`. The current CLI help and implementation list seven outputs, including `outcomes.jsonl` and `reconciliation.json` (`scripts/instagram_export_preview.py:53-55`, `:69-77`), and the focused test asserts both new files exist (`tests/unit/test_instagram_action_rows.py:284-295`).

**Impact:** An operator following the plan would not know that redacted row outcomes and scoped reconciliation are now part of every private output set. This is a Codex-owned document, so it is reported rather than edited.

## Privacy review

No concrete privacy leak was found in the reviewed scope:

- `outcomes.jsonl` fields are limited to the defined schema, and `reason_code` / `warnings` values are fixed strings rather than source values (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:344-384`). The reviewed call sites pass fixed reason codes such as `invalid_item`, `invalid_post_url`, `unavailable_file`, and `missing_label_values` (`:599-611`, `:624-637`, `:800-811`, `:831-842`, `:884-909`).
- CLI stdout prints only the aggregate summary, and caught errors print only the exception class (`scripts/instagram_export_preview.py:78-81`). Summary diagnostics carry category and code, not source text (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:460`, `:470-471`, `:507`, `:576`, `:771`).
- Raw creator captions, usernames, collection names, and URLs remain only in private records (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:661-677`, `:919-925`). The CLI rejects a repository-internal output directory unless it is under ignored `Data/` (`scripts/instagram_export_preview.py:63-68`; `.gitignore:1`).
- No absolute source path is written as the only evidence locator; outcomes use a relative path plus selector and a manifest file-ID checksum reference when a computed checksum exists (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:366-384`).

This is a static conclusion; no parser run or generated private output was inspected.

## Contract points verified statically

- Reconciliation is explicitly `phase: action_rows_only`, status is limited to `partial` or `incomplete`, covered and not-yet-evaluated categories are named, and source-row keys are declared batch-local and non-durable (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:1043-1066`, `:1058`). There is no `reconciled` status path and no completion marker (`:1082`; `tests/unit/test_instagram_action_rows.py:288`).
- Top-level and nested ledgers are separate. An unavailable likes/saves file nulls its top-level ledger and leaves nested structural zeros; an unavailable saved-collections file nulls both ledgers; totals derive independently (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:992-1025`).
- Equation checks use `attempted = eligible + intentionally_skipped + failed` and return `balanced: null` when counts are unknown (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:387-403`).
- The focused tests assert the core counts, ledger independence, JSON `null` roots, unknown-time handling, and private outputs outside the repository (`tests/unit/test_instagram_action_rows.py:54-297`).

## Limitations

- This review did not run the parser, CLI, or tests, so all findings are based on source inspection and existing cited fixtures/tests.
- No architecture decision was made. No `opencode/archive/` file, application code, fixture, or test was edited.
