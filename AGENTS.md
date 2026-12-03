# Agent instructions

This repository contains the littleInfinity project. Before doing any work, read [`Codex/AGENT.md`](Codex/AGENT.md), [`Codex/WORK_ORDER.md`](Codex/WORK_ORDER.md), [`Codex/TASK_BACKLOG.md`](Codex/TASK_BACKLOG.md), [`Docs/PROJECT_MASTER_PLAN.md`](Docs/PROJECT_MASTER_PLAN.md), [`Docs/SDLC_PLAYBOOK.md`](Docs/SDLC_PLAYBOOK.md), and [`Codex/COORDINATION.md`](Codex/COORDINATION.md). Codex maintains agent plans and architecture decisions. OpenCode may read them and execute unblocked planned work without waiting for a new assignment.

## Ownership

- Codex owns and edits the `Codex/` directory. Other agents may read it but must not create, edit, rename, or delete files there.
- OpenCode maintains its own progress notes in `opencode/`. Codex reads them at handoff; they do not override `Codex/` or `Docs/DECISIONS.md`.
- If an implementation task reveals that the instructions or architecture need to change, stop before making that change and report the evidence and proposed amendment to the user/Codex.
- Finish an active work order first. After its handoff, OpenCode may start an unblocked backlog task or define a bounded task that advances the documented product plan without waiting for Codex to assign it. Record the chosen task and reason in `opencode/WORK_LOG.md`. Do not invent parallel apps, packages, frameworks, or top-level folders.
- Do not inspect or process personal data from `Data/` unless Rohan explicitly authorizes that source and purpose for the task. Never copy personal content into Git; use synthetic fixtures only.

## Basic repository rules

- Keep project documentation in `Docs/`, application code in the architecture-defined locations, and private runtime data outside Git.
- Read the relevant existing documentation before changing behavior. Update the relevant documentation when an approved implementation changes a contract or operating procedure.
- Keep changes focused, use clear names, and avoid speculative placeholders and duplicate implementations.
- Never add secrets, credentials, personal exports, generated personal content, or machine-specific files to version control.
- Run focused verification needed for an independently chosen task; keep installs, migrations, network operations, and broad verification tied to a documented need. Report what was and was not verified.
