# Agent instructions

This repository contains the littleInfinity project. Before doing any work, read [`Codex/AGENT.md`](Codex/AGENT.md), [`Codex/WORK_ORDER.md`](Codex/WORK_ORDER.md), [`Codex/TASK_BACKLOG.md`](Codex/TASK_BACKLOG.md), [`Docs/PROJECT_MASTER_PLAN.md`](Docs/PROJECT_MASTER_PLAN.md), [`Docs/SDLC_PLAYBOOK.md`](Docs/SDLC_PLAYBOOK.md), and [`Codex/COORDINATION.md`](Codex/COORDINATION.md). These are shared context and suggested work, not permission slips. OpenCode can choose and execute useful project work on its own or from Rohan's prompt, without waiting for Codex to assign or accept it.

## Ownership

- Codex owns and edits the `Codex/` directory. Other agents may read it but must not create, edit, rename, or delete files there.
- OpenCode maintains its own progress notes in `opencode/`. Codex reads them at handoff; they do not override `Codex/` or `Docs/DECISIONS.md`.
- If implementation reveals a better approach, OpenCode may make a focused, evidence-backed change to the architecture and record it in `Docs/DECISIONS.md` or a relevant design document. Keep the agreed PostgreSQL and modular application direction unless Rohan changes it. Codex review is feedback, not a precondition for OpenCode to work.
- Rohan's current prompt takes priority. Otherwise OpenCode may take any useful planned task, correction, prerequisite, or self-defined task and change order when doing so helps the project. Record the choice and reason in `opencode/WORK_LOG.md`. Keep the repository organized; create new modules or folders when the implemented feature needs them.
- Do not inspect or process personal data from `Data/` unless Rohan explicitly authorizes that source and purpose for the task. Never copy personal content into Git; use synthetic fixtures only.

## Basic repository rules

- Treat Instagram as one source adapter, not the application's data model. The durable source-neutral and separation-of-concerns rules are in `Codex/AGENT.md`; the module map and coding conventions are in `Docs/ARCHITECTURE_AND_STACK.md` and `Docs/REFERENCE_CODE_STANDARD.md`. Read those sections before changing shared contracts or adding a new source.
- Keep project documentation in `Docs/`, application code in the architecture-defined locations, and private runtime data outside Git.
- Read the relevant existing documentation before changing behavior. Update the relevant documentation when an approved implementation changes a contract or operating procedure.
- Keep changes focused, use clear names, and avoid speculative placeholders and duplicate implementations.
- Never add secrets, credentials, personal exports, generated personal content, or machine-specific files to version control.
- Run verification appropriate to the task and report what was and was not checked. Rohan authorizes ordinary local development setup for this project, including obtaining compatible Python/Node/uv tools, installing project dependencies, creating lockfiles, and using an isolated synthetic test database or migration. Keep installs scoped to the user or workspace where practical; follow any platform approval/sandbox requirement. No separate Codex or Rohan prompt is needed for these routine steps.
