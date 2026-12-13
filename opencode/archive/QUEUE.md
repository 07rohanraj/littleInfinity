# Completed independent work archive

All items below are complete. This file preserves their original scopes for review. For new independent work, follow `opencode/archive/COORDINATION.md` and `opencode/archive/TASK_BACKLOG.md`; OpenCode may choose and execute unblocked implementation tasks without a fresh Codex assignment.

An active correction work order takes priority; otherwise the backlog supplies the next task.

## Q-IG-009 — Instagram data-flow audit (completed and reviewed)

Read `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, the current preview adapter and CLI, and the revised reconciliation proposal. Write `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md` mapping each selected category to source fields, current private preview output, intended durable evidence/event/entity fields, and any field that would be lost if the original archive were removed today. Identify only concrete gaps and cite local code/document lines. This is a review for Codex, not a new architecture decision. Do not access `Data/`, edit code, add tests, or run the parser.

The original queue handoffs are recorded in `opencode/WORK_LOG.md`.

## Q-IG-010 — Synthetic source-row map for reconciliation (completed and reviewed)

Read the synthetic Instagram fixture roots under `tests/fixtures/synthetic/instagram/`, the current preview adapter, and `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`. Write `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md` identifying the JSON array and row selectors for each selected category, the nested saved-collection media selectors, and which existing synthetic cases exercise valid rows, malformed rows, share-bearing messages, absent files, and excluded media. State concrete coverage gaps that would prevent a meaningful top-level or nested row-ledger check. Cite fixture paths and code lines. This is a fixture mapping for Codex, not a change to parsing policy. Do not access `Data/`, edit code or fixtures, add tests, or run the parser.

Use the same handoff steps above. Q-IG-009 must finish before Q-IG-010 starts, and a newer assigned work order takes priority.

## Q-IG-011 — Action-row contract review (completed and reviewed)

After `IG-ROW-012` reaches `ready_for_review`, compare the action-row implementation and focused checks against `opencode/archive/WORK_ORDERS/IG-ROW-011.md`, `opencode/archive/WORK_ORDER.md`, the reconciliation decisions in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, and the synthetic source-row map. Write `opencode/INSTAGRAM_ACTION_ROW_STATIC_REVIEW.md` with concrete contract gaps, privacy leaks, mismatched counts, or misleading completeness claims, citing code and fixture lines. Include only findings that can affect correctness or user trust; do not make architecture decisions or edit application code. Do not access `Data/`, run the parser or tests, or change fixtures. Update the work log and handoff using Q-IG-011. A newer assigned work order takes priority.

## Q-IG-012 — Message and comment row policy proposal (completed and reviewed as input)

After `IG-ROW-013` reaches `ready_for_review`, inspect the synthetic message, profile, post-comment, and reel-comment JSON shapes, the current adapter, and `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`. Write `opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md` with a compact category-by-category proposal for top-level selectors, eligible versus failed rows, unknown sender/time handling, share-bearing messages and payload roles, provisional owner identity, and redacted outcome fields. Include concrete synthetic cases and gaps needed for focused tests. This is a proposal for Codex to decide before implementation; do not decide identity confirmation or retention on Rohan's behalf. Do not access `Data/`, edit code/fixtures, or run the parser/tests. Use the queue handoff protocol and stop for review.

## Q-IG-013 — Text evidence retention brief (completed and reviewed as input)

After Q-IG-012 is complete and no newer work order is assigned, read `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, the completed text-row policy proposal, and the current domain record contract. Write `opencode/INSTAGRAM_TEXT_EVIDENCE_RETENTION_BRIEF.md` mapping message, share, comment, and profile fields to the minimum local evidence needed for exact search, attribution, date display, correction, and later reimport. Separate owner-candidate text from third-party text and creator content; identify fields that should remain private or excluded from external AI. Flag unresolved decisions for opencode/archive/Rohan without making them. No `Data/` access, code/fixture edits, parser/tests, or network. Use the queue handoff protocol and stop for review.

## Q-IG-014 — Message-row scaling and privacy audit (completed and reviewed)

After `IG-VER-016` reaches `ready_for_review`, inspect the current Instagram adapter and CLI, focused tests, the text-row decisions in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, and the aggregate message counts recorded there. Write `opencode/INSTAGRAM_MESSAGE_ROW_SCALING_AUDIT.md` describing concrete risks in adding outcomes for all message parts: memory growth, output staging, row/file bounds, source-key stability, redaction, share-role handling, and provisional sender identity. Cite code lines and recommend a bounded implementation approach for Codex to decide. Do not access `Data/`, run the parser/tests, edit code/fixtures, or propose cloud processing. Use the queue handoff protocol and stop for review.

## Q-IG-015 — Streaming outcome writer contract review (completed and reviewed)

After `IG-COM-017` reaches `ready_for_review`, review the current CLI writer, `preview_export` return shape, existing focused tests, and the message-row scaling decision in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`. Write `opencode/INSTAGRAM_OUTCOME_STREAMING_REVIEW.md` with a bounded, concrete proposal for an outcome sink that streams JSONL to a private temporary file, keeps counters without retaining all rows on the CLI path, and cleans up on parse/row-limit failure. Specify what remains in memory for synthetic tests, how seven output files are staged, and where the current non-atomic replacement limitation remains. This is a review for Codex, not authorization to implement or change output layout. Do not access `Data/`, edit code/fixtures, run parser/tests, or use network. Use the queue handoff protocol and stop for review.
