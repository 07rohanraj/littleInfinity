# Current work order for OpenCode

**Task ID:** `IG-ROW-012`  
**Status:** Completed and reviewed — ledger independence correction passed five focused synthetic tests.

## Direction

Read the completed `opencode/archive/WORK_ORDERS/IG-ROW-011.md`, the reconciliation decisions in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, the current adapter, and `tests/unit/test_instagram_action_rows.py`. The five IG-ROW-011 focused tests passed, but the report currently marks both aggregate ledgers unknown when any action source file is unavailable. That loses known nested collection counts when an unrelated likes or saves file is absent.

## Correction

1. Keep each category and ledger truthful. A missing/wrong-shape likes or saves file makes its **top-level** counts unknown. Its `nested_media_refs` counts are structural zero, because like/save rows cannot contain collection membership rows. An unavailable saved-collections file makes both of its relevant ledgers unknown. Do not turn an observed zero from a parsed empty array into unknown.
2. Derive `totals_by_ledger.top_level` from the three top-level category ledgers; it is unknown if any of those is unknown. Derive `totals_by_ledger.nested_media_refs` from the saved-collections nested ledger only; an unavailable likes/saves file must not erase observed nested counts. Keep equations separate and never report overall `reconciled` in this scoped slice.
3. Update only focused synthetic assertions: in the absent-likes and wrong-shape-likes roots, liked top-level counts and top-level total are null, liked nested counts are zero, and the collection nested total remains the observed `2 = 1 + 0 + 1`. In the existing JSON-null synthetic case, the unavailable collection file leaves nested totals null. Preserve privacy/redaction and the five existing data-integrity cases.

Do not inspect or enumerate `Data/`. Do not add dependencies, migrations, UI, network behavior, or unrelated refactors. Run only the focused action-row test module, record the exact result in `opencode/WORK_LOG.md`, and set `opencode/HANDOFF.json` to `IG-ROW-012` / `ready_for_review` last. Q-IG-011 stays queued for static review after this correction.
