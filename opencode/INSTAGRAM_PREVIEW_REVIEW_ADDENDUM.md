# Instagram final preview code review addendum

**Queue item:** `Q-IG-003`  
**Date:** 2026-11-29  
**Reviewed:** current `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`, and `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`.

## Scope and method

Static review only. I did not inspect or enumerate `Data/`, execute the script, run tests, edit code, or add tests. No runtime output was observed; every finding below is derived from the current source and the plan. No personal content is quoted.

This addendum supersedes the still-open items in `opencode/INSTAGRAM_PREVIEW_CODE_REVIEW.md` after Codex's fixes. The earlier review's C1–C8 dispositions are recorded below; only defects that remain open are listed as findings.

## Still-open confirmed defects and gaps

| ID | Area | Finding | Impact | Suggested fix |
| --- | --- | --- | --- | --- |
| A1 | Reconciliation / count semantics (C6) | Diagnostics are still only `{category, code}` (`instagram_json.py:161`, `:172`, `:208`, `:212`, `:271`, `:274`, `:339`, `:343-345`, `:392`, `:395`, `:400`, `:410`, `:417`). There is no per-file manifest with relative path, byte size, SHA-256, parser version, and attempted/accepted/skipped/failed counts required by the plan (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:42`, `:63`, `:89-91`). `records` is incremented before validation for messages (`:216-219`), actions (`:276-279`), comments (`:347-355`), and collections (`:398-401`). | A failure cannot be located or reconciled, and `records` means attempted rows rather than accepted records. The aggregate preview cannot yet support the full-preview reconciliation gate. | Add a manifest keyed by relative path with parser/policy versions, byte size, hash, and explicit attempted/accepted/skipped/failed counts. Either increment `records` only after validation or rename the field to make attempted semantics explicit. |
| A2 | Saved-collection status semantics | `collection_counts` has no counters for `invalid_item`, `missing_label_values`, or `unknown_media_shape` (`:378-385`), although those cases append diagnostics (`:400`, `:410`, `:417`). `saved_collections.status` is `partial` only for `invalid_post_urls` (`:487-491`). | A list containing a non-dict item, missing `label_values`, or malformed `Media.dict` can produce `status: available` in the category summary while diagnostics are non-empty. Invalid or skipped entries are invisible in the counts. | Add the missing counters, include all invalid/skip conditions in the category status, and separate attempted from accepted entries. |
| A3 | CLI output transaction | `_write_private()` stages one temporary file per output and replaces them sequentially (`instagram_export_preview.py:18-34`). `finally` removes remaining temporary files only; there is no staged directory, completion marker, or versioned output set. | A failure after the first `os.replace()` can leave a mixed set of old and new private outputs. Prior results are overwritten silently. Codex already lists true transaction-wide replacement as remaining hardening (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:99`). | Stage the complete output set in a new private directory and commit it as one operation, or use versioned filenames plus a completion manifest before any target is replaced. |

## Scope notes that are not new defects

- **Collection membership identity:** Within one export, collection members are matched by normalized post key against saved posts (`instagram_json.py:429-436`), no membership time is fabricated (`:402-406`), `saved_post_library[].collection_source_selectors` receives the collection root selector (`:450-451`), and `saved_collections[].members[]` carries the member-specific selector (`:437-440`). Cross-export collection rename/merge remains a later full-preview gate because there is no provider collection ID (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:67`, `:99`); it is not a defect in this aggregate preview.
- **Safe local output boundary:** The in-repo destination guard uses resolved paths and allows only ignored `Data/` for in-repo output (`instagram_export_preview.py:47-52`), and each file is written through a temporary file before replacement (`:18-34`). The remaining output issue is A3, not a privacy leak. External destinations remain operator-selected by design.
- **Path and media hardening:** Root containment and regular-file checks are present (`instagram_json.py:36-42`). Symlink races and media availability inventory remain later hardening/full-preview work (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:79`, `:91`, `:99`), not new defects in this read-only aggregate preview.

## Disposition of C1–C8 from the earlier review

| ID | Disposition | Current evidence | Note |
| --- | --- | --- | --- |
| C1 | Resolved | `_window()` parses ISO strings with `datetime.fromisoformat()` before `min()`/`max()` (`instagram_json.py:138-142`). | Mixed exact-second and millisecond windows now order correctly. |
| C2 | Resolved | Profile parsing checks `dict`/`list` shapes before `.get()` and catches expected read errors (`instagram_json.py:165-174`). | Malformed profile shapes no longer abort the run. |
| C3 | Resolved | Message parsing tries `timestamp_ms`, then `timestamp` seconds, with separate counters (`instagram_json.py:226-232`). | Seconds-only messages are no longer invalid by default. |
| C4 | Resolved | Saved-library sort validates `int` timestamps before sorting (`instagram_json.py:497-501`). | Mixed-type saved timestamps no longer raise during output preparation. |
| C5 | Resolved | Global status is derived from diagnostics plus every category status (`instagram_json.py:502-509`). | Absent or unreadable categories now keep the global preview from reporting clean `available`. |
| C6 | Still open | Diagnostics remain `{category, code}`; no manifest; attempted/accepted semantics remain ambiguous (`instagram_json.py:161`, `:216-219`, `:276-279`, `:347-355`, `:398-401`). | See A1. This remains the full-preview reconciliation gate. |
| C7 | Resolved for the current aggregate preview | Bounded message glob via `islice()` (`:176-178`), total-byte budget (`:21`, `:179-184`), root containment and regular-file checks (`:36-42`). | Symlink races remain later hardening per the plan, not a C7 regression. |
| C8 | Partially resolved | CLI catches expected preview/write errors and prints a redacted JSON error with exit code 2 (`instagram_export_preview.py:45-61`); per-file temporary writes are atomic (`:18-34`). | Structured failure reporting is fixed; transaction-wide output replacement remains open as A3. |

## Fixture-spec correction record

The queue named three Q-IG-002 spec slips. Slip (1) was already corrected during Q-IG-002 and was rechecked here: `saved_post_library[].collection_source_selectors` names the collection root selector, while member-specific selectors are under `saved_collections[].members[]`. This addendum records that verification.

The two remaining slips were corrected in `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`:

1. Diagnostics are described as `category` and `code` only; `status` belongs to category summaries.
2. Each synthetic `Media.dict` entry now has one URL. The two media references are two entries, and expected collection counts were reconciled: `media_references: 2`, `valid_post_urls: 1`, `invalid_post_urls: 1`, `matching_saved_posts: 1`.

## Checks not run

No script, test, formatter, build, install, migration, server, network call, branch, commit, or push was run. No `opencode/archive/`, `Docs/`, application code, dependency, architecture, or decision change was made.
