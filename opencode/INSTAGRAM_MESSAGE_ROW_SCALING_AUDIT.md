# Instagram message-row scaling and privacy audit

**Task:** `Q-IG-014`  
**Status:** Static audit for Codex review; no implementation decisions made.  
**Scope:** Current Instagram adapter, CLI, focused row tests, and approved text-row decisions. No `Data/` access, parser/test run, code or fixture edit, network, or cloud processing.

## Evidence reviewed

- Adapter: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`.
- CLI: `scripts/instagram_export_preview.py`.
- Focused tests: `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`.
- Decisions and recorded aggregates: `Codex/INSTAGRAM_IMPORT_PLAN.md`.
- Recorded scale figures, not re-measured here: 161 message parts read with no diagnostics (`Codex/INSTAGRAM_IMPORT_PLAN.md:113`); 4,911 current-name-matched standalone messages of at least 30 repaired/trimmed characters and about 300 of at least 80 (`Codex/INSTAGRAM_IMPORT_PLAN.md:25`); 557 nonempty comment text fields (`Codex/INSTAGRAM_IMPORT_PLAN.md:25`); and an earlier scoped action-row private run with 17,023 emitted outcomes (`Codex/INSTAGRAM_IMPORT_PLAN.md:129`). The comment figures estimate only comments; the message figures are owner-name candidates, not the total message population.

## Current behavior

- All `message_*.json` paths under `your_instagram_activity/messages` are selected by relative path, not folder-name inference (`instagram_json.py:50-59`), then discovered with a recursive glob capped at `MAX_MESSAGE_PARTS + 1` (`instagram_json.py:28`, `instagram_json.py:584-586`).
- Selected files are size-checked and hashed during inventory (`instagram_json.py:150-166`), then each message file is read fully with `json.load` after a regular-file and size check (`instagram_json.py:196-206`, `instagram_json.py:611-617`).
- Message processing currently updates aggregate counters only: record count, invalid item/sender/time, timestamp units, content/repair counts, owner-name candidate counts, and share presence (`instagram_json.py:593-659`). The summary reports part/thread counts and a provisional owner-match basis (`instagram_json.py:1149-1165`).
- Reconciliation explicitly lists `messages` as not yet evaluated (`instagram_json.py:1281-1289`). Focused tests assert no message outcomes are emitted (`tests/unit/test_instagram_text_rows.py:115-130`); the only message-specific row test checks inventory of a selected JSON directory (`tests/unit/test_instagram_action_rows.py:515-552`).
- Existing outcome records use batch-local `ROW-000001`-style keys (`instagram_json.py:479-482`) and fixed-code fields: relative path, selector, reason/warnings/time status, parser/policy versions, and checksum reference (`instagram_json.py:374-392`). Text outcomes add source-level payload roles (`instagram_json.py:395-423`). No durable message ID is emitted.
- The CLI builds the entire JSONL string in memory before staging all seven private output files through temporary files and sequential `os.replace` calls (`scripts/instagram_export_preview.py:18-44`, `scripts/instagram_export_preview.py:69-77`). It prints only the redacted summary to stdout (`scripts/instagram_export_preview.py:81`).

## Scaling and privacy risks

1. **Memory growth from per-message outcomes.** `preview_export` accumulates all outcomes in one list (`instagram_json.py:509`), while the CLI materializes a second full string for `outcomes.jsonl` (`scripts/instagram_export_preview.py:18-22`). The earlier action-only run already produced 17,023 outcome lines (`Codex/INSTAGRAM_IMPORT_PLAN.md:129`). Adding one outcome per message part element would multiply this by the full message population, not just the 4,911 high-value owner-candidate messages. `message_times`, `threads`, and `sender_counts` also grow with the same pass (`instagram_json.py:607-609`). Static risk: peak memory could grow roughly with total message rows plus staged output bytes, with no per-message-row cap.
2. **Output staging is not transaction-wide.** `_write_private` stages all payloads, then replaces targets one by one; an interruption between replacements can leave a mixed output set (`scripts/instagram_export_preview.py:25-44`). Codex's plan already records transaction-wide output replacement as open (`Codex/INSTAGRAM_IMPORT_PLAN.md:123`, `Codex/INSTAGRAM_IMPORT_PLAN.md:125`). Message rows increase the size and write time of `outcomes.jsonl`, widening that window.
3. **File bounds exist, but row bounds do not.** Inventory caps files/depth and selected bytes (`instagram_json.py:26-30`, `instagram_json.py:100-157`); each JSON file is capped at 128 MB (`instagram_json.py:203-206`); message-part count is capped at 5,000 (`instagram_json.py:28`, `instagram_json.py:584-586`). There is no cap on rows per message file or total message outcomes, and `message_counts["records"] += len(messages)` accepts the whole parsed list (`instagram_json.py:624-625`). A single large part could dominate memory before any outcome emission.
4. **Source keys are intentionally ephemeral.** Current row keys are batch-local and labeled `batch_local_ephemeral_not_durable` (`instagram_json.py:479-482`, `instagram_json.py:1289`). The plan requires a versioned fingerprint from account, thread identity, sender, raw milliseconds, and canonicalized payload, with an occurrence disambiguator for repeated payloads (`Codex/INSTAGRAM_IMPORT_PLAN.md:48`, `Codex/INSTAGRAM_IMPORT_PLAN.md:54`, `Codex/INSTAGRAM_IMPORT_PLAN.md:70`). Static risk: reusing the current `ROW-` key for canonical message identity would be unstable across shard boundaries and reimports; inventing a durable ID in this preview would violate the redacted-output boundary.
5. **Redaction must remain strict.** Approved decisions say outcomes contain only fixed status/role/reason codes, relative path, selector, checksum reference, and policy versions; no raw text, sender/profile name, URL, media URI, or durable ID (`Codex/INSTAGRAM_IMPORT_PLAN.md:107`). Current helper shape matches that rule (`instagram_json.py:374-423`). Static risk: message rows expose more sensitive fields than action rows, so ad hoc debug fields or raw share/media values would be a privacy leak even if counts remain correct.
6. **Share payloads need role separation.** Current aggregates only count whether `share` exists and exclude share-bearing rows from one owner-text candidate count (`instagram_json.py:645-657`). Approved decisions require the whole message to remain eligible while `content`, `share`, and media references stay separate, with roles `message_content_unreviewed`, `shared_content`, `media_ref`, and `empty_text` (`Codex/INSTAGRAM_IMPORT_PLAN.md:78`, `Codex/INSTAGRAM_IMPORT_PLAN.md:92`, `Codex/INSTAGRAM_IMPORT_PLAN.md:105`). Static risk: treating a share-bearing message as skipped, or merging shared text into authored prose, would distort both counts and ownership claims.
7. **Sender identity is provisional.** `owner_name` comes from the first usable profile name row only (`instagram_json.py:580`), and candidate content counts compare a case-folded sender string to that value (`instagram_json.py:650-659`). The plan permits only `current_name_match_candidate`, `nonmatching_unresolved`, or `unknown`, all unconfirmed until explicit alias review (`Codex/INSTAGRAM_IMPORT_PLAN.md:25`, `Codex/INSTAGRAM_IMPORT_PLAN.md:104`). Static risk: a message row labeled as owner-authored from name equality alone would overstate identity and could enable premature owner-statement search.
8. **Coverage claims can outrun evidence.** Reconciliation currently names messages as unevaluated (`instagram_json.py:1281-1289`), and the plan forbids `reconciled` or archive-cleanup claims while messages, profile, completion verification, and durable evidence remain open (`Codex/INSTAGRAM_IMPORT_PLAN.md:96`). Static risk: adding message outcomes without an explicit overflow/unavailable ledger could make `selected_rows_partial` look more complete than the emitted counts justify.

## Bounded approaches for Codex to decide

- **Stream outcomes instead of retaining a second copy:** emit JSONL incrementally to a private temporary file during parsing, keep only aggregate counters plus a small bounded diagnostic sample in memory, and commit the output set only after all files are staged. This is a staging change, not a new storage system.
- **Add explicit row caps with redacted overflow outcomes:** choose a per-file message-row cap and a total message-outcome cap. On overflow, emit one fixed-code `row_limit_reached` file-level outcome with null or explicitly unknown remaining counts, and mark reconciliation `partial`/`incomplete`; never silently truncate.
- **Keep source-key work preview-only:** emit a versioned, non-durable key candidate derived from thread identity, raw time, sender class, and canonical payload fingerprint, while preserving the existing ephemeral row key and exact selector. Collision/occurrence policy and any durable identity should remain a later Codex decision tied to the plan's fingerprint rule.
- **Use fixed sender-status codes only:** emit `current_name_match_candidate`, `nonmatching_unresolved`, or `unknown` from the provisional profile name, with no owner-confirmed role and no external AI or cloud processing.
- **Separate payload roles at row level:** one eligible message row may carry `message_content_unreviewed`, `shared_content`, `media_ref`, and `empty_text` roles independently. Keep media as a signal only; do not fetch it or add it to collection-member ledgers in this slice.
- **Extend focused synthetic coverage before any real run:** add cases for numbered shards, repeated payloads, invalid/missing sender and time, share-only rows, empty content, malformed `messages` root, and row-limit overflow. Assert exact selectors, redacted outcomes, balanced ledgers, and no raw content or sender values. Do not change fixtures or run the parser as part of this audit.
- **Version any later implementation separately:** this audit changes nothing. If Codex authorizes message-row outcomes, select a new parser/policy label then rather than reusing the current `instagram-preview-5-selected-rows` / `text-rows-2` labels.

## Open decisions for Codex

- Whether message rows join `covered_categories` now or remain a separately labeled `messages` ledger until alias review.
- Numeric per-file and total row caps, and whether overflow is a file-level unavailable outcome or a distinct partial outcome.
- Final role/status vocabulary and whether share-only rows produce a text candidate.
- Whether a preview fingerprint candidate is emitted at all, and its algorithm version/collision semantics.
- Whether staged output replacement is hardened in the same slice or left as a separate gate.

## Limits

- Static review only. No `Data/` path was accessed or enumerated; no parser, CLI, test, formatter, lint check, install, migration, network call, UI action, code edit, or fixture edit was performed.
- Recorded counts above are quoted from the plan and were not re-measured. No product, retention, identity, or architecture decision was made for Rohan or Codex.
