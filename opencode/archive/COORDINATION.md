# Codex and OpenCode collaboration protocol

Codex maintains planning and review notes in `opencode/archive/`. OpenCode can use those notes, Rohan's prompt, or its own judgment to select and execute useful project work without a Codex assignment or acceptance gate. OpenCode owns its progress records in `opencode/`. Both use the same repository and, when available, the same OpenCode CLI session.

## Selecting work

1. Follow Rohan's current prompt. Otherwise choose any useful item from `opencode/archive/TASK_BACKLOG.md` and its detailed briefs, a Codex suggestion, or a self-defined prerequisite. Use dependency information to avoid building on missing behavior, but do not wait for a new assignment, a review, or an exact queue position.
2. OpenCode may independently define a small, concrete task whenever it sees useful work. Record its ID, reason, scope, acceptance criteria, and dependencies in `opencode/WORK_LOG.md` before editing code. Use an `OC-` task ID so it cannot be confused with a Codex plan item. OpenCode may make and document routine design decisions consistent with Rohan's confirmed product choices.
3. If a specific task needs Rohan's personal decision or hits a tool limit, record that obstacle and work on a different useful task. Ordinary local toolchain and dependency setup for this project is authorized by Rohan's latest instruction; follow the platform's approval mechanism if it applies. Do not treat missing Python/Node/uv as a reason to stop all work. Do not edit `opencode/archive/`.
4. Work on one bounded change at a time and maintain a clear handoff. After `ready_for_review` or `blocked`, choose more useful work in the same active session. Codex may review and suggest corrections, but its review is not permission to continue. Stop when the session/tool limit is reached, work is exhausted, or no further action is possible without a personal choice or unavailable capability; record the specific reason.

## Progress and handoff

- Before starting a task, write `opencode/HANDOFF.json` with its ID and `status: "working"`. For an independent task, first record its scope in `opencode/WORK_LOG.md`.
- On completion, write a work-log entry with changed paths, exact checks, remaining limitations, and the next task or obstacle. Then set `opencode/HANDOFF.json` to `status: "ready_for_review"` with `changed_paths`, `checks`, and `blockers` arrays. Start another useful task after this handoff while the session remains active; the work log remains the durable record when the single handoff flag moves on.
- If blocked on one task, set `status: "blocked"` and explain the obstacle in the work log and flag. Then choose a different useful task; a blocked flag is not a global stop signal.
- Codex reviews actual files and checks, not the flag alone. Treat Codex corrections as evidence-backed suggestions to consider alongside the live work and Rohan's instructions.

## Standing boundaries

Autonomy includes local development installs, dependency downloads, locked scaffold work, isolated synthetic migrations and focused verification. Personal `Data/` access still needs Rohan's source-and-purpose authorization. Sending personal content to external AI, spending money, deleting source archives, changing Git history, external deployment or publication still need their applicable specific authorization. Keep synthetic fixtures in Git and private runtime data outside it.

The file handoff does not keep a process running or wake a closed chat session. OpenCode continues autonomously when its CLI session is active or separately resumed by a runner.

For a local continuous session, `scripts/continue_opencode.ps1` waits for an already running OpenCode process, then resumes the same CLI conversation after each response. It records only task/status/exit metadata in the user's temporary directory. It stops on a tool/service error or repeated responses without a handoff/work-log update, so it does not spin or consume calls indefinitely when no progress is possible. Rohan may stop the runner process at any time.
