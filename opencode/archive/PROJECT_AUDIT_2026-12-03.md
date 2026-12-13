# Project audit and next-build risks

**Date:** 3 December 2026. **Reviewer:** Codex. **Scope:** OpenCode handoffs through `IG-CONTRACT-024`, the later `PLAT-001` blocked flag, current code/fixtures, product and delivery plans. This is a static architecture and deliverable audit, not acceptance of every historical handoff or a real-data quality check. No tests, builds, installs, parser runs, database operations, or `Data/` reads were performed for this audit.

## What is actually built

| Area | Evidence reviewed | Judgment |
| --- | --- | --- |
| Early planning, research and UI | R1a brief/readiness review, runtime feasibility plan, OpenCode's Instagram proposals/reference reviews, synthetic fixture specification, static screen and its README | These artifacts sharpened the source and user-flow plan and use synthetic examples. They are design and demonstration evidence, not proof of a running personal product or compatibility with uninspected exports. |
| Instagram source preview | `instagram_json.py`, streaming outcome sink, synthetic fixture variants, row/limit tests, OpenCode work log | A substantial read-only preview exists for selected saved, liked, collection, profile, comment and message rows. It records unavailable files and uncertain identity/time instead of silently treating them as zero or confirmed. It is not a durable import or a complete history of the account. |
| Preview integrity | Independent verifier, versioned bundle writer, mutation/interruption tests | The marker and hashes check one published output generation; tests cover altered/missing artifacts and failed staging. Hashes establish internal consistency, not authenticity of the source or correctness of retained fields. |
| Canonical contract | v1/v2 records/time code, examples, synthetic round-trip and negative tests | v2 distinguishes message, comment, like, save and collection records. Two semantic defects remain in `IG-CONTRACT-024-C1`; do not use this version as an accepted database contract yet. |
| Read path and screen | In-memory exact search/timeline, synthetic tests, `apps/web/preview/index.html` | The read path is a developer prototype. The HTML page clearly labels synthetic data and inactive import. There is no running API, React client, session, PostgreSQL vault, worker, backup or connected screen. |
| Operating progress | `opencode/WORK_LOG.md`, `HANDOFF.json`, `opencode/archive/TASK_BACKLOG.md`, status docs | OpenCode reported 107 passing focused tests for the latest contract handoff. This audit did not rerun them. `PLAT-001` is currently flagged blocked; that attempt is not recorded in the work log. Several status paragraphs are older than the handoff. |

## Findings, viewed from different failure modes

### 1. Meaning and attribution — high before durable import

`records.py` currently requires a post on every comment, while `opencode/archive/INSTAGRAM_IMPORT_PLAN.md` permits an event-only comment when no target is known and forbids inventing one. It also allows `owner_confirmed` text with a nonowner actor or author role. These are direct contract defects. `IG-CONTRACT-024-C1` in `opencode/archive/WORK_ORDER.md` is the correction and must precede persistence.

The current `search_exact` and `project_timeline` filter on `author_role` but do not return or filter `text_role`. A v2 `owner_candidate` message has `author_role: user` in the synthetic fixture, so a caller filtering for `user` cannot tell candidate from reviewed owner. This is safe only while the path stays a labeled prototype. Before an API or owner-statement screen is connected, add an explicit reviewed-attribution filter/output, test provisional and third-party examples, and exclude creator/shared text from owner claims. Apply this at `IG-ALIAS-030`/`IG-SEARCH-032`; do not treat `author_role=user` as owner confirmation.

### 2. Source-neutral storage — high before first PostgreSQL migration

The shared architecture calls for source/account, evidence, event, entity, observation and relationship units. The v2 Python bundle currently has only events and Instagram-shaped collection records; it cannot naturally express a note/document entity or a windowed observation. That is acceptable for a synthetic Instagram prototype, but making those three record kinds the whole database schema would force a contrasting source into `message_sent` or a large later rewrite. Before `IG-DB-025` migration, test one synthetic non-Instagram document or measurement through the same provenance, identity, time, privacy and evidence envelope. Define the smallest neutral entity/observation representation supported by that case, while keeping source-specific fields in validated extensions. Do not guess a real Notion/Google format from this synthetic test.

### 3. Preview data lifecycle — medium before web intake or real import

`write_preview_bundle` retains old generations and writes private saved-post captions, URLs and selectors in output artifacts. The current task intentionally preserves old generations; there is no pruning or abandonment policy. Repeated real previews would accumulate personal copies even after an upload is removed or a vault item is deleted. Add a private-preview inventory, bounded cleanup policy and explicit deletion/retention relationship before exposing upload or deletion controls. Never call preview cleanup source-archive deletion, and never prune the only verified report while a batch still depends on it.

### 4. Reimport identity and trust — high before useful product claim

Preview `ROW-*` keys are explicitly batch-local. Stable cross-export IDs, collision review, retained evidence, versioned transformations, interruption recovery and inbox-disconnect reads are still plans. A verified preview bundle proves its own files agree; it does not prove that the original export is complete or that a reimport will preserve two genuine duplicate actions. Keep `IG-IMPORT-026` acceptance cases for same batch twice, overlapping exports, changed same-key payloads and repeated identical rows. Require evidence to reopen after the inbox is disconnected before suggesting archive cleanup.

### 5. Reproducible runtime — setup needed

At the audit, this environment reported Python 3.12.10 and Node 22.16.0/npm 10.9.2; `uv` was not on PATH. The selected baseline is Python 3.13 and Node 24, with PostgreSQL 18 for the release. That environment cannot yet prove a locked, runnable scaffold. The [uv managed-Python guide](https://docs.astral.sh/uv/guides/install-python/) describes an isolated Python path. The [FastAPI template manifest](https://github.com/fastapi/full-stack-fastapi-template/blob/master/backend/pyproject.toml) currently requires Python 3.14 and SQLModel, so it remains a pattern reference rather than a directly compatible scaffold. Rohan subsequently authorized ordinary local development setup: OpenCode can obtain compatible tools and pin a reviewed upstream revision without waiting for Codex. Avoid calling a Python 3.12 smoke check proof of the 3.13 release baseline.

### 6. Product value and sequence — high at the first pilot

The first user value is a saved-post library with clear creator attribution and evidence links. The current backlog correctly includes security, durable import, retrieval and a connected UI, but none of that user journey works yet. A synthetic green test suite must not be presented as a useful personal product. At the first vertical slice, have Rohan find a few known saved posts, a captionless item and a liked/saved overlap, then inspect retained evidence with the source inbox disconnected. Keep the second-source and broad insight work as the R1a gate, not a reason to delay this narrower pilot forever.

### 7. Status and review discipline — medium now

At the start of this audit, `Docs/WHERE_WE_ARE.md`, `opencode/archive/TASK_BACKLOG.md` and `opencode/archive/FEATURE_ROLLOUT_PLAN.md` still described earlier handoffs; Codex updated those summaries. `opencode/README.md` remains stale. The live `HANDOFF.json` flags `PLAT-001` as blocked, but `opencode/WORK_LOG.md` ends with `IG-CONTRACT-024`. OpenCode should backfill its own blocked-task log entry and refresh its README at the next safe boundary. Keep handed off, reviewed and accepted states distinct.

## Decisions and execution order

1. `IG-CONTRACT-024-C1` is a suggested focused correction; OpenCode can choose it or another useful task and record why.
2. Resume `PLAT-001` with a compatible isolated toolchain and fixed upstream reference when useful. The runtime mismatch is a setup problem to solve, not a reason to stop all project work.
3. At `IG-DB-025`, prove a small contrasting synthetic source can fit a neutral base envelope before freezing migrations; implement only the demonstrated shared units.
4. At `IG-IMPORT-026`/`INTAKE-001`, prove repeated import, incomplete preview, private generation cleanup, and inbox-independent evidence. At `IG-ALIAS-030`/`IG-SEARCH-032`, prove reviewed-owner filtering before user-facing owner claims.
5. Keep the first saved-library pilot and later R1a release gates distinct. Real retention, second-source inspection, backup location, remote access and cloud use remain Rohan's choices at their stated gates.

All 56 packages remain available to OpenCode through `opencode/archive/WORK_ORDER.md` and the two detailed task-spec files; OpenCode may also define its own work. This audit records risks and suggested acceptance checks. Rohan has separately authorized ordinary local development setup, while personal-data access, external deployment and spending retain their own choices.
