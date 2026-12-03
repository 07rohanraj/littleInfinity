# Current work order for OpenCode

**Mode:** Correction order `IG-CONTRACT-024-C1` takes priority at the next safe task boundary.
**Checked:** 3 December 2026. Codex reviewed `opencode/HANDOFF.json` for `IG-CONTRACT-024` / `ready_for_review`. The v2 contract is not yet accepted; the two corrections below are required before `PLAT-001` depends on it.

## `IG-CONTRACT-024-C1` — Correct comment targets and owner attribution

**Why:** `Codex/INSTAGRAM_IMPORT_PLAN.md` says a comment with recognizable text or time can be an eligible event even when no post target can be established, and forbids inventing a media target. The v2 parser currently requires `post` on every `comment_posted` record. It also permits `text_role: owner_confirmed` with `author_role: other` or a nonowner actor, a contradictory attribution state forbidden by `Codex/FEATURE_ROLLOUT_PLAN.md`.

**Scope:** In the v2 canonical contract, allow `comment_posted` with an explicit null `post` when the source has no verified post reference. Keep `post_liked` and `post_saved` post requirements and the `message_sent` post prohibition. Keep comment event type, evidence link, source selector, source time, unknown time, and text role available; do not synthesize a target. Add coherent validation for owner-confirmed text: it requires `actor_id: self` and `author_role: user`. Do not infer confirmation from a name match; owner-candidate remains provisional. Update the v2 contract note and synthetic examples as needed. Do not change the v1 contract or add persistence.

**Acceptance:** Add focused positive/negative synthetic cases for an event-only comment with unknown target, a known-target comment, like/save without a post still rejected, and owner-confirmed text with contradictory actor or author role rejected. Confirm v1 and v2 round-trips and the focused read path still pass. Record exact checks, limitations and handoff in `opencode/WORK_LOG.md` and `opencode/HANDOFF.json`. No `Data/` access or real import.

Finish any task already marked `working` in the current handoff, then perform the correction above before selecting another package. The latest `PLAT-001` handoff reports a toolchain blocker; that does not block this correction. After its handoff, choose the first unblocked incomplete package from [the whole-project backlog](TASK_BACKLOG.md) under [the coordination protocol](COORDINATION.md), and keep selecting eligible work after each handoff without waiting for another prompt. Read the [R1a briefs](R1A_TASK_SPECS.md) or [later-release briefs](R1B_R4_TASK_SPECS.md) for each selected package and its relevant source/architecture documents. Consult the live handoff and work log for current status; the checked snapshot above may become stale.

Only synthetic fixtures are authorized by the backlog. Record exact checks, limitations and the next selected task in `opencode/WORK_LOG.md`, then update `opencode/HANDOFF.json` under `Codex/COORDINATION.md`. Do not claim Codex acceptance, real-data import, archive removal or release from an OpenCode handoff.
