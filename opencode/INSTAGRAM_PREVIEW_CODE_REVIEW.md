# Instagram preview code review

**Queue item:** `Q-IG-001`  
**Date:** 2026-11-29  
**Reviewed:** `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`.

## Scope and method

Static code review only. I did not inspect or enumerate `Data/`, execute the script, run tests, or change code. No runtime output was observed; every finding below is derived from source and the plan. No personal content is quoted.

## Summary

The preview is appropriately narrow: it prints aggregate diagnostics and keeps creator text, URLs, and source selectors in separately written private JSON files. Source reads are contained to the export root and in-repo private outputs are constrained to `Data/`.

Before relying on its diagnostics or expanding it into the full preview gate, Codex should fix the confirmed correctness and failure-reporting issues below. In particular, UTC windows can be ordered incorrectly, some malformed or mixed shapes can abort the whole run, message timestamps only support one unit, and an absent category can still produce a global `available` status.

## Confirmed defects and gaps

| ID | Area | Finding | Impact | Suggested fix |
| --- | --- | --- | --- | --- |
| C1 | Correctness | `_window()` takes `min()`/`max()` of ISO strings (`instagram_json.py:120-121`). `datetime.isoformat()` omits fractional seconds when microseconds are zero but includes them otherwise, so `2026-01-01T00:00:00Z` sorts after `2026-01-01T00:00:00.500000Z`. Used for actions (`276`), comments (`329`), and messages (`352`). | `first_utc` and `last_utc` can be wrong when a category mixes exact-second and millisecond values. | Keep `datetime` objects or fixed-width ISO strings with `.ffffff` during comparison, then format only after min/max. Store normalized UTC per record where private outputs need it. |
| C2 | Correctness / failure handling | Profile parsing assumes `users[0].get("string_map_data", {})` is a mapping (`instagram_json.py:141-146`). A malformed list/string value raises `AttributeError`; the handler catches only `OSError`, `ValueError`, and `JSONDecodeError` (`147-148`). | One malformed profile shape aborts the full preview instead of producing a redacted diagnostic. | Add `isinstance(..., dict)` checks before `.get()`, or catch `AttributeError`/`TypeError` in the same diagnostic path. |
| C3 | Correctness | Message time parsing reads only `timestamp_ms` with `milliseconds=True` (`instagram_json.py:194`). The plan requires both `timestamp` seconds and `timestamp_ms`, with the source time field preserved (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:42`, `:68-69`). | Seconds-only message records are counted as `invalid_time` and omitted from the message window. | Try `timestamp_ms` first, then `timestamp` with `milliseconds=False`; record which field was used and retain the raw integer. |
| C4 | Correctness / failure handling | `saved_library.sort()` uses raw `item["saved_at_seconds"] or 0` (`instagram_json.py:364`), populated from unvalidated `item.get("timestamp")` (`265`). `_utc()` accepts only positive `int` (`50-52`). | A non-integer or mixed-type timestamp in a saved row can raise `TypeError` after parsing and abort output. | Sort by the normalized UTC value returned by `_utc()`, or by a validated integer with an explicit fallback; keep the raw value only as evidence. |
| C5 | Failure reporting / status | Global status is `partial` only when `diagnostics` is non-empty (`instagram_json.py:344`). Absent action/comment files set per-category `status: absent` (`277-280`, `330-333`) but append no diagnostic, so the global status can remain `available`. | The screen could be read as a clean preview while expected categories are absent. This conflicts with the plan's coverage warning (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:14`, `:32`) and the reviewed preview wording that absence is not zero activity. | Derive global status from every category status; add explicit `absent`/`unreadable` summary fields or diagnostics. Reserve `available` for all expected categories being readable. |
| C6 | Failure reporting / reconciliation | Diagnostics contain only `category` and exception class name (`instagram_json.py:147-148`, `:175-176`, `:232-234`, `:298-300`). There is no per-file manifest with relative path, size, SHA-256, parser version, and attempted/accepted/skipped/failed counts required by the plan (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:36`, `:56`). `records` also includes invalid items because it is incremented before validation (`184`, `:187`). | Failures cannot be located or reconciled; count semantics are ambiguous. | Emit structured diagnostics with `relative_path`, `category`, `code`, redacted reason, parser version, and counts. Separate attempted/accepted/skipped/invalid counts per file and in the summary. |
| C7 | Resource limits | There is a per-file size cap (`MAX_JSON_BYTES`, `instagram_json.py:18`, `:34`) and a message-part cap (`19`, `:153`), but `json.load()` materializes whole files (`36-37`), the part limit is checked only after full glob enumeration (`152-154`), and there is no total-byte/record budget or regular-file check. | Many near-limit files can exhaust memory; globbing can scan an oversized tree before rejecting it; a FIFO or special file could block on `open()`. | Add an aggregate byte/record budget, count files during bounded traversal, reject non-regular files and symlinks outside the root before reading, and consider streaming or a lower per-file cap. |
| C8 | Failure reporting / CLI | The script calls `preview_export()` and writes files without exception handling (`instagram_export_preview.py:23-40`). Any of C2-C4 or a path-limit error surfaces as a Python traceback. | Operator sees an unstructured failure rather than a redacted diagnostic, and partial output files may remain. | Catch expected preview errors in `main()`, print a structured JSON error with exit code 2, and write outputs atomically only after a complete parse. |

## Privacy findings

- The stdout summary is aggregate-only: counts, windows, statuses, parser version, and exception class names. No caption, sender name, profile name, URL, or raw message text is printed (`instagram_json.py:341-363`; `instagram_export_preview.py:40`).
- Private outputs intentionally contain creator captions, usernames, URLs, raw timestamps, and source selectors (`instagram_json.py:256-270`, `:336-340`; `instagram_export_preview.py:31-39`). The CLI rejects private-output paths inside the repository unless under `Data/` (`instagram_export_preview.py:25-30`), matching the plan (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:5`, `:64`).
- Text repair preserves the original and normalized forms and flags the transform (`instagram_json.py:40-47`, `:98-102`, `:266-269`), matching the plan's non-destructive rule (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:68`).
- Owner matching is labelled as a current-name candidate only (`instagram_json.py:146`, `:204-209`, `:351`), so the preview does not claim confirmed authorship.

No confirmed privacy leak was found in stdout. Private-output handling still needs hardening; see below.

## Path-safety findings

- `_read_json()` resolves the candidate path and rejects escapes from the export root before reading (`instagram_json.py:30-33`). Source selectors retain relative paths only (`259`, `:269`).
- The CLI's in-repo output guard uses resolved destination paths (`instagram_export_preview.py:25-30`).
- No confirmed path-traversal defect was found in the reviewed read path.

Remaining path issues are hardening rather than confirmed defects: symlink races between `resolve()` and `open()`, special-file reads (C7), and a `Data/` symlink or an external output directory that falls outside the guard's intended privacy boundary.

## Future hardening ideas (not required for the current narrow preview)

1. Give private outputs restrictive file permissions, atomic replace, and parser-version/date in filenames; avoid overwriting prior results silently (`instagram_export_preview.py:31-39`).
2. Canonicalize stored post URLs for matching while preserving the original URL only in private evidence; strip userinfo and tracking query parameters (`instagram_json.py:105-117`, `:256-269`).
3. Add explicit `text_role` values such as `creator_caption` and `owner_candidate` to private saved records so later retrieval cannot confuse creator text with owner statements (`instagram_json.py:261-270`; `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:57`, `:77`).
4. Support wrapper export roots or explicitly reject them with a clear diagnostic instead of the hard-coded activity-folder check (`instagram_json.py:20-26`, `:135-136`).
5. Add media URI inventory with `local`, `web_only`, and `missing` statuses; the current preview does not inspect media at all (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:60`, `:71`, `:83`).
6. Add per-comment author/attribution and normalized timestamps before using comments for owner-statement search (`instagram_json.py:283-334`).
7. Broaden post-path variants if needed; `POST_PATH` matches `/p/`, `/reel/`, and `/tv/` but not `/reels/` (`instagram_json.py:27`, `:105-117`).
8. Warn or require confirmation when `--private-output-dir` is outside the repository, since the guard only enforces placement for in-repo destinations (`instagram_export_preview.py:18-30`).

## What was verified

- Source files were read in full and checked against the current plan's stated preview scope, category policy, identity rule, time rule, and manifest requirement.
- Line references were taken directly from the reviewed files.
- No script, test, formatter, build, install, migration, server, network call, branch, commit, or push was run.
- No `Data/` path or private source was inspected or enumerated.
- No application code, `opencode/archive/`, `Docs/`, dependency, or decision was changed.
