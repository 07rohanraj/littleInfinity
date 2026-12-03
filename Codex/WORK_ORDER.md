# Current work order for OpenCode

**Task ID:** `IG-MEDIA-021`  
**Status:** In progress when OpenCode usage stopped; resume and review the existing draft before any next task.

Read `Codex/AGENT.md`, `Codex/FEATURE_ROLLOUT_PLAN.md` gates A–C and failure table, `Codex/INSTAGRAM_IMPORT_PLAN.md`, the adapter, synthetic fixtures, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`. The handoff currently says `IG-MEDIA-021` / `working`. Some media code and synthetic cases already exist; do not reimplement them from scratch or mark complete merely because files are present. Do not inspect `Data/`.

## Deliverable

Finish a read-only preview of message media references as `local`, `missing`, `web_only`, or `unsafe`, with redacted counts and exact relative source selectors. No copying, network fetch, durable media claim, or raw URI in outcomes, reports, or stdout. A local file is only currently available in the export, not retained in the vault.

Before handoff, review and address concrete boundary risks in the draft: malformed URL parsing, symlink loops/path resolution errors, actual symlink traversal (not just a mocked method), file type checks, and memory growth if one message contains very many references. Keep any limit fail-closed with a redacted code and preserve prior output targets. Preserve existing message row ledger, output filenames, and version labeling; bump parser/media policy versions only if interpretation changes.

Use synthetic fixtures and run focused message/media and sink checks that exercise these cases. Update `opencode/WORK_LOG.md` with exact results and limitations, then set `opencode/HANDOFF.json` to `IG-MEDIA-021` / `ready_for_review` last. After this handoff, `IG-REC-022` is the next planned task, subject to `Codex/FEATURE_ROLLOUT_PLAN.md` gates. OpenCode may continue autonomously under `Codex/COORDINATION.md` when its usage is available.
