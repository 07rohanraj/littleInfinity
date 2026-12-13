# opencode agent workspace

Agent-owned working notes for the owner. **This is not project documentation and not a
replacement for `Docs/`.** It exists so that context, decisions, and status remain visible.

Codex has been retired. Its planning, work orders, reviews, and handoffs now live under
[`archive/`](archive/) as historical context. They do not override `AGENTS.md`, current `Docs/`,
the implementation, or Rohan's current prompt.

## Authority and rules

1. [`AGENTS.md`](../AGENTS.md) is the active agent instruction. [`archive/WORK_ORDER.md`](archive/WORK_ORDER.md)
   and [`archive/TASK_BACKLOG.md`](archive/TASK_BACKLOG.md) are historical planning input, not a
   separate queue or approval gate.
2. OpenCode owns this folder, including `archive/`. Keep archived files intact except for
   mechanical link/path maintenance; put current decisions in `Docs/` and current status here.
3. Keep the agreed modular PostgreSQL and source-neutral application direction unless Rohan
   changes it. Record evidence-backed architecture changes in `Docs/DECISIONS.md` or the
   relevant design document.
4. Real personal data from `Data/` is never inspected, copied, summarized into fixtures, or
   committed. Synthetic data only.
5. No secrets, credentials, machine-specific paths, or provider keys in this folder or in Git.
6. Run focused checks appropriate to each selected task; avoid unrelated broad verification,
   installs, migrations, network operations, and deployments without a documented need. Report
   what was and was not verified.
7. Before a task, set `HANDOFF.json` to its ID with `status: "working"`. On completion, write the
   work log and set it to `ready_for_review` (or `blocked`) with changed paths, checks, and
   blockers. After handoff, start the next useful task without waiting for another agent.
8. Real-data ingestion, provider calls, spending, public deployment, archive deletion, and
   personal-data reimport remain unauthorized unless Rohan explicitly changes that.

## Files in this folder

| File | Purpose |
| --- | --- |
| [PROJECT_UNDERSTANDING.md](PROJECT_UNDERSTANDING.md) | Consolidated understanding of the product, architecture, data lifecycle, decisions, and open questions |
| [DATA_INVENTORY.md](DATA_INVENTORY.md) | Non-sensitive, high-level inventory of `Data/` and the rules for handling it |
| [WORK_LOG.md](WORK_LOG.md) | Chronological record of what this agent read, did, and did not verify |
| [HANDOFF.json](HANDOFF.json) | Current task ID, status, changed paths, checks, and blockers |
| [archive/](archive/) | Retired Codex planning, work orders, reviews, and handoffs, merged here for historical context |

## Current status

Last updated: 2026-12-13. `HANDOFF.json` is authoritative for the task in progress.

- The single-agent merge moved all former Codex documents into `archive/` and updated active
  links. No Codex-owned directory remains.
- Owner-authentication hardening now bounds Argon2 work, login attempts and live sessions; API
  request bodies are capped, session cookies can require HTTPS, and defensive response headers
  cover boundary errors. See `Docs/ARCHITECTURE_AND_STACK.md`.
- Durable jobs, typed documents, knowledge evolution, provenance, loopback request boundaries,
  offline embedding pilot code, read-only MCP, and the owner web app are implemented with
  synthetic and PostgreSQL coverage. The post-takeover full run at `9b0a2cb` passed **604
  tests and 23 subtests, with 8 expected skips**. Re-run the suite before claiming a newer
  full-gate result.
- Canonical v3 accepts `document` and `table_row_observation` records with validated evidence,
  attribution, privacy, page IDs, and ordered measurement windows. A pure Notion CSV-to-v3 row
  mapper, versioned row fingerprints, candidate identities, and non-persistent table plans exist;
  end-to-end typed CSV persistence remains unimplemented.
- Capacity estimation is local-only and planning-based; no provider call or export upload is
  implied. Rate cards remain labelled assumptions.
- PostgreSQL 18, real-data import, personal release, encrypted backup/restore, full erasure, and
  the product baseline decisions remain open owner gates.
