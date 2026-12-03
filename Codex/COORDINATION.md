# Codex and OpenCode collaboration protocol

Codex maintains product direction, architecture, and plans in `Codex/`. OpenCode may read every plan and implement unblocked work without waiting for Codex to assign or review each task. OpenCode owns its implementation and progress records in `opencode/`. Both use the same repository and, when available, the same OpenCode CLI session.

## Selecting work

1. Finish an active `Codex/WORK_ORDER.md` task first. A correction order takes priority over the backlog. If a current work order is already complete or absent, choose the first unblocked incomplete item in `Codex/TASK_BACKLOG.md` whose prerequisites are satisfied. Apply the readiness and release gates in `Docs/PROJECT_MASTER_PLAN.md` and `Docs/SDLC_PLAYBOOK.md`. The backlog itself authorizes synthetic implementation and focused checks within its stated scope.
2. OpenCode may independently define a small, concrete task when the backlog is exhausted, blocked, or a necessary correction or prerequisite is discovered. The task must advance the documented product plan and use the existing architecture. Record its ID, reason, scope, acceptance criteria, and dependencies in `opencode/WORK_LOG.md` before editing code. Use an `OC-` task ID so it cannot be confused with a Codex plan item.
3. If a task is blocked by an unresolved product choice or a required architecture change, record the blocker, choose another independent unblocked task, and continue. Do not decide Rohan's privacy, spending, retention, or publication choices on his behalf. Do not edit `Codex/`.
4. Work on one task at a time. After a `ready_for_review` or `blocked` handoff, immediately check for a new Codex correction and select the next eligible task in the same active session. Do not wait for Codex to review or for Rohan to send another prompt. Codex review happens asynchronously and may produce a correction that takes priority when OpenCode next reaches a safe stopping point. Do not undo in-progress work merely because a review arrives. Continue this cycle until all authorized work is complete or no eligible task remains; document the latter with concrete blockers rather than repeatedly retrying them.

## Progress and handoff

- Before starting a task, write `opencode/HANDOFF.json` with its ID and `status: "working"`. For an independent task, first record its scope in `opencode/WORK_LOG.md`.
- On completion, write a work-log entry with changed paths, exact checks, remaining limitations, and the next task or blocker. Then set `opencode/HANDOFF.json` to `status: "ready_for_review"` with `changed_paths`, `checks`, and `blockers` arrays. Start the next eligible task after this handoff while the session remains active; the work log remains the durable record when the single handoff flag moves on.
- If blocked, set `status: "blocked"` and explain the blocker in the work log and flag. Then choose another independent task if one exists.
- Codex reviews actual files and checks, not the flag alone. A correction from Codex becomes the next priority after the current task. OpenCode should reconcile its task choices against new Codex plans before starting each task.

## Standing boundaries

Autonomy over task selection does not authorize access to `Data/`, sending personal content to external AI, spending money, deleting source archives, changing Git history, deployment, or publication. Those actions still need the applicable specific authorization. Keep synthetic fixtures in Git and private runtime data outside it.

The file handoff does not keep a process running or wake a closed chat session. OpenCode continues autonomously when its CLI session is active or separately resumed by a runner.
