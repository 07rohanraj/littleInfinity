# opencode agent workspace

Agent-owned working notes written by the `opencode` agent for the owner and Codex. **This is not project documentation and not a replacement for `Docs/`.** It exists only so that context, decisions, and status are visible to both the owner and Codex.

## Authority and rules

1. [`AGENTS.md`](../AGENTS.md), [`Codex/AGENT.md`](../Codex/AGENT.md), [`Codex/WORK_ORDER.md`](../Codex/WORK_ORDER.md), [`Codex/TASK_BACKLOG.md`](../Codex/TASK_BACKLOG.md), and [`Codex/COORDINATION.md`](../Codex/COORDINATION.md) are shared context. They are not the only permitted queue: this agent may choose a useful planned task, correction, or prerequisite and record the reason in `WORK_LOG.md`.
2. Codex owns `Codex/`. This agent may read it but must never create, edit, rename, or delete anything there.
3. Keep the agreed modular PostgreSQL application direction unless the owner changes it. A focused, evidence-backed architecture change may be recorded in `Docs/DECISIONS.md` or the relevant design document instead of waiting for Codex.
4. Real personal data from `Data/` is never inspected, copied, summarized into fixtures, or committed. Synthetic data only.
5. No secrets, credentials, machine-specific paths, or provider keys in this folder or in Git.
6. Run focused checks appropriate to each selected task; avoid unrelated broad verification, installs, migrations, network operations, and deployments without a documented need. Report what was and was not verified.
7. Before a task, set `HANDOFF.json` to its ID with `status: "working"`. On completion, write the work log and then set it to `ready_for_review` with changed paths, checks, and blockers. After that handoff, this agent may start the next unblocked task without waiting for review.
8. Real-data ingestion, provider calls, spending, public deployment, archive deletion and personal-data reimport remain unauthorized unless the owner explicitly changes that.

## Files in this folder

| File | Purpose |
| --- | --- |
| [PROJECT_UNDERSTANDING.md](PROJECT_UNDERSTANDING.md) | Consolidated understanding of the product, architecture, data lifecycle, decisions, and open questions |
| [DATA_INVENTORY.md](DATA_INVENTORY.md) | Non-sensitive, high-level inventory of `Data/` and the rules for handling it |
| [WORK_LOG.md](WORK_LOG.md) | Chronological record of what this agent read, did, and did not verify |
| [HANDOFF.json](HANDOFF.json) | Current task ID, status, changed paths, checks, and blockers |

## Current status

Last updated: 2026-12-13. `HANDOFF.json` is authoritative for the task in progress.

- `CORE-DB-JOBS-C1` (durable jobs): claim-token/lease fencing, guarded health-ping effects, redacted diagnostics, attempt limits and the safe PostgreSQL gate are implemented with synthetic coverage. Full `tests/unit` last passed **383 passed, 2 skipped, 23 subtests**; targeted boundary/job checks passed. Isolated PostgreSQL18.7 runs now pass the 5-test jobs gate, the real two-session claim/token race test, and the 3 PostgreSQL document-import handler cases (crash/reclaim checkpoint, cancel, stale owner). A clean detached worktree at `fc301fd` ran the full backend suite on isolated PostgreSQL18 with `LI_PG_BIN` set to the matching client binaries: **456 passed, 4 skipped, 23 subtests passed**. Each disposable database was dropped; root's database was not touched.
- `OC-CANONICAL-V3-001`: the canonical `schema_version: 3` envelope now accepts `document` and `table_row_observation` records with evidence links, original/normalized text mapping, attribution, privacy, explicit page IDs and typed measurements with ordered date/instant windows. v1/v2 parsing is unchanged and synthetic coverage includes a Notion document, a phone measurement row, a source task row and an Instagram event. Persistence and end-to-end typed CSV import are not implemented; a pure CSV-to-v3 row mapper and versioned row-fingerprint helpers now exist.
- `OC-NOTION-CSV-001`: lossless Notion CSV table-candidate helper exists with synthetic tests. A pure `canonical_table_rows` mapper now turns verified candidates into validated v3 row observations using a caller-supplied base record, with no date/metric inference or persistence; versioned fingerprint/occurrence and candidate-identity helpers support rows without explicit IDs, while explicit page IDs take precedence; `plan_canonical_table` adds validated records and linked/unlinked/duplicate counts. CSV capture bytes still remain `unsupported_preserved` until reviewed import and persistence are wired.
- `OC-LOCAL-CAPACITY-001`: local-only workload estimator exists with a synthetic tokenizer. It makes no model call, provider request or export upload; rate cards remain labelled assumptions.
- Codex's 2026-12-13 architecture handoff records retained-document ingestion/retrieval, identity/processing foundations and disposable-PostgreSQL checks. PostgreSQL 18, real-data import, personal release, encrypted backup/restore and full erasure remain open gates.
- Older `PLAT-001` / `SEC-001` / `IG-DB-025` / `JOBS-001` slices are foundations, not production-ready claims. Product baseline P01-P13 remains unresolved.
