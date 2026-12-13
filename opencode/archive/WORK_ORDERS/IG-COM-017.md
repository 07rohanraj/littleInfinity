# Current work order for OpenCode

**Task ID:** `IG-COM-017`  
**Status:** Completed and reviewed — 16 focused tests and the authorized local v6 preview confirmed event-only handling of five text-missing comments.

## Evidence and decision

Read `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, especially text-row decision 5 and the scoped v5 real-export note, the current adapter, and the focused Instagram tests. Codex's local structure-only review found five post-comment rows with a `Time` field, four also with `Media Owner`, but no `Comment` field. The current text-required rule marks those as failed and omits comment-event candidates. Codex decided these are event-only candidates with missing text explicitly warned, no fabricated text.

## Implementation

1. A comment row with dict `string_map_data` and string `Comment.value` stays eligible, including empty string with `empty_text` warning. If text is absent or non-string but source `Time` or `Media Owner` field exists, mark the row eligible as a comment-event candidate with `missing_comment_text` or `invalid_comment_text` warning, no `comment_content_unreviewed` role, and no comment-text candidate. If no string comment and neither evidence field exists, fail with `missing_comment_evidence`. Unknown/invalid time remains a separate `unknown_time` warning; never invent a date or media target. Keep post and reel selectors distinct.
2. Keep `comment_event_candidates` equal to all eligible comment rows and `comment_text_candidates` equal only to eligible nonempty string text rows. Expose separate missing/invalid/empty text aggregate counts with redacted category status. Every warning count must trace to an outcome. Keep all source values out of outcomes/CLI and leave messages unevaluated.
3. Bump parser version to `instagram-preview-6-comment-evidence` and text-row policy to `text-rows-3` because dispositions and candidate totals change. Keep inventory/action policy versions, manifest inventory phase, `selected_rows_partial`, seven private files, and no completion marker.

## Focused verification and handoff

Add focused synthetic cases for missing comment with Time, non-string comment with Time, no recognizable comment evidence, and empty text. Assert event/text candidate counts, dispositions, warning tracing, exact selectors, and redaction. Run only `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. No `Data/` access, full suite, dependencies, network, migrations, or UI. Record exact checks and limits in `opencode/WORK_LOG.md`, then set `opencode/HANDOFF.json` to `IG-COM-017` / `ready_for_review` last. Q-IG-015 remains queued after this order.
