# Current work order for OpenCode

**Task ID:** `IG-TEXT-014`  
**Status:** Implemented; 14 focused tests passed. Codex review found a candidate-count and unavailable-status correction assigned as `IG-TEXT-015`.

## Direction

Read the text-row decisions in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, `opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md`, `opencode/INSTAGRAM_TEXT_EVIDENCE_RETENTION_BRIEF.md`, and the current Instagram adapter/CLI/tests. Extend the read-only preview to profile, post-comment, and reel-comment rows. **Do not implement message rows or durable text evidence in this slice.** No `Data/` access.

## Implementation contract

1. Visit every element in `profile_user[]`, the post-comment root array, and `comments_reels_comments[]`. Emit one redacted attempted outcome per visited row, plus a file-level unavailable outcome with null top-level counts for missing, unreadable, JSON-null, or wrong-root files. Preserve exact category-specific JSON pointers, relative file path, manifest checksum reference when computed, and batch-local row keys. Never put profile names, comment text, source values, or absolute paths in outcomes or CLI stdout.
2. Profile: a dict row with nonempty string `string_map_data.Name.value` is eligible as an **unconfirmed alias candidate**. A non-object or missing/invalid name fails with a fixed code. Audit all profile rows; keep the existing aggregate current-name match behavior provisional and do not confirm any identity from it.
3. Comments: a dict row with dict `string_map_data` and string `Comment.value` is eligible. Empty text remains eligible with `empty_text` warning and no searchable text candidate. Invalid/missing time leaves an otherwise valid row eligible with `unknown_time` and no invented UTC time. Missing/non-string comment text or malformed row fails with a fixed code. Use `comment_content_unreviewed` for nonempty text; no owner-confirmed role, media URL, or creator attribution is inferred. Post and reel selectors stay distinct.
4. Extend the private `outcomes.jsonl` and `reconciliation.json` to cover these three categories alongside the existing action categories. Change the phase to `selected_rows_partial`; list covered categories explicitly and leave `messages` not yet evaluated. Preserve separate top-level and collection-member ledgers, observed-zero versus unknown counts, outcome-traceable warnings, and `partial`/`incomplete` only. Preview candidate counts may include alias and comment-event kinds, but no durable IDs or PostgreSQL writes. `manifest.json` stays inventory-only, and no completion marker is written. Keep the existing saved-library and overlap outputs compatible.
5. Keep resource bounds, redacted CLI errors, no network/media fetch, and existing directory layout. Put shared row-report helpers in the existing adapter package if the file needs refactoring; no new top-level project area.

## Focused verification and handoff

Use synthetic fixtures only. Extend the focused unit tests or add one focused text-row module. Assert the core has one eligible profile row, three eligible post-comment rows (one empty-text warning, one unknown-time warning), and one eligible reel-comment row; action core counts remain unchanged. Verify exact selectors, no raw text/name in outcomes or stdout, a second profile row is audited, malformed comment text fails, and missing/wrong-root files have null top-level counts while nested collection totals stay observed. Run only the focused Instagram row test modules. Do not inspect `Data/`, run the full suite, install dependencies, migrate, use network, or change UI.

Record exact checks and limitations in `opencode/WORK_LOG.md`, then set `opencode/HANDOFF.json` to `IG-TEXT-014` / `ready_for_review` last. Q-IG-014 remains queued for after this handoff.
