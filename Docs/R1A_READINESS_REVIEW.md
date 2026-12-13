# R1a readiness review

Date: 2026-11-29  
Status: Document review only. No implementation started, no tests run, `opencode/archive/` unchanged, `Data/` not inspected.

**Historical note:** This review predates Rohan's later direction that OpenCode may select tasks independently and perform ordinary local development setup. Its statements that synthetic scaffold work requires a fresh owner/Codex assignment or install authorization are superseded by `Docs/DECISIONS.md` and current `AGENTS.md`. The real-data and release cautions remain relevant.

## Scope and method

Reviewed [AGENTS.md](../AGENTS.md), [opencode/archive/AGENT.md](../opencode/archive/AGENT.md), [opencode/archive/WORK_ORDER.md](../opencode/archive/WORK_ORDER.md), [APPROVAL_PROPOSAL.md](APPROVAL_PROPOSAL.md), [DESIGN_REVIEW.md](DESIGN_REVIEW.md), and [DELIVERY_AND_RECOVERY.md](DELIVERY_AND_RECOVERY.md). Findings are document-level; no claim below is a benchmark or verified behavior.

## Verdict

The R1a boundary is a sensible narrow proof: two contrasting sources, retained evidence, exact plus basic semantic search, timeline, one narrow descriptive insight, data controls, and backup/restore. However, **R1a cannot be delivered as a complete release under the current authority**: baseline approval is pending, three owner questions remain open, and several R1a exit gates require real personal samples that [opencode/archive/AGENT.md](../opencode/archive/AGENT.md#L9) and the [work order](../opencode/archive/WORK_ORDER.md#L10) do not authorize. Only a synthetic-only foundation can proceed, and only after the owner assigns it.

## Missing decisions

| ID | Decision needed | Source | Why it blocks or shapes R1a |
| --- | --- | --- | --- |
| MD1 | Accept or amend P01–P13 and the review amendments; record approval date/commit | [APPROVAL_PROPOSAL.md#L79](APPROVAL_PROPOSAL.md#L79), [DESIGN_REVIEW.md#L27](DESIGN_REVIEW.md#L27), [DELIVERY_AND_RECOVERY.md#L16](DELIVERY_AND_RECOVERY.md#L16) | Stage 0 is an explicit exit gate; no approval is recorded. Stack/scope choices are still proposals |
| MD2 | Answer the three owner questions: purpose of raw-file removal, laptop-only vs phone/remote access, cloud opt-in vs fully offline generation | [DESIGN_REVIEW.md#L69](DESIGN_REVIEW.md#L69), [APPROVAL_PROPOSAL.md#L9](APPROVAL_PROPOSAL.md#L9) | Changes retention, deployment, provider configuration, and the meaning of "cleanup" |
| MD3 | Name the two R1a sources and the permitted categories/fields; for now, name two synthetic stand-ins | [DESIGN_REVIEW.md#L29](DESIGN_REVIEW.md#L29), [APPROVAL_PROPOSAL.md#L58](APPROVAL_PROPOSAL.md#L58), [opencode/archive/AGENT.md#L9](../opencode/archive/AGENT.md#L9) | "Two contrasting sources" is a target, not a selection; real ingestion needs explicit permission |
| MD4 | Define the one descriptive insight: exact counted rule, eligible dataset, denominator, method version, insufficient-data behavior, and owner review/correction flow | [DESIGN_REVIEW.md#L33](DESIGN_REVIEW.md#L33), [DESIGN_REVIEW.md#L51](DESIGN_REVIEW.md#L51) | Without this, an aggregate can silently become an unsupported personal claim |
| MD5 | Accept the evaluation targets and labeling method: 30 synthetic/reference questions, 90% top-10 target, p95 latency targets | [DELIVERY_AND_RECOVERY.md#L59](DELIVERY_AND_RECOVERY.md#L59) | These are proposals; a synthetic-only substitute is needed until a reference sample is approved |
| MD6 | Confirm target machine and access profile before treating 8 GB CPU-first, loopback-only, and Docker/PostgreSQL as final | [APPROVAL_PROPOSAL.md#L56](APPROVAL_PROPOSAL.md#L56), [DESIGN_REVIEW.md#L22](DESIGN_REVIEW.md#L22), [DELIVERY_AND_RECOVERY.md#L61](DELIVERY_AND_RECOVERY.md#L61) | Hardware and remote access are assumptions; resource gates cannot be claimed as met |
| MD7 | Authorize dependency installation and fix exact package versions, image digests, and model/tokenizer revisions | [APPROVAL_PROPOSAL.md#L35](APPROVAL_PROPOSAL.md#L35), [opencode/archive/AGENT.md#L49](../opencode/archive/AGENT.md#L49), [DELIVERY_AND_RECOVERY.md#L65](DELIVERY_AND_RECOVERY.md#L65) | Version families are chosen; compatible pins are not verified |
| MD8 | Approve the data agreement: which fields are retained, media opt-in, discarded-field limits, and full-erasure scope | [APPROVAL_PROPOSAL.md#L37](APPROVAL_PROPOSAL.md#L37), [DESIGN_REVIEW.md#L37](DESIGN_REVIEW.md#L37) | Determines the canonical schema and deletion semantics before implementation |
| MD9 | Choose backup target/second location, recovery-secret custody, restore-test scope, and the conflict rule between erasure and recovery retention | [DESIGN_REVIEW.md#L61](DESIGN_REVIEW.md#L61), [DELIVERY_AND_RECOVERY.md#L71](DELIVERY_AND_RECOVERY.md#L71) | R1a includes backup/restore; the current plan only says to surface conflicts |
| MD10 | Define local owner-login bootstrap and recovery (including lost passphrase) and confirm loopback binding | [DELIVERY_AND_RECOVERY.md#L17](DELIVERY_AND_RECOVERY.md#L17), [opencode/archive/AGENT.md#L9](../opencode/archive/AGENT.md#L9) | Stage 1 requires local login; setup behavior is unspecified |
| MD11 | Confirm whether the first implementation slice includes database persistence and the worker, or only API + client shell | [opencode/archive/WORK_ORDER.md#L14](../opencode/archive/WORK_ORDER.md#L14), [DELIVERY_AND_RECOVERY.md#L17](DELIVERY_AND_RECOVERY.md#L17) | Work order makes persistence conditional; delivery stage 1 includes worker/database startup |

## Contradictions and ambiguities

| ID | Issue | Evidence | Recommended resolution |
| --- | --- | --- | --- |
| C1 | Architecture is delegated as baseline while the full baseline is still pending approval | [opencode/archive/AGENT.md#L7](../opencode/archive/AGENT.md#L7) vs [APPROVAL_PROPOSAL.md#L81](APPROVAL_PROPOSAL.md#L81) | Treat the module map as the code-structure baseline; keep product/operational choices as proposals. State this explicitly before scaffold work |
| C2 | R1a exit gates require real evidence quality, field-level import checks, and a resource profile, but real-data processing is not authorized | [DELIVERY_AND_RECOVERY.md#L20](DELIVERY_AND_RECOVERY.md#L20), [DESIGN_REVIEW.md#L31](DESIGN_REVIEW.md#L31) vs [opencode/archive/AGENT.md#L9](../opencode/archive/AGENT.md#L9) | Split R1a into a synthetic proof and a later sample-validated release. Do not claim R1a complete from synthetic checks alone |
| C3 | Source pair is ambiguous: "conversations/notes plus activity records" vs an import priority that lists two document-like sources before activity | [DESIGN_REVIEW.md#L29](DESIGN_REVIEW.md#L29) vs [APPROVAL_PROPOSAL.md#L60](APPROVAL_PROPOSAL.md#L60) | Choose one synthetic conversation/note adapter and one synthetic activity/measurement adapter; defer real adapters to sample validation |
| C4 | Backup language can be read as conflicting: age-based cleanup is rejected, yet a "30-day cleanup target" remains | [DESIGN_REVIEW.md#L19](DESIGN_REVIEW.md#L19), [DESIGN_REVIEW.md#L65](DESIGN_REVIEW.md#L65), [DELIVERY_AND_RECOVERY.md#L77](DELIVERY_AND_RECOVERY.md#L77) | State that 30 days applies only to scoped personal-data deletion cleanup; normal snapshots are retained by count and never aged out while last good |
| C5 | "Two contrasting sources" plus "use first available real samples" conflicts with "synthetic-only examples" if samples arrive early | [DESIGN_REVIEW.md#L31](DESIGN_REVIEW.md#L31), [DELIVERY_AND_RECOVERY.md#L26](DELIVERY_AND_RECOVERY.md#L26), [opencode/archive/WORK_ORDER.md#L19](../opencode/archive/WORK_ORDER.md#L19) | Arrival of exports changes validation order, not permission; keep ingestion gated on explicit owner clearance |

## Steps that depend on real personal data

| Step | Source | Current status |
| --- | --- | --- |
| Field-level spot checks of retained text, attribution, timestamps, branches, metadata, and media mappings before archive cleanup | [DESIGN_REVIEW.md#L16](DESIGN_REVIEW.md#L16), [DESIGN_REVIEW.md#L41](DESIGN_REVIEW.md#L41) | Requires small approved samples; not authorized |
| Inspect real ChatGPT/Notion/Google samples, implement mappings, reconcile every enumerated item, expose unreadable files | [DELIVERY_AND_RECOVERY.md#L19](DELIVERY_AND_RECOVERY.md#L19) | Stage 3; not authorized now |
| R1a exit gates for evidence quality and field-level import checks; empirical checks for export mappings, volume, multilingual retrieval, and answer quality | [DELIVERY_AND_RECOVERY.md#L20](DELIVERY_AND_RECOVERY.md#L20), [APPROVAL_PROPOSAL.md#L69](APPROVAL_PROPOSAL.md#L69) | Cannot be claimed under synthetic-only authority |
| Setup check for external paths, owner-verified encrypted storage, free space, and memory before personal import | [DELIVERY_AND_RECOVERY.md#L67](DELIVERY_AND_RECOVERY.md#L67) | Prerequisite, not yet performed |
| Backup after a verified import and restore test before offering source cleanup; second device/location | [DELIVERY_AND_RECOVERY.md#L77](DELIVERY_AND_RECOVERY.md#L77), [DELIVERY_AND_RECOVERY.md#L79](DELIVERY_AND_RECOVERY.md#L79) | Needs a populated vault and owner storage decision |
| Scoped deletion across affected snapshots; replaying deletion journal on restore; quarantining stale restores | [DESIGN_REVIEW.md#L65](DESIGN_REVIEW.md#L65), [DELIVERY_AND_RECOVERY.md#L105](DELIVERY_AND_RECOVERY.md#L105) | Requires real deletion scope and backup material |
| Owner-approved reference sample behind the 30-question evaluation set | [DELIVERY_AND_RECOVERY.md#L59](DELIVERY_AND_RECOVERY.md#L59) | Later than synthetic evaluation |

Work that does **not** require real data: the reproducible scaffold, lockfiles, health/status view, synthetic fixtures, synthetic vertical slice, lexical search over synthetic records, synthetic timeline, synthetic 100,000-chunk latency test, and local-only/CI leak checks.

## Recommended first implementation task

**Stage 1a — synthetic-only API and client shell**, limited to the work order's first two items: a Python/FastAPI package entry point with a smallest health/status endpoint, and a React/TypeScript client shell that displays connection state. Include configuration placeholders for inbox/vault/backup paths and an explicit `provider disabled` status; include synthetic-only examples and developer instructions. Do **not** add real imports, provider calls, deletion or backup flows, or a generated insight.

Before starting, the owner should confirm MD11: whether the database configuration, initial migration, and worker belong in this slice or the next one. The health view can report `database not configured` without persistence, so deferring them is defensible; [DELIVERY_AND_RECOVERY.md#L17](DELIVERY_AND_RECOVERY.md#L17) currently says otherwise. Start only on explicit owner assignment; run no tests or builds unless that assignment requests them.

## Handoff

Changed path: `Docs/R1A_READINESS_REVIEW.md` only. Assumptions: none beyond document reading. Verified: document cross-checks only. Not run: tests, installs, builds, migrations, benchmarks. Blocked on owner decisions MD1–MD10 and owner confirmation of MD11/C1 before any implementation beyond the synthetic shell.
