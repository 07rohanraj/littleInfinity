# Current work order for OpenCode

**Task ID:** `IG-VER-016`  
**Status:** Completed and reviewed — parser and policy versions align with current preview behavior; 15 focused tests passed.

## Direction

Read the current adapter, focused Instagram row tests, `opencode/archive/WORK_ORDERS/IG-ROW-013.md`, `opencode/archive/WORK_ORDERS/IG-TEXT-014.md`, and `opencode/archive/WORK_ORDERS/IG-TEXT-015.md`. Those tasks changed inventory, action-row, and text-row output semantics, but the version constants still say `inventory-only-1`, `action-rows-1`, and `text-rows-1`. Parser version still says `instagram-preview-4-text-rows` despite later output changes. Version labels must distinguish this output from the earlier private v3 run.

## Implementation

1. Bump the parser version to `instagram-preview-5-selected-rows`, inventory policy to `inventory-only-2`, action-row policy to `action-rows-2`, and text-row policy to `text-rows-2`. Ensure manifest entries, outcomes, summary, and reconciliation all reference the appropriate current values. Do not rewrite or claim migration of existing private outputs.
2. Update only focused synthetic assertions that pin old version strings. Add a small assertion that the same parser version appears in the summary, manifest, reconciliation, and each attempted outcome, and that the policy references match the current category. Preserve all count and privacy assertions.
3. Add a concise note to `opencode/WORK_LOG.md` explaining that version IDs changed because of observable behavior; list old private output as earlier version, not as corrupted data. Do not alter parsing, counts, inventory behavior, output layout, or durable storage.

Run only `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. No `Data/` access, full suite, dependencies, network, migrations, or UI. Set `opencode/HANDOFF.json` to `IG-VER-016` / `ready_for_review` last. Q-IG-014 remains queued.
