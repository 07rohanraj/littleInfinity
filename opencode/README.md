# opencode agent workspace

Agent-owned working notes written by the `opencode` agent for the owner and Codex. **This is not project documentation and not a replacement for `Docs/`.** It exists only so that context, decisions, and status are visible to both the owner and Codex.

## Authority and rules

1. [`AGENTS.md`](../AGENTS.md), [`Codex/AGENT.md`](../Codex/AGENT.md), [`Codex/WORK_ORDER.md`](../Codex/WORK_ORDER.md), [`Codex/TASK_BACKLOG.md`](../Codex/TASK_BACKLOG.md), and [`Codex/COORDINATION.md`](../Codex/COORDINATION.md) are the source of truth. Read them before any task.
2. Codex owns `Codex/`. This agent may read it but must never create, edit, rename, or delete anything there.
3. Codex makes plans and technical decisions. This agent follows them; it does not invent a parallel stack, service, or top-level application folder.
4. Real personal data from `Data/` is never inspected, copied, summarized into fixtures, or committed. Synthetic data only.
5. No secrets, credentials, machine-specific paths, or provider keys in this folder or in Git.
6. Run focused checks appropriate to each selected task; avoid unrelated broad verification, installs, migrations, network operations, and deployments without a documented need and authorization. Report what was and was not verified.
7. Before a task, set `opencode/HANDOFF.json` to its ID with `status: "working"`. On completion, write the work log and then set it to `ready_for_review` with changed paths, checks, and blockers. After that handoff, this agent may start the next unblocked backlog task without waiting for Codex review.
8. When an instruction or architecture needs to change, stop and report evidence to the owner/Codex instead of changing it unilaterally.

## Files in this folder

| File | Purpose |
| --- | --- |
| [PROJECT_UNDERSTANDING.md](PROJECT_UNDERSTANDING.md) | Consolidated understanding of the product, architecture, data lifecycle, decisions, and open questions |
| [DATA_INVENTORY.md](DATA_INVENTORY.md) | Non-sensitive, high-level inventory of `Data/` and the rules for handling it |
| [WORK_LOG.md](WORK_LOG.md) | Chronological record of what this agent read, did, and did not verify |
| [HANDOFF.json](HANDOFF.json) | Current task ID, status, changed paths, checks, and blockers |

## Current status

- Repository stage: delegated architecture plus a read-only Instagram preview adapter, an independent preview verifier, versioned preview bundles, and a v2 synthetic canonical-record contract.
- Current work order: `IG-MSG-019-FIX`, `IG-MSG-020`, `IG-MEDIA-021`, `IG-REC-022`, `IG-BUNDLE-023`, and `IG-CONTRACT-024` are `ready_for_review`; no implementation task is active.
- Product baseline (`APPROVAL_PROPOSAL.md`, P01-P13): proposals remain unresolved; no owner-confirmed identity or retention decision is assumed.
- Cloud generation, spending, public deployment, real-data ingestion, and archive deletion: **not authorized**.
- Last updated: 2026-12-03.
