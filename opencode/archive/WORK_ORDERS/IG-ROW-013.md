# Current work order for OpenCode

**Task ID:** `IG-ROW-013`  
**Status:** Completed and reviewed — action-ledger edge-case corrections passed nine focused synthetic tests.

## Direction

Read `opencode/INSTAGRAM_ACTION_ROW_STATIC_REVIEW.md`, `opencode/archive/WORK_ORDERS/IG-ROW-011.md`, `opencode/archive/WORK_ORDERS/IG-ROW-012.md`, the current adapter/CLI, and the focused action-row tests. The authorized real-export run had zero action-row failures, but the review found edge cases that could mislead an operator on a different export. Keep this task within the action-row preview.

## Corrections

1. Make every `unknown_time` warning in `reconciliation.json` trace to a corresponding attempted outcome, including a row that also fails because its post URL is invalid. Derive or validate warning totals from emitted outcomes. Add a focused synthetic case with both invalid time and invalid URL; no raw source values in the outcome.
2. In unavailable-file reason selection, use the inventory entry's status/discovery before falling back to `path.exists()`. A broken symlink or other non-regular selected entry must not be mislabeled `absent`. Keep redacted reason codes and unknown row counts. Test the precedence without requiring platform-specific symlink privileges.
3. When a saved collection has a `Media` field whose `dict` is not a list, emit a redacted nested-container-unavailable outcome at the field selector, with no fabricated source-row key or member count. Report the number of such containers and mark nested coverage / overall scoped reconciliation `incomplete`; retain observed counts and equation checks for media rows actually visited. A valid parent may remain eligible. Do not report the nested ledger as fully covered. A parsed empty collection array remains observed zero.
4. Keep the current seven private files, category separation, aggregate counts, candidate counts, no `COMPLETE.json`, no durable IDs, and redacted CLI behavior. No new architecture or broader category parsing.

## Verification and handoff

Extend only `tests/unit/test_instagram_action_rows.py` with focused checks for the combined invalid-time/invalid-URL row, inventory-reason precedence, malformed media container, and observed-zero empty array. Run only `python -m unittest tests.unit.test_instagram_action_rows -v`. Do not inspect or enumerate `Data/`; do not run the full suite, install, migrate, use network, or change UI. Record exact results and any limitation in `opencode/WORK_LOG.md`, then set `opencode/HANDOFF.json` to `IG-ROW-013` / `ready_for_review` last. Q-IG-012 is the queued next task after this handoff.
