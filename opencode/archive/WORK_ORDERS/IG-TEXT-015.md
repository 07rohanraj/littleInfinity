# Current work order for OpenCode

**Task ID:** `IG-TEXT-015`  
**Status:** Implemented; 15 focused tests passed. Codex assigned policy-version alignment as `IG-VER-016`.

## Direction

Read `opencode/archive/WORK_ORDERS/IG-TEXT-014.md`, the current Instagram adapter, and its two focused unit test modules. IG-TEXT-014 passed 14 focused tests. Codex found three edge cases affecting operator trust; keep this a narrow correction. No `Data/` access.

## Corrections

1. Count every **eligible** post/reel comment as a `comment_event_candidate`, including an empty-string comment. An empty comment has no searchable text payload. Add a separate `comment_text_candidate` count for eligible nonempty strings so the distinction is explicit. In the synthetic core, expect four comment-event candidates and three comment-text candidates; keep the empty-text warning and distinct selectors. These are preview-only counts, not durable events.
2. In the file inventory, a selected `*.json` path that exists as a directory must receive an inventory entry with `non_regular`, not an `expected_selected_missing` entry. This applies to fixed selected paths and discovered `message_*.json` paths. Keep directory traversal bounded and continue to inventory discovered children as excluded if present; do not follow symlink escapes. The row report must classify a selected directory as unavailable/non-regular with null top-level counts.
3. Aggregate category status should say `absent` only when the selected file is truly absent. For an existing non-regular, path-escape, wrong-shape, unreadable, or oversize selected path, keep the precise redacted `unavailable_reason` and use a non-absent status. Apply this consistently to profile, comments, likes/saves, and saved collections without changing the valid-file aggregates.

Keep the inventory-only manifest, `selected_rows_partial` report, redacted outcomes/CLI, independent ledgers, existing seven private files, no completion marker, and no message-row or durable-text implementation.

## Verification and handoff

Extend only the focused Instagram row tests. Cover a synthetic selected JSON path that is a directory, including manifest status, file outcome, null counts, and non-absent summary status. Assert empty-comment event and text candidate counts. Run only `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Do not inspect `Data/`, run the full suite, install, migrate, use network, or change UI. Record exact checks and limits in `opencode/WORK_LOG.md`, then set `opencode/HANDOFF.json` to `IG-TEXT-015` / `ready_for_review` last. Q-IG-014 remains queued after this correction.
