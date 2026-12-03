# Work log (opencode agent)

## 2026-11-29 — Project reading and context handoff

### Read

- Repository root listing and Git state: branch `main`, documentation-only history; `.gitignore` was the only untracked file at first check.
- `Docs/README.md`, `PROJECT_CHARTER.md`, `PRODUCT_BLUEPRINT.md`, `APPROVAL_PROPOSAL.md`, `DESIGN_REVIEW.md`, `DECISIONS.md`, `ARCHITECTURE_AND_STACK.md`, `DATA_AND_RETENTION.md`, `CONNECTING_SCATTERED_INFORMATION.md`, `DELIVERY_AND_RECOVERY.md`, `PRE_DATA_PLAN.md`, `RESEARCH_AND_FEASIBILITY.md`.
- Original planning specification `Digital_Self_Product_and_Data_Specification.docx` (text extraction of the early sections; no file added to Git).
- `AGENTS.md`, then `Codex/AGENT.md` and `Codex/WORK_ORDER.md` after the `Codex/` directory became available. These are now treated as authoritative for workflow and architecture.

### Observed

- No application code, scaffold, migrations, fixtures, config, or tests exist yet.
- The product baseline and review amendments are unapproved; three owner questions and several empirical checks remain open.
- `Data/` contains personal exports; only top-level names and sizes were inspected, never contents.
- During the session, `Digital_Self_Product_and_Data_Specification.docx` moved from the repository root into `Docs/` by another actor; this agent did not move it. `Docs/README.md` still links to `../Digital_Self_Product_and_Data_Specification.docx`, so that link may need a Codex/owner correction.

### Did

- Acknowledged that Codex supplies plans and instructions and that this agent follows them.
- Created `opencode/` as an agent-owned notes folder, with this index, a project-understanding summary, a non-sensitive data inventory, and this log.
- Left `Codex/` untouched.

### Did not do / not verified

- No application code was written or changed.
- No tests, builds, installs, formatters, or migrations were run.
- No real personal data was read, copied, or committed.
- No compatibility, capacity, retrieval-quality, or model-output claims were verified; all remain assumptions from the planning documents.

### Next

Wait for the owner's assignment or Codex's current work order. Follow Codex instructions exactly; before implementation, re-read `AGENTS.md`, `Codex/AGENT.md`, `Codex/WORK_ORDER.md`, and the relevant `Docs/` page. Report any needed architecture or product change back to the owner/Codex instead of changing it unilaterally.

## 2026-11-29 — Assigned task: R1a implementation brief

### Progress

- Checked `Codex/WORK_ORDER.md`: status changed to **Assigned**, objective is a decision-ready R1a implementation brief; no application coding in this order.
- Re-read the work order's full reading list: `AGENTS.md`, `Codex/AGENT.md`, `Docs/README.md`, `Docs/R1A_READINESS_REVIEW.md`, `Docs/APPROVAL_PROPOSAL.md`, `Docs/DESIGN_REVIEW.md`, `Docs/PRODUCT_BLUEPRINT.md`, `Docs/DATA_AND_RETENTION.md`, `Docs/CONNECTING_SCATTERED_INFORMATION.md`, `Docs/ARCHITECTURE_AND_STACK.md`, `Docs/DELIVERY_AND_RECOVERY.md`, `Docs/DECISIONS.md`, `Docs/RESEARCH_AND_FEASIBILITY.md`, and this log.
- Wrote `Docs/R1A_IMPLEMENTATION_BRIEF.md` with the seven required sections: user journey, feature mechanics, synthetic/real slices and gates, feasibility categories, existing-solution ideas with license implications, a bounded first coding task, and blocking questions with defaults.
- Kept the readiness review as the blocker inventory and linked to it instead of duplicating MD1–MD11/C1–C5.

### Final handoff

- Changed paths: `Docs/R1A_IMPLEMENTATION_BRIEF.md`; this `opencode/WORK_LOG.md` entry.
- Checked: document cross-references and consistency with the delegated architecture; no new factual claims about existing products beyond the recorded comparison.
- Not run: tests, builds, installs, migrations, benchmarks (work order forbids them for this documentation task).
- Boundaries kept: `Codex/` untouched, `Data/` uninspected, no real content copied, no scaffold or code written.
- Unresolved for Codex/owner: MD1–MD11 from `Docs/R1A_READINESS_REVIEW.md`; especially baseline approval, the three owner questions, retained-field agreement, source pair/permissions, insight rule, backup choices, install authorization, and whether DB/worker belong in the first slice. Recommended first coding task is S0 (canonical record contract plus synthetic fixture), subject to Codex approval.
- Next: stop here; Codex reviews the brief and issues the next work order.

## 2026-11-29 — Assigned task: S0 canonical record contract and synthetic fixture

### Progress

- Checked `Codex/WORK_ORDER.md`: status is now **Assigned — S0 canonical record contract and synthetic fixture**. Read the required documents before coding.
- Created a framework-independent v1 contract in `backend/src/littleinfinity/domain/` with `validation.py`, `time.py`, and `records.py`; package `__init__.py` files only at `littleinfinity/` and `littleinfinity/domain/`.
- Added `contracts/examples/canonical_record_v1.json` and `tests/fixtures/synthetic/minimal_bundle.json` with synthetic conversation/conversation-reply content only.
- Added `tests/unit/test_canonical_records.py` using stdlib `unittest`.
- Documented the narrowing choices in `Docs/DATA_AND_RETENTION.md` under “S0 technical choice — v1 contract prototype (2026-11-29)”, explicitly labeled as not baseline approval.

### Schema choices

- One `TemporalValue` object per semantic time field instead of the proposal's flat time fields; it carries `value`, `precision` (`day`, `second`, `unknown`), `timezone_status` (`date_only`, `unknown`, `explicit_offset`, `absent`), and `original`. Null occurrence time is allowed only with `unknown`/`absent`. Explicit offsets may be normalized in `value`; the exact input remains in `original`.
- `recorded_at` and `imported_at` must be known times. Unknown offsets stay naive local timestamps with status `unknown`; date-only values stay `YYYY-MM-DD` with status `date_only`; no fabricated UTC instant is introduced.
- S0 allows `schema_version` 1, `record_kind` `event`, `event_type` `message_sent`, and author roles `user`, `assistant`, `other`.
- Unknown JSON fields are rejected with an error naming the field. Source-specific data must be in the explicit `source_extension` object with namespaced keys; no generic plugin system.
- Evidence carries retained text, source selector, source ID/record ID, parser/version provenance, optional checksum, and namespaced extension. A record must reference at least one evidence ID present in the supplied bundle.
- `actor_id` and `author_role` are separate. Assistant-authored records using owner actor `self` are rejected. Privacy flags are all required booleans; examples set `external_ai` to `false`.
- Domain uses stdlib dataclasses/enums, not Pydantic. This does not change the delegated API-boundary contract; Pydantic remains for API validation when that layer is implemented.

### Verification output

Command: `python -m unittest discover -s tests/unit -p "test_canonical_records.py" -v`

Result: `Ran 10 tests in 0.036s` / `OK`. Covered valid synthetic round trip, missing evidence rejection, date-only preservation, unknown timezone preservation, distinct event/record/import times, assistant attribution and attribution contradiction, unknown occurrence, unknown-field rejection, extension namespace validation, and contradictory time rejection.

### Final handoff

- Changed paths: `backend/src/littleinfinity/__init__.py`, `backend/src/littleinfinity/domain/__init__.py`, `backend/src/littleinfinity/domain/validation.py`, `backend/src/littleinfinity/domain/time.py`, `backend/src/littleinfinity/domain/records.py`, `contracts/examples/canonical_record_v1.json`, `tests/fixtures/synthetic/minimal_bundle.json`, `tests/unit/test_canonical_records.py`, `Docs/DATA_AND_RETENTION.md`, and this log.
- Limitations: no database, API, UI, worker, embedding model, provider, real adapter, install, build, or benchmark. No idempotency, deletion propagation, retrieval-quality, or backup claim is made here. Real exports were neither inspected nor used.
- Architecture conflict: none identified. Stdlib domain structures are consistent with the delegated requirement to keep domain rules framework-independent; Pydantic is still expected at API boundaries in a later slice.
- Stop after S0 as directed. Codex to inspect the contract and choose S1.

## 2026-11-29 — Assigned task: S0 review corrections

### Progress

- Re-read `Codex/WORK_ORDER.md`, `AGENTS.md`, and `Codex/AGENT.md`; status is **Assigned — S0 review corrections. Complete before S1.**
- Added the v1 source-origin evidence-link invariant to `backend/src/littleinfinity/domain/records.py`: every referenced evidence item must match the event's `source_id` and `source_record_id`. Mismatches fail bundle validation with the record, evidence ID, field, expected value, actual value, and the invariant name. Cross-record links are not inferred.
- Updated `tests/fixtures/synthetic/minimal_bundle.json` so every synthetic record has its own matching evidence item with truthful retained text, source selector, source record identity, and provenance. `rec_synth_unknown_time` now has absent `occurred_at` and `recorded_at`; `imported_at` remains known and explicit-offset in every record.
- Kept `contracts/examples/canonical_record_v1.json` unchanged because its single record and evidence already match the invariant and use a known explicit-offset `imported_at`.
- Relaxed `recorded_at` validation: null/unknown/absent is allowed when the source has no recording time. Tightened `imported_at` validation: it must be a known second-precision timestamp with an explicit offset.
- Updated the S0 technical-choice note in `Docs/DATA_AND_RETENTION.md` for the evidence-link invariant, absent recording time, and import-time rule.
- Added focused cases for mismatched evidence source identity, mismatched source record identity, absent recording time, and unknown import-time rejection.

### Verification output

Command: `python -m unittest discover -s tests/unit -p "test_canonical_records.py" -v`

Result: final run `Ran 14 tests in 0.153s` / `OK`; an identical second run reported `Ran 14 tests in 0.095s` / `OK`. Only the focused test module was run.

### Final handoff

- Changed paths: `backend/src/littleinfinity/domain/records.py`, `tests/fixtures/synthetic/minimal_bundle.json`, `tests/unit/test_canonical_records.py`, `Docs/DATA_AND_RETENTION.md`, and this `opencode/WORK_LOG.md` entry.
- Not changed: `Codex/`, `Data/`, `contracts/examples/canonical_record_v1.json`, and git history; no branch, commit, push, install, build, formatter, or S1 work was performed.
- Unverified: no database, API, UI, worker, real adapter, provider, or real-data behavior was tested; only the synthetic contract module above.
- Stop here for Codex review before S1.

## 2026-11-29 — Assigned task: S0 review corrections

### Progress

- Re-read `AGENTS.md`, `Codex/AGENT.md`, and `Codex/WORK_ORDER.md`; current status is **Assigned — S0 review corrections. Complete before S1.**
- Added a v1 source-origin evidence-link invariant in `backend/src/littleinfinity/domain/records.py`: every evidence ID referenced by an event must resolve to evidence with the same `source_id` and `source_record_id`. `Bundle.from_dict` rejects cross-source or cross-record links with an error naming the record, evidence ID, field, expected value, and actual value.
- Relaxed `recorded_at` so unknown/absent source recording times are accepted. Kept `imported_at` as a required known timestamp with `second` precision and `explicit_offset` timezone status.
- Rebuilt `tests/fixtures/synthetic/minimal_bundle.json` so every record has its own matching evidence item with truthful synthetic retained text, selector, and provenance. `rec_synth_unknown_time` now has unknown/absent `occurred_at` and `recorded_at` while retaining a known explicit-offset import time.
- `contracts/examples/canonical_record_v1.json` was already consistent with the invariant and needed no change.
- Updated the S0 technical-choice note in `Docs/DATA_AND_RETENTION.md` for the evidence-link invariant and the `recorded_at` / `imported_at` distinction.
- Added four focused test cases: mismatched evidence source identity, mismatched source record identity, absent recording time, and rejection of unknown import time.

### Verification output

Command: `python -m unittest discover -s tests/unit -p "test_canonical_records.py" -v`

Result: final run `Ran 14 tests in 0.153s` / `OK`; an identical earlier run also passed with `Ran 14 tests in 0.095s` / `OK`. Only this focused module was run.

### Final handoff

- Changed paths: `backend/src/littleinfinity/domain/records.py`, `tests/fixtures/synthetic/minimal_bundle.json`, `tests/unit/test_canonical_records.py`, `Docs/DATA_AND_RETENTION.md`, and this `opencode/WORK_LOG.md` entry.
- Boundaries kept: `Codex/` untouched, `Data/` not inspected, no dependencies installed, no branch/commit/push/history changes, no S1 work.
- Limitations: S0 remains a stdlib contract prototype. No database, API, UI, worker, provider, real adapter, benchmark, or real-data processing was added.
- Stop here for Codex review before S1.

## 2026-11-29 — Assigned task: S1a synthetic read path

### Progress

- Re-read `Codex/WORK_ORDER.md` (`S1A-001`, status `Assigned — S1a synthetic read path`), `Codex/AGENT.md`, `AGENTS.md`, and `Codex/COORDINATION.md`; worked only on the assigned slice.
- Added a framework-independent retrieval package at `backend/src/littleinfinity/retrieval/`:
  - `lexical.py` provides typed `SearchExcerpt`, `SearchHit`, and `search_exact`; it performs case-insensitive exact-phrase substring matching over linked evidence text, applies source/author/date filters, checks `privacy.local_search` before matching, and returns stable record/evidence order. Its module docstring states it is not semantic retrieval.
  - `timeline.py` provides typed `TimelineEntry`, `TimelineGroup`, `UNKNOWN_DATE_KEY`, `declared_local_date`, and `project_timeline`; it groups by declared local date, uses `TemporalValue.original` for explicit offsets, keeps unknown-offset records on their declared local date with timezone `unknown`, and places null occurrence times in the `unknown` bucket. It also skips records not permitted for local search and preserves source, author, actor, precision, timezone, and evidence IDs.
  - `__init__.py` exports the public read-path functions and result types.
- Extended `tests/fixtures/synthetic/minimal_bundle.json` with synthetic `src_synth_note` evidence and records:
  - `rec_synth_note_001` demonstrates an explicit-offset event whose original local date (`2026-01-15`) differs from the normalized value date (`2026-01-16`).
  - `rec_synth_excluded_001` has `privacy.local_search: false` and retained text that must never be returned by local search.
- Added `tests/unit/test_s1a_read_path.py` using stdlib `unittest`, covering exact phrase search and stable ordering, source/author/date filters, privacy exclusion, evidence resolution, explicit-offset original local date, date-only grouping, unknown-offset grouping, and the unknown occurrence bucket.
- Created `opencode/HANDOFF.json` during execution with `task_id` `S1A-001` and `status` `working`.

### Verification output

Command: `python -m unittest discover -s tests/unit -p "test_s1a_read_path.py" -v`

Result: `Ran 10 tests in 0.090s` / `OK`. An earlier run of the same command was interrupted before completion; only the focused S1a module was run.

### Final handoff

- Changed paths: `backend/src/littleinfinity/retrieval/__init__.py`, `backend/src/littleinfinity/retrieval/lexical.py`, `backend/src/littleinfinity/retrieval/timeline.py`, `tests/fixtures/synthetic/minimal_bundle.json`, `tests/unit/test_s1a_read_path.py`, `opencode/HANDOFF.json`, and this `opencode/WORK_LOG.md` entry.
- Behavior: local search returns retained evidence excerpts with attribution and time precision, omits records with `local_search: false`, and is deterministic but not semantic. Timeline grouping preserves original local calendar dates and distinguishes date-only, explicit-offset, unknown-offset, and unknown occurrence cases.
- Limitations: no database, API, UI, ingestion adapter, worker, embeddings, provider call, install, branch, commit, push, git-history change, or `Data/` work was performed. No retrieval-quality, ranking, pagination, or real-data claim is made.
- Architecture conflict: none identified; the new retrieval package matches the delegated repository map and keeps dependency-free domain/read-path logic.
- Next: stop here for Codex review before any further slice.

## 2026-11-29 — Assigned task: S1B synthetic read-path demo

### Progress

- Re-read `Codex/WORK_ORDER.md` (`S1B-001`, status `Assigned — synthetic read-path demo`), `AGENTS.md`, `Codex/AGENT.md`, `Codex/COORDINATION.md`, R1a brief sections 1–3, the S1a retrieval package, and the synthetic fixture. Set `opencode/HANDOFF.json` to `working` before implementation.
- Added `scripts/demo_synthetic_read.py`. It uses only `tests/fixtures/synthetic/minimal_bundle.json`, validates it with `Bundle.from_dict`, calls the existing `search_exact` and `project_timeline`, and prints JSON with `synthetic_demo: true` and `semantic_search: unavailable`. It accepts a positional query plus `--source`, `--date`, and `--author`; invalid source/date/author values and a missing fixture return exit code 2 with a clear stderr message. Search/timeline logic remains in the retrieval package.
- Added `tests/integration/test_synthetic_read_demo.py` using stdlib `unittest` and `subprocess`. It runs the script as a CLI, verifies linked retained evidence, at least one timeline group and the original local date group, confirms the excluded record/evidence never appears, checks filters, and checks invalid input errors.
- Updated `Docs/README.md` with a developer-prototype demo command, explicitly labeled as not an implemented R1a product.

### Verification output

Command: `python -m unittest discover -s tests/integration -p "test_synthetic_read_demo.py" -v`

Result: final run `Ran 2 tests in 4.815s` / `OK`; both focused integration tests passed. Only this module was run.

### Final handoff

- Changed paths: `scripts/demo_synthetic_read.py`, `tests/integration/test_synthetic_read_demo.py`, `Docs/README.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Behavior: the demo is a local developer rehearsal of fixture validation, exact search with evidence excerpts, and declared-date timeline grouping. Output ordering comes from the existing retrieval functions; no semantic search is claimed.
- Limitations: no database, API, UI, worker, dependency, embedding model, provider call, real adapter, install, branch, commit, push, git-history change, or `Data/` inspection was performed. No real-data, retrieval-quality, semantic, or production claim is made.
- Architecture conflict: none identified; the script and integration check use the existing domain/retrieval packages and the delegated `scripts/` and `tests/integration/` locations.
- Next: stop here for Codex review before any further slice.

## 2026-11-29 — Assigned task: S2A runtime and scaffold feasibility plan

### Progress

- Re-read `Codex/WORK_ORDER.md` (`S2A-001`, status `Assigned — runtime and scaffold feasibility gate`), `Codex/AGENT.md`, `Codex/COORDINATION.md`, `AGENTS.md`, `Docs/ARCHITECTURE_AND_STACK.md`, `Docs/APPROVAL_PROPOSAL.md`, `Docs/DELIVERY_AND_RECOVERY.md`, `Docs/R1A_IMPLEMENTATION_BRIEF.md`, and this work log. Kept `opencode/HANDOFF.json` at `S2A-001` / `working` during the task.
- Completed read-only local runtime/path probes and primary-source dependency/support research. Did not inspect `Data/`, credentials, or personal directory contents.
- Recorded the distinction between usable local tools and merely registered/off-PATH installations: Python 3.12.10 and Node 22.16.0/npm 10.9.2 are usable; Python 3.13 metadata exists but `py -3.13` fails; `uv` is not on PATH; Node 24 is not available; Docker CLI exists but its daemon is unreachable; PostgreSQL 17.2 exists off PATH while PostgreSQL 18 was not found at the checked standard location.
- Created `Docs/SCAFFOLD_RUNTIME_PLAN.md` with the local inventory, recommended isolated baseline-matching toolchain, exact dependency pins and lockfile method, bounded S2b file/run/check proposal, architecture-change implications, blocker/default decision, and source links.
- Recommended an isolated Python 3.13.18 + `uv` 0.13.10 + Node 24.22.3/npm 11.19.1 toolchain outside Git rather than generating committed lockfiles with the currently usable 3.12/22 runtimes. S2b remains gated on owner authorization for tool acquisition.
- Selected TypeScript 5.9.3 instead of the newer 7.0.2 line because `openapi-typescript` 7.13.0 declares `typescript: "^5.x"` as a peer dependency, and generated OpenAPI types are part of the delegated architecture.
- Pinned `hatchling==1.33.0` from the verified PyPI release after initially deferring the build-backend version.

### Checks

- Local version/path probes were read-only; the initial PowerShell probe had a syntax error, and a corrected probe was used.
- Primary-source/package-metadata checks covered Python, Node, Vite, FastAPI, Uvicorn, Pydantic, Hatchling, uv, npm lockfiles, React, TypeScript, React types, Vite plugin, and OpenAPI type generation.
- Not run: tests, builds, formatters, installs, migrations, benchmark, application commands, or scaffold generation (the work order is read-only and forbids them).

### Final handoff

- Changed paths: `Docs/SCAFFOLD_RUNTIME_PLAN.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Boundaries kept: no `Codex/` edit, no `Data/` inspection, no real data, no application/scaffold code, no installs, no global PATH change, no branch/commit/push, and no git-history change.
- Unresolved for Codex/owner: MD11 and tool-install authorization. The plan defaults to deferring PostgreSQL, migrations, and the worker from S2b, with health reporting them as not configured.
- No architecture change was made. The plan states the exact `Docs/ARCHITECTURE_AND_STACK.md` and `Docs/APPROVAL_PROPOSAL.md` updates that would be required only if a runtime baseline change is approved.
- Next: Codex reviews the plan and chooses the S2b route.

## 2026-11-29 — S2B-001 blocked

- Blocked before any tool installation: the first official `uv` download into gitignored `.local-tools/` failed with `There is not enough space on the disk`; D: has `114688` bytes free after Codex removed the incomplete 113 KB archive. No download completed, no tool versions were verified, no queue report was written, and no system/global changes were made.

## 2026-11-29 — Assigned task: UI-001 visual screen preview

### Progress

- Re-read `Codex/WORK_ORDER.md` (`UI-001`), `AGENTS.md`, `Codex/AGENT.md`, `Codex/COORDINATION.md`, `Docs/PRODUCT_BLUEPRINT.md`, `Docs/DESIGN_REVIEW.md`, `Docs/R1A_IMPLEMENTATION_BRIEF.md`, and this work log. Set `opencode/HANDOFF.json` to `UI-001` / `working` before implementation.
- Created `apps/web/preview/index.html`, a self-contained responsive preview with local CSS and minimal local JavaScript. It includes Home, Search, and Timeline views; the project desktop three-column layout; stacked narrow-screen layout; native buttons for navigation and evidence selection; semantic landmarks/labels; and `:focus-visible` styling.
- Home shows the sample-data notice, import invitation and expandable sample import summary, two source/coverage cards, and one descriptive evidence-backed observation with explicit limits. Search shows exact-phrase/source/date controls, synthetic retained excerpts with source/author/time precision, a contextual evidence panel, source-evidence/interpretation separation, and a disabled narrative AI answer. Timeline shows dated records, source badges, a separate unknown-date section, and unknown coverage limits.
- Created `apps/web/preview/README.md` with direct-open instructions, interactive controls, and the boundary between illustrative R1a layout and working functionality.
- Used only synthetic examples already present in the repository; did not inspect `Data/`, add dependencies, add a Vite scaffold, start a server, or call an external service.
- Captured desktop and narrow screenshots with local headless Chrome after the final edit.

### Checks

- Headless Chrome DOM checks at a 1440x1000 desktop window (1424x905 measured viewport) and a fixed 390x844 narrow viewport found no horizontal overflow on `body`, `.shell`, `.topbar`, `#view-search`, or `#view-timeline`. Narrow search controls collapse to one 309 px column.
- Interaction checks confirmed initial Home view, import preview expansion with `aria-expanded`, view switching to Search and Timeline, three visible watercolor results, evidence-panel updates from a search result and the unknown-date jump, and return to Home.
- Keyboard review confirmed native buttons for all navigation and evidence controls, a skip link, `aria-current` on the active view, and a visible `:focus-visible` CSS rule. No automated keyboard-event sequence was run.
- Screenshots were captured with `chrome.exe --headless=new --screenshot`; final PNGs were verified as 1440x1000 (`294200` bytes) and 390x844 (`102090` bytes).
- Screenshot limitation: this model could not visually read the PNG attachments, so visual confirmation of final rendering remains for Codex/owner review. Layout was checked with headless browser DOM geometry and interaction output instead; no visual pass is claimed.
- Not run: unit tests, builds, formatters, installs, migrations, server, external calls, branch, commit, push, or `Codex/` edits.

### Final handoff

- Changed paths: `apps/web/preview/index.html`, `apps/web/preview/README.md`, `apps/web/preview/screen.png`, `apps/web/preview/mobile.png`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Limitations: screenshots were generated locally but not visually inspected by this agent; the preview is a design prototype, not evidence that import, search, generation, or personal-insight features work. S2B-001 remains parked and was not resumed.
- Next: stop here so Codex can review the preview and show the owner the screen.

## 2026-11-29 — IG-RESEARCH-001 public Instagram export references

### Progress

- Re-read `Codex/WORK_ORDER.md` (`IG-RESEARCH-001`), `AGENTS.md`, `Codex/AGENT.md`, `Codex/COORDINATION.md`, `Docs/ARCHITECTURE_AND_STACK.md`, and this work log. Overwrote the completed `UI-001` handoff with `IG-RESEARCH-001` / `working` before research; did not continue or modify `UI-001`.
- Researched public Meta Help Center pages for export availability, HTML/JSON format, selectable date range and categories, storage/media-quality effects, unsent-message omissions, deletion windows, and loss of export access after profile deletion. Direct Help Center fetches returned HTTP 400, so official text was verified from indexed excerpts of the same Meta URLs; the Meta Newsroom article was fetched directly.
- Verified three public repositories from their READMEs, licenses, source files, tests where present, GitHub metadata, commits, and CI metadata: `rmaatougui/instagram-export-parser` (broad JSON/HTML report parser, AGPL-3.0-only), `RobinOehler/unfollowtool-export-parsers` (followers/following variants, MIT), and `SoumiryaSarangi/DM-Rewind` (DM JSON/HTML viewer, MIT with bundled BSD-3-Clause/OFL 1.1 components). Recorded exact supported formats/features, maintenance snapshots, licenses, and reusable lessons.
- Created `opencode/INSTAGRAM_IMPORT_REFERENCES.md` with official-source links, project analysis, a hazard table for split message files, timestamp units, encoding, media URI paths, duplicate identity, and source attribution, plus a build-vs-reuse recommendation. The hazard table separates verified public facts from hypotheses Codex must check in Rohan's export.
- Did not open, enumerate, quote, or process `Data/` or any private export. Did not add private details to the note or Git. Did not edit `Codex/`, application code, project docs, dependencies, or architecture.

### Checks

- Public sources only: no private data source, credential, export, or personal content was accessed.
- Official Meta claims were limited to indexed Meta Help Center text and one directly fetched Meta Newsroom page; third-party summaries were not used as authority for official claims. One web search returned HTTP 429; later searches succeeded.
- Repository facts were checked against each project's own files and GitHub metadata; repository tests were not run locally. Stars, issues, commits, and CI runs were recorded as 2026-11-29 snapshots.
- No application tests, formatters, installs, builds, migrations, server, external service calls, branch, commit, or push were run. No architecture change was made.
- The references note makes no claim about the contents of Rohan's export and explicitly marks export-specific items for Codex verification.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_IMPORT_REFERENCES.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Next: stop here so Codex can use the references note during its separate export analysis. `UI-001` and `S2B-001` remain outside the current task and were not resumed.

## 2026-11-29 — IG-DOC-002 import preview copy and edge cases

### Progress

- Re-read `Codex/WORK_ORDER.md` (`IG-DOC-002`), `AGENTS.md`, `Codex/AGENT.md`, `Codex/COORDINATION.md`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, the completed `opencode/INSTAGRAM_IMPORT_REFERENCES.md`, and this work log. Overwrote the prior `IG-RESEARCH-001` handoff with `IG-DOC-002` / `working` before drafting.
- Created `opencode/INSTAGRAM_PREVIEW_UX.md` as a short, reviewable proposal for the first read-only import preview screen. It covers plain-language category labels, source counts, export coverage, actor-match badges, missing media, safe text repair, and the separation of Rohan's words from other senders' messages and creators' captions.
- Added four preview states: unrecognized export, partial/read-error export, available records with exclusions, and clean preview. Each state avoids treating an absent category as no activity and avoids claiming complete account history.
- Listed seven decisions Rohan must make before any later durable import, explicitly stating that this research request and preview do not grant import, media-copy, external-AI, or cloud consent.
- Added seven acceptance questions focused on accurate counts, state distinctions, authorship boundaries, disclosed transforms/missing media, and the absence of enabled import consent.
- Did not inspect or enumerate `Data/` or any private export, and did not quote or copy personal content. Did not change architecture, `Codex/`, `Docs/`, application code, dependencies, or decisions.

### Checks

- No private data source, credential, export, or personal content was accessed or included.
- The proposal was checked against `Codex/INSTAGRAM_IMPORT_PLAN.md` for the first-import category policy, source-count and evidence expectations, actor/time/media rules, and the requirement to keep preview separate from vault import.
- No tests, builds, installs, formatters, migrations, server, external service calls, branch, commit, or push were run.
- No architecture, product decision, or durable-import consent was changed or inferred.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_PREVIEW_UX.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Next: stop here so Codex can review the proposed screen copy, edge states, owner questions, and acceptance questions before any preview implementation.

## 2026-11-29 — IG-DOC-003 correct preview wording

### Progress

- Re-read `Codex/WORK_ORDER.md` (`IG-DOC-003`) and the current `opencode/INSTAGRAM_PREVIEW_UX.md` and `Codex/INSTAGRAM_IMPORT_PLAN.md`. Overwrote the prior `IG-DOC-002` handoff with `IG-DOC-003` / `working` before editing.
- Replaced the top-banner promise “Nothing has been saved” with “Nothing has been imported into the durable vault,” qualified media-copy wording, noted that temporary local preview artifacts may be written, and applied the same precise wording to related category, missing-media, decision, and acceptance lines.
- Replaced the identity-claim badge with **Possible match to you** based on the current profile name as a candidate, added **Confirmed as you** as a later explicit state, and updated category/author-claim wording so possible or uncertain matches are context only until Rohan confirms the alias or stronger evidence is found.
- Preserved the reviewed five-section structure and made no new product or architecture decisions. No other file was substantively revised.
- Did not inspect or enumerate `Data/` or any private source and did not quote or copy personal content.

### Checks

- Searched the revised note for the removed phrases and remaining save/copy/match claims; only the intended durable-vault wording and explicit uncertain-match decision wording remain.
- No tests, builds, installs, formatters, migrations, server, external service calls, branch, commit, or push were run.
- No architecture, `Codex/`, `Docs/`, application code, dependency, or decision changes were made.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_PREVIEW_UX.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Next: stop here so Codex can verify the two wording corrections.

## 2026-11-29 — IG-DOC-004 align preview with saved-post first slice

### Progress

- Re-read `Codex/WORK_ORDER.md` (`IG-DOC-004`), `AGENTS.md`, `Codex/AGENT.md`, the current `opencode/INSTAGRAM_PREVIEW_UX.md`, and the updated `Codex/INSTAGRAM_IMPORT_PLAN.md`. Overwrote the prior `IG-DOC-003` handoff with `IG-DOC-004` / `working` before editing.
- Moved **Posts you saved** to the first row of the category table and described the later saved-post library as searching retained creator captions and usernames, showing the original post link and save date from the export, labelling captions as creator text, and not treating title as a primary search path.
- Added the Codex-plan count of 714 posts present in both liked and saved export records while keeping like and save separate actions with their own dates. Stated that the original link may later fail and cannot be assumed to open on Instagram.
- Preserved the `IG-DOC-003` durable-vault, uncertainty, preview-state, authorship, and consent wording and the short five-section structure. Added one acceptance question for the saved-post-first review point.
- Did not inspect or enumerate `Data/` or any private source. The 714 count came only from `Codex/INSTAGRAM_IMPORT_PLAN.md`. No personal content was quoted or copied.

### Checks

- Verified the revised category table, saved-library wording, 714 overlap line, and added acceptance question by reading the edited sections.
- Confirmed the removed `IG-DOC-003` phrases remained absent and no claim was added that an Instagram link still opens.
- No tests, builds, installs, formatters, migrations, server, external service calls, branch, commit, or push were run.
- No architecture, `Codex/`, `Docs/`, application code, dependency, or decision changes were made.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_PREVIEW_UX.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Next: stop here so Codex can verify the saved-post-first preview proposal.

## 2026-11-29 — Q-IG-001 read-only preview code review

### Progress

- After Codex accepted `IG-DOC-004`, took the first ready queued item from `Codex/QUEUE.md` and overwrote the `IG-DOC-004` handoff with `Q-IG-001` / `working` before review.
- Read only `Codex/INSTAGRAM_IMPORT_PLAN.md`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, and `scripts/instagram_export_preview.py`. Did not inspect or enumerate `Data/`, execute the script, run tests, or change application code.
- Created `opencode/INSTAGRAM_PREVIEW_CODE_REVIEW.md` with file/line references and suggested fixes. Confirmed defects: mixed-precision UTC window ordering, unhandled malformed profile shape, missing seconds-timestamp fallback for messages, sorting by raw saved timestamp, global `available` status despite absent categories, non-actionable diagnostics without a per-file manifest, incomplete aggregate resource limits, and unhandled CLI exceptions.
- Recorded privacy and path-safety positives, including aggregate-only stdout, `Data/`-scoped in-repo private output, root containment on source reads, preserved original text, and candidate-only owner matching. Separated remaining privacy/path/resource ideas into future hardening rather than confirmed defects.
- No personal content was quoted or copied. No architecture, `Codex/`, `Docs/`, application code, dependency, or decision was changed.

### Checks

- Static review covered all three assigned files in full against the plan's preview scope, category policy, owner-match rule, time rule, manifest requirement, privacy boundary, and resource-limit expectations.
- Verified that the review distinguishes eight confirmed defects/gaps from eight future hardening ideas and includes exact file/line references for each confirmed finding.
- No script, test, formatter, build, install, migration, server, network call, branch, commit, or push was run. No runtime behavior was claimed or observed.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_PREVIEW_CODE_REVIEW.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- Next: stop here so Codex can triage the confirmed defects before the full preview gate. `Q-IG-002` was not started.

## 2026-11-29 — Q-IG-002 synthetic fixture specification

### Progress

- Took `Q-IG-002` from `Codex/QUEUE.md` after `Q-IG-001` was reviewed and overwrote the prior handoff with `Q-IG-002` / `working` before writing.
- Re-read `Codex/WORK_ORDER.md`, `Codex/QUEUE.md`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, and `opencode/INSTAGRAM_IMPORT_REFERENCES.md`; worked only on the queued specification.
- Created `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`. It names fully invented JSON shapes for split message parts, both timestamp units, strict text repair, duplicate messages, share-with-content, owner-name ambiguity including a casefold candidate and a lookalike name, liked/saved overlap, saved collections, comments, absent and unreadable categories, and local/web-only/missing media references.
- Specified expected redacted summary counts and statuses for a core fixture plus three named variants: absent liked category, unreadable liked shape, and media paths. Current-preview media behavior is separated from the future full-preview media-availability target.
- During self-review, added the casefold alias to the message shape and corrected the saved-library collection selector to the current adapter's collection-level selector while retaining the member-specific selector on the collection row.

### Checks

- Checked message, action, collection, and comment counts against the current adapter's counting logic, including casefold owner matching, seconds fallback, share exclusion, invalid URL/time handling, and latest-window formatting.
- Verified the specification contains invented names, captions, shortcodes, and `example.invalid` URLs only. No fixture directories, JSON files, or tests were created.
- No `Data/` path was opened or enumerated. No script, test, formatter, build, install, migration, server, external call, branch, commit, or push was run.
- No `Codex/`, `Docs/`, application code, dependency, architecture, or decision change was made.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no implementation change was requested or made.
- Next: stop here so Codex can review the synthetic fixture specification before any fixture or test work is authorized.

## 2026-11-29 — Q-IG-003 final preview code review addendum

### Progress

- Took `Q-IG-003` from `Codex/QUEUE.md` after `Q-IG-002` was reviewed and overwrote the prior handoff with `Q-IG-003` / `working` before beginning.
- Re-read the current `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, the earlier `opencode/INSTAGRAM_PREVIEW_CODE_REVIEW.md`, and the synthetic fixture specification. Did not inspect or enumerate `Data/`, execute the script, edit code, or add tests.
- Created `opencode/INSTAGRAM_PREVIEW_REVIEW_ADDENDUM.md`. It records only the still-open confirmed gaps, a concise disposition of C1–C8, and scope notes for collection membership identity, safe local output, and path/media hardening.
- Confirmed C1–C5 and C7 are resolved in the current code; C6 remains the full-preview reconciliation gate; C8 is fixed for structured CLI failures but not for transaction-wide output replacement.
- Added three still-open findings: A1 per-file manifest/reconciliation and attempted-versus-accepted count semantics; A2 saved-collection status can report `available` despite invalid/skipped membership entries; A3 private outputs are replaced per file rather than as one transaction.
- Verified queue slip (1) was already corrected in Q-IG-002: saved library rows carry collection root selectors, while member-specific selectors live under `saved_collections[].members[]`.
- Corrected the two remaining fixture-spec slips: diagnostics are `category` and `code` only with status in category summaries, and each synthetic `Media.dict` entry has one URL. Reconciled collection counts remain `media_references: 2`, `valid_post_urls: 1`, `invalid_post_urls: 1`, `matching_saved_posts: 1`.

### Checks

- Static review used only current source files and Codex plan text; line references were taken from the files as read. No runtime behavior was claimed or observed.
- Re-read the edited specification sections to verify the two-slip correction and count reconciliation.
- No script, test, formatter, build, install, migration, server, external call, branch, commit, or push was run.
- No `Codex/`, `Docs/`, application code, dependency, architecture, or decision change was made.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_PREVIEW_REVIEW_ADDENDUM.md`, `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no implementation change was requested or made.
- Next: stop here so Codex can review the addendum and the two fixture-spec corrections.

## 2026-11-29 — Q-IG-004 Posy saved-library reference

### Progress

- Took `Q-IG-004` from `Codex/QUEUE.md` after `Q-IG-003` was reviewed and overwrote the prior handoff with `Q-IG-004` / `working` before beginning.
- Read only primary `theacmajor/posy` GitHub sources: repository page and commit history, README, `parser.py`, `store.py`, `indexer.py`, `categorize.py`, `config.py`, `package.json`, `main.py`, and `LICENSE`. No third-party summaries or private sources were used.
- Created `opencode/SAVED_LIBRARY_REFERENCE_REVIEW.md`. It records exact HTML/JSON shapes Posy accepts, local storage/dashboard behavior, maintenance and MIT license evidence, a comparison with `Codex/INSTAGRAM_IMPORT_PLAN.md`, and ideas worth adapting.
- Confirmed from source that Posy's JSON parser expects `string_map_data` / `string_list_data` with `Saved on` / `Saved On`, `href`, and epoch `timestamp`; it has no rule for `label_values` rows, so the published parser would not handle a `saved_posts.json` / `saved_collections.json` archive. Its JSON path also does not attach nested collection membership.
- Recommended ideas-only reuse: collection-first browsing, exact caption/username search, grid/list views, honest empty states, and no automatic fetching. Reuse of the parser or flat JSON/CSV plus `localStorage` storage does not fit the plan's PostgreSQL evidence, manifest, identity, policy, and reconciliation requirements.

### Checks

- Source facts are separated from labelled inferences and linked to primary repository URLs; no Posy code was copied or executed.
- No `Data/` path was opened or enumerated; no export content or personal collection names from Posy's config were copied into the note.
- No application tests, builds, installs, formatters, migrations, server, external service calls, branch, commit, or push were run. The only network reads were the listed primary GitHub URLs.
- No `Codex/`, `Docs/`, application code, dependency, architecture, or decision change was made.

### Final handoff

- Changed paths: `opencode/SAVED_LIBRARY_REFERENCE_REVIEW.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no implementation change was requested or made.
- Next: stop here so Codex can review the Posy reference and recommendation.

## 2026-11-29 — Q-IG-005 full-preview reconciliation proposal

### Progress

- Took `Q-IG-005` from `Codex/QUEUE.md` after `Q-IG-004` was reviewed. Set `opencode/HANDOFF.json` to `Q-IG-005` / `working` before beginning.
- Re-read `Codex/QUEUE.md`, `Codex/WORK_ORDER.md`, `Codex/COORDINATION.md`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, the current `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, and `opencode/INSTAGRAM_PREVIEW_REVIEW_ADDENDUM.md`.
- Created `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md` as a review-only contract for a later full preview. It defines source-file/source-row/attempted/accepted/skipped/failed/unavailable semantics, a per-file manifest, a per-record outcome stream, redacted diagnostics, checksum and version references, canonical event versus non-event counts, and a reviewer sum check before inbox removal.
- Noted that the current adapter and plan already contain the collection counters from A2; the proposal treats C6/A1 manifest reconciliation and A3 complete output-set commit as the remaining full-preview gates.
- Used only invented paths, checksums, shortcodes, selectors, reason codes, and arithmetic. No private export value or real personal content was quoted or copied.

### Checks

- Checked the proposal against the queue wording for all required elements: per-file manifest, per-record outcomes, attempted/accepted/intentionally skipped/failed/unavailable files, source checksums, parser and policy versions, redacted diagnostics, invented examples, source-row versus canonical-event distinction, and reviewer sum verification before inbox removal.
- Reconciled the invented arithmetic example: 16 attempted source rows = 13 accepted + 2 skipped + 1 failed; accepted rows produce 11 canonical events plus separate non-event records.
- No `Data/` path was opened or enumerated. No script, test, formatter, build, install, migration, server, network call, branch, commit, or push was run.
- No `Codex/`, `Docs/`, application code, dependency, architecture, fixture, test, or decision change was made.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no implementation change was requested or made.
- Next: stop here so Codex can review the proposed reconciliation contract before any full-preview implementation is authorized.

## 2026-11-29 — Q-IG-006 synthetic preview_core fixture

### Progress

- Took `Q-IG-006` from `Codex/QUEUE.md` after `Q-IG-005` was reviewed and set `opencode/HANDOFF.json` to `Q-IG-006` / `working` before beginning.
- Read the queue item, `Codex/WORK_ORDER.md`, `Codex/COORDINATION.md`, and the full `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`. Checked the existing synthetic fixture location before creating directories.
- Created only the `preview_core` JSON tree under `tests/fixtures/synthetic/instagram/preview_core/`: profile, both message parts, liked list, saved list, saved collections, post comments, and reel comments.
- Used only invented names, captions, URLs, shortcodes, dates, and selectors from the specification. The mojibake repair case remains a literal JSON `\u0082` escape in the message and saved caption. No variant fixtures were created.
- No spec ambiguity was identified, so no new parser rule was inferred or added.

### Checks

- Verified the fixture tree contains exactly the eight expected JSON files and re-read the two files containing `\u0082` escapes to confirm the escape was preserved.
- Checked the written shapes and values against section 2 of the fixture specification, including the two message parts, both timestamp units, share and malformed cases, liked/saved overlap, collection member selector layout, and both comment file roots.
- No `Data/` path was opened or enumerated. No parser/test run, build, install, formatter, migration, server, network call, branch, commit, or push was performed.
- No `Codex/`, `Docs/`, application code, dependency, architecture, or decision change was made.

### Final handoff

- Changed paths: `tests/fixtures/synthetic/instagram/preview_core/personal_information/personal_information/personal_information.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_1.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_2.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/likes/liked_posts.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_posts.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/post_comments_1.json`, `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/reels_comments.json`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no tests or parser runs were attempted.
- Next: stop here so Codex can review the synthetic fixture tree before any fixture test work is authorized.

## 2026-11-29 — Q-IG-007 reconcile proposal with Codex decisions

### Progress

- Took `Q-IG-007` from `Codex/QUEUE.md` after `Q-IG-006` was reviewed and set `opencode/HANDOFF.json` to `Q-IG-007` / `working` before beginning.
- Read the updated adapter boundary and “Reconciliation decisions for the full preview” in `Codex/INSTAGRAM_IMPORT_PLAN.md`, plus the existing `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`. Did not edit `Codex/`, application code, fixtures, or `Data/`.
- Revised the proposal so every discovered file is inventoried with relative path, byte size, category, discovery/selection state, and inventory status, while only selected files are hashed, parsed, and given row outcomes. Excluded files now record `checksum_status: not_computed_by_policy`.
- Split reconciliation into separate top-level and nested collection-media ledgers, each using `attempted = eligible + intentionally_skipped + failed`. The examples now show a valid collection parent eligible while a nested member fails, without combining denominators.
- Replaced preview `accepted`/canonical-event language with eligible preview candidates and deterministic source keys. The durable import equation is documented as a separate later stage with corrections and conflict detection.
- Kept share-bearing messages eligible, with authored text, shared text, and boilerplate as separate payload roles. Removed the earlier example that skipped an entire share-bearing message and reconciled the invented arithmetic as top-level `16 = 14 + 1 + 1` and nested `3 = 2 + 0 + 1`.
- Tightened the private output-set rule to one versioned `COMPLETE.json` marker, written last and verified by consumers before outputs are used.

### Checks

- Re-read the revised proposal and searched it for stale share-skip and old accepted/canonical-event arithmetic; only the intended negative statements remain.
- Confirmed the revised examples cover selected, excluded, and unavailable file manifests; eligible share-bearing messages; separate collection parent/nested failure ledgers; intentional skip; failed row; and unavailable file.
- No `Data/` path was opened or enumerated. No parser, test, build, install, formatter, migration, server, network call, branch, commit, or push was run.
- No architecture, `Codex/`, `Docs/`, application code, dependency, fixture, or decision change was made.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no implementation change was requested or made.
- Next: stop here so Codex can review the reconciliation proposal against its recorded decisions.

## 2026-11-29 — Q-IG-008 synthetic preview edge variants

### Progress

- Took `Q-IG-008` from `Codex/QUEUE.md` after `Q-IG-007` was reviewed and set `opencode/HANDOFF.json` to `Q-IG-008` / `working` before beginning.
- Read sections 4–6 of `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md` and the existing `preview_core` files. Created the three variant roots as self-contained trees so the CLI can be pointed at each root. No `Data/` path was accessed.
- `preview_absent_likes` copies the core tree but omits `liked_posts.json`. `preview_unreadable_likes` copies the core tree but replaces only `liked_posts.json` with `{"unexpected": "shape"}`. `preview_media_paths` copies the core tree, adds `message_3.json`, and adds one placeholder file for the local photo reference; the web-only video and missing file reference have no local file.
- No spec ambiguity was identified. The queue phrase “placeholder media” was implemented as one small text placeholder at the local photo path because the spec says media paths are references only and expects local/web-only/missing availability; no new parser rule was inferred.

### Exact paths created

- `tests/fixtures/synthetic/instagram/preview_absent_likes/personal_information/personal_information/personal_information.json`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/messages/inbox/thread_alpha/message_1.json`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/messages/inbox/thread_alpha/message_2.json`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/saved/saved_posts.json`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/saved/saved_collections.json`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/comments/post_comments_1.json`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/comments/reels_comments.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/personal_information/personal_information/personal_information.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/messages/inbox/thread_alpha/message_1.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/messages/inbox/thread_alpha/message_2.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/likes/liked_posts.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/saved/saved_posts.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/saved/saved_collections.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/comments/post_comments_1.json`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/comments/reels_comments.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/personal_information/personal_information/personal_information.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/messages/inbox/thread_alpha/message_1.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/messages/inbox/thread_alpha/message_2.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/messages/inbox/thread_alpha/message_3.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/likes/liked_posts.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/saved/saved_posts.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/saved/saved_collections.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/comments/post_comments_1.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/comments/reels_comments.json`
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/media/photos/local_photo.jpg`

### Checks

- Verified tree contents by file listing: absent likes has 7 files and no `liked_posts.json`; unreadable likes has 8 files with the specified object shape; media paths has 9 JSON files plus 1 placeholder media file, with no `media/files/missing_file.jpg`.
- Re-read the unreadable likes file and media-path message; they match the fixture specification exactly. All copied synthetic files use the existing invented values only.
- No `Data/` path was opened or enumerated. No parser, test, build, install, formatter, migration, server, network call, branch, commit, or push was run.
- No `Codex/`, `Docs/`, application code, dependency, architecture, or decision change was made.

### Final handoff

- Changed paths: the 25 exact fixture paths listed above, `opencode/WORK_LOG.md`, and `opencode/HANDOFF.json`.
- No architecture conflict was identified; no implementation change was requested or made.
- Next: stop here so Codex can review the synthetic edge variants before any parser test work is authorized.

## 2026-11-29 — IG-INV-010 Instagram file inventory

### Progress

- Set `opencode/HANDOFF.json` to `IG-INV-010` / `working` before implementation.
- Read `Codex/WORK_ORDER.md`, `Codex/AGENT.md`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, the reconciliation proposal, the adapter, the CLI, the work log, and the synthetic fixture tree listing. No `Data/` path was accessed.
- Added an inventory-only manifest builder to `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`. It walks the resolved export root without following directory symlinks, bounds traversal by file count and depth, inventories discovered files plus absent expected selected paths, and records root-relative POSIX path, byte size when known, category, discovery, selection, inventory status, checksum status, source SHA-256, parser version, inventory policy version, and redacted code diagnostics.
- Selected categories are profile, messages matching `message_*.json` under the activity messages folder, liked posts, saved posts, saved collections, post comments, and reel comments. All other discovered files are `excluded_by_policy` and are not opened or hashed. Selected regular files inside the root are hashed with streaming SHA-256 under existing per-file and total-byte limits; failures and symlinks/non-regular/path-escape cases produce explicit unavailable statuses without reading content outside the root.
- Bumped `PARSER_VERSION` from `instagram-preview-1` to `instagram-preview-2-inventory`. The adapter now returns the inventory manifest as a fifth value and adds only inventory counts to the redacted CLI summary.
- Updated `scripts/instagram_export_preview.py` to write `manifest.json` with `phase: inventory_only` into the optional private output directory alongside the existing private preview files. No `reconciled` status, row outcomes, reconciliation report, PostgreSQL write, or completion marker was added; those remain later slices.
- No new tests, dependencies, database work, network/media fetch, or UI work were added. `Codex/` was not changed.

### Checks

- Command: `python scripts/instagram_export_preview.py tests/fixtures/synthetic/instagram/preview_core`; result: `{"inventory": {"excluded": 0, "inventoried": 8, "selected": 8, "unavailable": 0}}` with no diagnostics. This confirms the core root has eight selected JSON files.
- Command: `python scripts/instagram_export_preview.py tests/fixtures/synthetic/instagram/preview_media_paths`; result: `{"inventory": {"excluded": 1, "inventoried": 10, "selected": 9, "unavailable": 0}}` with no diagnostics.
- Command: `python scripts/instagram_export_preview.py tests/fixtures/synthetic/instagram/preview_absent_likes`; result: `{"inventory": {"excluded": 0, "inventoried": 8, "selected": 8, "unavailable": 1}}` and one redacted `FileNotFoundError` diagnostic for the liked category.
- Command: `python scripts/instagram_export_preview.py tests/fixtures/synthetic/instagram/preview_unreadable_likes`; result: `{"inventory": {"excluded": 0, "inventoried": 8, "selected": 8, "unavailable": 0}}` and one `unknown_shape` diagnostic for the liked category.
- In-process manifest check on `preview_media_paths` via a Python one-liner using `preview_export` reported `phase: inventory_only`, `selected: 9`, `excluded: 1`, one matching placeholder entry, `placeholder_selection: excluded_by_policy`, `placeholder_checksum_status: not_computed_by_policy`, and `placeholder_inventory_status: available`. This confirms the placeholder media file is inventoried as excluded and is not hashed.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitation: checks intentionally used no `--private-output-dir`, so the on-disk `manifest.json` write path was not exercised. Manifest content was verified in-process on the synthetic media-path root instead.
- Not run: tests, formatters, lint, type checking, installs, builds, migrations, servers, network calls, branch/commit/push, or any command against `Data/`.
- Architecture conflict: none identified. This remains a read-only preview slice separate from canonical records and PostgreSQL.

## 2026-11-29 — IG-INV-010 review correction: fail-closed inventory traversal

### Progress

- Set `opencode/HANDOFF.json` to `IG-INV-010` / `working` before the correction.
- Re-read `Codex/WORK_ORDER.md` and the current inventory traversal code and CLI error boundary. No `Data/` path was accessed.
- Added an `onerror` callback to the inventory `os.walk` call that re-raises traversal errors instead of allowing `os.walk` to silently skip unreadable directories. The adapter still lets the CLI catch `OSError` and emit only the redacted exception class name.
- Added a root validation inside `_inventory_export` so a missing or non-directory root raises `ValueError` before any manifest entries are produced. This prevents a superficially valid inventory if the private helper is called directly.
- Kept the change inside the inventory-only slice: no parsing policy, private output layout, dependency, test, database, network, or UI change was made.

### Checks

- Command: `python -c "import subprocess,sys; r=subprocess.run([sys.executable,'scripts/instagram_export_preview.py','tests/fixtures/synthetic/instagram/preview_core/personal_information/personal_information/personal_information.json'],capture_output=True,text=True); print('exit='+str(r.returncode)); print('stdout='+repr(r.stdout)); print('stderr='+repr(r.stderr))"`
- Result: `exit=2`, `stdout=''`, `stderr='{"status": "error", "code": "ValueError"}\n'`. This confirms a synthetic non-directory root cannot produce inventory output and that the CLI error contains no path.
- Limitation: the unreadable-directory traversal path was implemented but not separately exercised because the correction requested one focused synthetic CLI check. No synthetic unreadable directory was added.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Not run: additional CLI checks, tests, formatters, lint, type checking, installs, builds, migrations, servers, network calls, branch/commit/push, or any command against `Data/`.
- Architecture conflict: none identified.
- Next: stop here for Codex review.

## 2026-11-29 — Q-IG-009 Instagram data-flow audit

### Progress

- Confirmed `Codex/WORK_ORDER.md` marks `IG-INV-010` completed and reviewed, then took the first incomplete queued item, `Q-IG-009`, from `Codex/QUEUE.md`. Set `opencode/HANDOFF.json` to `Q-IG-009` / `working` before beginning.
- Re-read `Codex/AGENT.md`, `Codex/QUEUE.md`, `Codex/COORDINATION.md`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, the current Instagram adapter and CLI, the revised reconciliation proposal, the synthetic fixture specification, and the v1 domain record contract. No `Data/` path was accessed.
- Created `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`. It maps profile, messages, liked posts, saved posts, saved collections, post comments, and reel comments from source fields to current private preview output, intended durable evidence/event/entity fields, and fields that would be lost if the archive were removed while private outputs were retained.
- The audit cites local code and document line numbers rather than proposing a new architecture decision. It records twelve concrete gaps: absent row-level message/comment/profile output, no liked-only output, no outcomes/reconciliation files, mixed parent/nested collection denominators, zero rather than unknown unavailable-file row counts, unseparated share roles, unrepresented message media references, missing text-transform version, unconfirmed owner alias state, no validated durable bundle, no completion marker/transaction-wide replacement, and stale output-count documentation in the plan.
- Kept the queue boundaries: no application code, test, dependency, database, network, UI, Git history, or `Codex/` change was made.

### Checks

- Static documentation and code review only. No parser command, test, formatter, lint, type check, build, install, migration, server, network call, branch, commit, or push was run.
- No synthetic fixture was opened as export input and no real export was inspected. The audit's source-field descriptions are based on adapter parsing paths, the synthetic fixture specification, the import plan, the reconciliation proposal, and the v1 domain contract, with line citations in the audit.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitation: this is a static review, not a runtime verification of private output files or a sanctioned change to `Codex/INSTAGRAM_IMPORT_PLAN.md`; the stale plan output description is flagged for Codex.
- Architecture conflict: none identified; the audit does not make an architecture decision.
- Next: stop here for Codex review.

## 2026-11-29 — Q-IG-010 synthetic source-row map for reconciliation

### Progress

- Confirmed `Codex/WORK_ORDER.md` still marks `IG-INV-010` completed and reviewed, and that `Codex/QUEUE.md` marks `Q-IG-009` completed and reviewed. Took `Q-IG-010` as the first incomplete queue item and set `opencode/HANDOFF.json` to `Q-IG-010` / `working` before beginning.
- Read the four synthetic roots under `tests/fixtures/synthetic/instagram/`, the current preview adapter, the synthetic fixture specification, and `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`. No `Data/` path or private source was accessed.
- Created `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`. It maps every selected category's JSON array and row selector, gives the top-level and nested selector forms, identifies the nested `Media` field index and the two media entries, and cites exact fixture and adapter lines.
- The map records existing coverage for structurally valid rows, field-invalid rows, duplicate message rows, share-bearing messages, absent `liked_posts.json`, wrong-shape “unreadable” likes, excluded media, local/web/missing message media references, and the one valid-plus-invalid nested collection pair.
- It states ten concrete gaps that would block a meaningful row-ledger check: no expected row-level oracle, no emitted outcomes or ledger fields, no `invalid_item` rows, no intentional-skip policy or fixture, no true file-unavailable case, thin nested coverage, absent malformed collection-parent branches, unparsed message media references, unseparated payload roles, and no file-level variants outside likes.

### Checks

- Static fixture and code review only. No parser command, test, formatter, lint, type check, build, install, migration, server, network call, branch, commit, or push was run.
- Confirmed the absent-likes root's `your_instagram_activity/` directory contains only `comments/`, `messages/`, and `saved/`, and that the media-path root contains `your_instagram_activity/media/photos/local_photo.jpg`.
- No fixture or application code was edited; no synthetic root was passed to the CLI.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitation: this is a fixture mapping for design review, not runtime verification or a change to parsing policy. No expected row-level outcome data exists yet in the repository.
- Architecture conflict: none identified; the map does not change the reconciliation contract.
- Next: stop here for Codex review.

## 2026-11-29 — IG-ROW-011 action-row outcomes and scoped reconciliation

### Progress

- Set `opencode/HANDOFF.json` to `IG-ROW-011` / `working` before implementation.
- Read `Codex/WORK_ORDER.md`, `Codex/INSTAGRAM_IMPORT_PLAN.md`, `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, the current adapter and CLI, and the four synthetic Instagram roots. No `Data/` path was accessed.
- Added redacted `outcomes.jsonl` records for every visited liked, saved, and saved-collection top-level row plus every visited nested collection media row. Each attempted row carries a batch-local `ROW-*` key, category, ledger, relative path, selector, terminal disposition, reason/warning codes where applicable, parser version, action policy version, and a manifest checksum reference only when the manifest has a computed checksum.
- Added file-level unavailable outcomes for absent, unreadable, wrong-shape, invalid-JSON, oversize, non-regular, and path-escape selected files. These outcomes use `source_row_key: null`, `selector: null`, and `terminal_disposition: null`; parsed JSON `null` roots now follow the wrong-shape/unavailable path for likes, saves, and collections.
- Kept structurally valid liked/saved rows eligible when their action timestamp is missing or invalid. They emit `unknown_time`, preserve the raw timestamp in private saved-library output, set `saved_at_utc` to `null`, and do not invent a normalized date. Invalid URLs and malformed rows fail without candidates; repeated rows remain separate attempts; nested collection members still have no fabricated timestamp.
- Added private `reconciliation.json` with `phase: action_rows_only`, covered and explicitly not-yet-evaluated categories, separate per-category and batch totals for `top_level` and `nested_media_refs`, preview candidate counts, warning/outcome counts, null counts for unavailable files, equation checks for `attempted = eligible + intentionally_skipped + failed`, and an overall status limited to `partial` or `incomplete`.
- Bumped `PARSER_VERSION` from `instagram-preview-2-inventory` to `instagram-preview-3-action-rows` and added `ACTION_ROWS_POLICY_VERSION = "action-rows-1"`. The existing `manifest.json` remains explicitly `inventory_only`; no `COMPLETE.json` or durable/vault record was added.
- Updated the CLI to write `outcomes.jsonl` and `reconciliation.json` into the operator-selected private directory alongside the existing private outputs. CLI stdout still prints only the aggregate preview summary.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows -v`. First run found one incorrect test expectation for core overlap (`2`, not `1`); the expectation was corrected and the final run reported `Ran 5 tests in 1.719s` / `OK`. Only this focused module was run.
- `preview_core` assertions confirmed liked `3 = 2 eligible + 0 skipped + 1 failed`, saved `3 = 2 + 0 + 1`, collection parents `1 = 1 + 0 + 0`, and nested media `2 = 1 + 0 + 1`; top-level and nested ledgers remain distinct. The core run also produced two overlap rows, two saved-library rows, one collection row, nine unique attempted outcome keys, and matching preview candidate counts.
- `preview_absent_likes` and `preview_unreadable_likes` assertions confirmed one unavailable liked file outcome each with null source-row key, null row counts, and `absent` / `unknown_shape` reasons. A temporary synthetic root with JSON `null` action roots confirmed the same wrong-shape/unavailable treatment for all three action categories.
- A temporary synthetic case with valid post URLs and invalid action times confirmed both rows remain eligible with `unknown_time`, saved-library `saved_at_utc: null`, preserved raw timestamp, and no fabricated date.
- The CLI check wrote private outputs to a `tempfile.TemporaryDirectory` outside the repository. It confirmed `outcomes.jsonl` and `reconciliation.json` parse correctly, `manifest.json` remains `inventory_only`, no `COMPLETE.json` exists, and tested source values do not appear in outcomes or CLI stdout.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`, `tests/unit/test_instagram_action_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Not run: full test suite, formatters, lint/type checks, installs, builds, migrations, network calls, UI, or any command against `Data/`. No dependency, architecture, canonical record, PostgreSQL, branch, commit, or push change was made.
- Limitations: this remains a read-only scoped preview. Messages, comments, profile rows, completion-marker verification, and durable evidence are explicitly not reconciled; no clean-import or inbox-removal claim is made.
- Architecture conflict: none identified. The work order's contract was implemented without changing Codex-owned files.
- Next: stop here for Codex review of the action-row outcomes and scoped reconciliation.

## 2026-11-29 — IG-ROW-012 ledger independence correction

### Progress

- Set `opencode/HANDOFF.json` to `IG-ROW-012` / `working` before implementation.
- Read the completed `Codex/WORK_ORDERS/IG-ROW-011.md`, the reconciliation decisions in `Codex/INSTAGRAM_IMPORT_PLAN.md`, the current adapter, and `tests/unit/test_instagram_action_rows.py`. No `Data/` path was accessed and `Q-IG-011` was not started.
- Corrected per-category ledger availability: an absent or wrong-shape likes/saves file nulls only its `top_level` ledger, while its `nested_media_refs` ledger remains the structural zero; an unavailable saved-collections file nulls both ledgers. Parsed empty arrays keep their observed zero counts because only unavailable files are nulled.
- Derived `totals_by_ledger.top_level` from the three top-level category ledgers, null if any is unknown. Derived `totals_by_ledger.nested_media_refs` from the saved-collections nested ledger only, null only when saved-collections is unavailable. Equation checks remain separate and the scoped status remains `partial` or `incomplete`.
- Updated only the focused synthetic assertions for absent likes, wrong-shape likes, and JSON `null` action roots. They now require liked top-level nulls, liked/saves nested structural zeros, preserved collection nested counts of `2 = 1 eligible + 0 skipped + 1 failed`, and null nested totals only when saved-collections is unavailable. Existing redaction, candidate-count, unknown-time, CLI-output, and five-case data-integrity assertions were retained.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows -v`. Final result: `Ran 5 tests in 2.310s` / `OK`. Only this focused module was run.
- `preview_absent_likes` and `preview_unreadable_likes` confirmed null liked top-level counts, zero liked nested counts, null top-level total, and collection nested total `attempted=2`, `eligible=1`, `intentionally_skipped=0`, `failed=1`, `balanced=true`.
- The temporary JSON `null` roots case confirmed liked and saved nested ledgers are structural zeros, saved-collections top-level and nested ledgers are null, and both totals are null because saved-collections is unavailable.
- `preview_core`, invalid-action-time, redaction, and CLI temp-directory assertions passed unchanged. No private source, credential, export, or personal content was accessed.
- Not run: full test suite, formatters, lint/type checks, installs, builds, migrations, network calls, UI, or any command against `Data/`. No dependency, architecture, canonical record, PostgreSQL, branch, commit, or push change was made.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_action_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture conflict: none identified. No `Codex/` file was changed.
- Next: stop here for Codex review of the ledger-independence correction. `Q-IG-011` remains queued.

## 2026-11-29 — Q-IG-011 action-row contract static review

### Progress

- Set `opencode/HANDOFF.json` to `Q-IG-011` / `working` before beginning. Confirmed `Codex/WORK_ORDER.md` marks `IG-ROW-012` completed and reviewed, then took the first incomplete queued item, `Q-IG-011`, from `Codex/QUEUE.md`.
- Read `Codex/QUEUE.md`, `Codex/COORDINATION.md`, the completed `Codex/WORK_ORDERS/IG-ROW-011.md`, the reconciliation decisions in `Codex/INSTAGRAM_IMPORT_PLAN.md`, `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, the current adapter and CLI, `tests/unit/test_instagram_action_rows.py`, and the synthetic action-row fixtures. No `Data/` path was accessed or enumerated.
- Created `opencode/INSTAGRAM_ACTION_ROW_STATIC_REVIEW.md`. It records four correctness/completeness findings: an `unknown_time` counter that can be orphaned from failed outcomes, an unavailability-reason ordering issue for broken symlinks, unrepresented malformed `Media.dict` shapes, and focused coverage gaps for required unavailability/observed-zero branches.
- Recorded one low-severity documentation mismatch for Codex: `Codex/INSTAGRAM_IMPORT_PLAN.md:5` still lists five private outputs while the CLI and focused test now include `outcomes.jsonl` and `reconciliation.json`.
- Reported no concrete privacy leak in the reviewed scope, with citations for outcome schema fields, fixed reason codes, redacted CLI stdout/errors, private-output location enforcement, and relative-path/checksum-reference usage.
- Verified statically that the scoped phase/status, covered/not-yet-evaluated categories, separate ledgers, ledger independence, equation checks, inventory-only manifest, and absence of a completion marker match the work orders. No architecture decision was made.

### Checks

- Static review only. No parser, CLI, test, formatter, lint/type check, install, build, migration, network call, UI action, branch, commit, or push was run.
- No synthetic fixture, application code, test, `Codex/` file, or `Data/` content was changed. All findings cite current local code, tests, fixtures, or plan lines; runtime behavior was not claimed or observed.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_ACTION_ROW_STATIC_REVIEW.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture conflict: none identified. The stale import-plan output list is reported for Codex because OpenCode does not edit `Codex/`.
- Next: stop here for Codex review of the cited findings. No new task was started.

## 2026-11-29 — IG-ROW-013 action-ledger edge corrections

### Progress

- Set `opencode/HANDOFF.json` to `IG-ROW-013` / `working` before implementation.
- Read `opencode/INSTAGRAM_ACTION_ROW_STATIC_REVIEW.md`, the completed `Codex/WORK_ORDERS/IG-ROW-011.md` and `Codex/WORK_ORDERS/IG-ROW-012.md`, the current adapter/CLI, and the focused action-row tests. No `Data/` path was accessed or enumerated.
- Failed liked/saved outcomes that also have an unknown action time now carry `warnings: ["unknown_time"]` and `time_status: "unknown"`. `reconciliation.json` derives `warning_counts` from emitted outcomes, so every warning is traceable to an attempted outcome.
- `_unavailable_reason` now checks manifest `inventory_status` and `discovery` before `path.exists()`. Non-regular, path-escape, oversize, unavailable, and absent inventory states keep their redacted reason codes; a broken symlink is no longer reported as absent solely because `exists()` is false.
- A saved-collection `Media` field whose `dict` is not a list now emits a redacted `unavailable_nested_container` outcome at the field selector with no source-row key, no member count, and a fixed `nested_container_unavailable` reason. The count appears as `unavailable_nested_containers`, nested coverage becomes `incomplete`, and overall scoped status becomes `incomplete`; visited media rows keep their observed counts and balanced equations.
- Kept the seven private files, separate ledgers, candidate counts, aggregate counts, inventory-only manifest, absence of `COMPLETE.json`, batch-local ephemeral keys, and redacted CLI behavior. No new fixture files were added; all new synthetic roots are temporary directories inside the focused test module.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows -v`. Final result: `Ran 9 tests in 3.199s` / `OK`. Only this focused module was run.
- New checks confirmed a row with invalid time and invalid URL is failed with `unknown_time` on the outcome and `warning_counts == {"unknown_time": 1}`; no raw URL or caption appears in the outcome.
- New checks confirmed inventory reason precedence without platform-specific symlink setup: `non_regular`, `path_escape`, `oversize`, `unavailable`, and expected-missing states map to the intended redacted reasons before path existence is consulted.
- New checks confirmed a malformed media container produces one field-selector outcome with null source-row key/disposition, `unavailable_nested_containers == 1`, `nested_media_refs_coverage == "incomplete"`, status `incomplete`, and observed `1 = 1 + 0 + 0` for the valid nested member that was actually visited.
- New checks confirmed parsed empty liked/saved/collection arrays produce observed zero ledgers, balanced equations, `status: "partial"`, complete nested coverage, and no outcomes. The existing five focused cases still passed.
- Not run: full suite, formatters, lint/type checks, installs, builds, migrations, network calls, UI, or any command against `Data/`. No dependency, architecture, canonical record, PostgreSQL, branch, commit, or push change was made. The reason-precedence check calls the helper directly; no platform-specific symlink was created.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_action_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture conflict: none identified. No `Codex/` file was changed.
- Next: stop here for Codex review. `Q-IG-012` is the queued next task after this handoff.

## 2026-11-29 — Q-IG-012 text-row policy proposal

### Progress

- Set `opencode/HANDOFF.json` to `Q-IG-012` / `working` before beginning. Confirmed `Codex/WORK_ORDER.md` marks `IG-ROW-013` completed and reviewed, then took `Q-IG-012` from `Codex/QUEUE.md`.
- Read the queue item, the source-policy and reconciliation sections of `Codex/INSTAGRAM_IMPORT_PLAN.md`, the current adapter's profile/message/comment parsing paths, the synthetic profile/message/comment fixtures, `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, and the reconciliation proposal's outcome contract. No `Data/` path was accessed or enumerated.
- Created `opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md`. It proposes top-level selectors, eligible/failed rules, unknown sender/time handling, share payload roles, provisional owner identity, redacted outcome fields, a concrete synthetic case matrix, focused-test gaps, and eight decisions for Codex.
- Kept identity and retention unresolved: owner-name matches remain `candidate_unconfirmed`, lookalike aliases are not confirmed, and no vault write or media-copy policy was chosen on Rohan's behalf.
- No application code, fixture, `Codex/` file, or decision record was changed. No architecture decision was made.

### Checks

- Static documentation and fixture review only. No parser, CLI, test, formatter, lint/type check, install, build, migration, network call, UI action, branch, commit, or push was run.
- No synthetic fixture bytes were changed. Every proposal cites current local code, plan, fixture, or prior review lines; runtime behavior was not claimed or observed.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture conflict: none identified. The proposal creates no contract and authorizes no implementation until Codex decides.
- Next: stop here for Codex decisions on the eight listed policy questions. `Q-IG-013` remains queued and was not started.

## 2026-11-29 — Q-IG-013 text evidence retention brief

### Progress

- Set `opencode/HANDOFF.json` to `Q-IG-013` / `working` before beginning. Read `Codex/AGENT.md`, the current `Codex/WORK_ORDER.md`, and `Codex/QUEUE.md`; confirmed Q-IG-013 was the next queued item after Q-IG-012 was reviewed as input.
- Read `Codex/INSTAGRAM_IMPORT_PLAN.md`, `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, `opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md`, `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, the current adapter's profile/message/comment paths, and the current domain/time contracts. No `Data/` path was accessed or enumerated.
- Created `opencode/INSTAGRAM_TEXT_EVIDENCE_RETENTION_BRIEF.md`. It maps profile, message, share, and comment fields to the minimum local evidence needed for exact search, attribution, date display, correction, and later reimport; separates owner-candidate, third-party, creator, shared, and alias evidence; and lists unresolved Codex/Rohan decisions.
- Kept all product/retention decisions open: no vault write, identity confirmation, external AI permission, media copy, boilerplate rule, candidate-search gate, or archive cleanup was decided on Rohan's behalf.
- No application code, fixture, `Codex/` file, or decision record was changed. No architecture decision was made.

### Checks

- Static documentation and contract review only. No parser, CLI, test, formatter, lint/type check, install, build, migration, network call, UI action, branch, commit, or push was run.
- No synthetic fixture bytes were changed. The brief cites current local plan, review, proposal, adapter, and domain/time contract lines; runtime behavior was not claimed or observed.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_TEXT_EVIDENCE_RETENTION_BRIEF.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture conflict: none identified. The brief creates no contract and authorizes no retention or implementation until Codex/Rohan decides.
- Next: stop here for Codex review. No further queued item was started.

## 2026-11-29 — IG-TEXT-014 redacted profile and comment rows

### Progress

- Set `opencode/HANDOFF.json` to `IG-TEXT-014` / `working` before beginning. Read `Codex/AGENT.md`, the assigned `Codex/WORK_ORDER.md`, `Codex/QUEUE.md`, the approved text-row decisions in `Codex/INSTAGRAM_IMPORT_PLAN.md`, both prior text briefs, and the current adapter/CLI/tests. No `Data/` path was accessed or enumerated.
- Bumped the preview parser to `instagram-preview-4-text-rows`, added `text-rows-1` policy version, and extended `outcomes.jsonl` / `reconciliation.json` for `profile`, `post_comments`, and `reel_comments` alongside action categories. Reconciliation `phase` is now `selected_rows_partial`, covered categories are explicit, and `messages` is the only not-yet-evaluated selected category.
- Profile parsing now visits every `profile_user[]` row with exact `#/profile_user/{index}` selectors. Nonempty string `Name.value` rows are eligible unconfirmed alias candidates; non-object, missing-name, and invalid-name rows fail with fixed codes. The original first-row current-name match remains provisional for aggregate message counts; no identity is confirmed.
- Post and reel comments now emit one attempted outcome per visited row with exact `#/{index}` and `#/comments_reels_comments/{index}` selectors. Nonempty text uses `comment_content_unreviewed`; empty text is eligible with `empty_text` and no text candidate; invalid/missing time is eligible with `unknown_time` and no UTC time; malformed/missing/non-string comment text fails with fixed codes. No media URL or creator attribution is inferred.
- Added text row ledgers, alias/comment candidate counts, warning/outcome traceability, null top-level counts for missing/unreadable/JSON-null/wrong-root files, and combined top-level totals. Nested collection totals, observed-zero behavior, inventory-only manifest, no completion marker, saved-library/overlap outputs, resource bounds, and redacted CLI behavior were preserved.
- No message rows, durable text evidence, PostgreSQL writes, media fetch, network, `Codex/` file, synthetic fixture byte changes, architecture change, or product decision was added.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Final result: `Ran 14 tests in 7.459s` / `OK`. Only the two focused Instagram row modules were run.
- Core checks confirmed one eligible profile row, three eligible post-comment rows with one `empty_text` and one `unknown_time` warning, one eligible reel-comment row, unchanged action core counts, 14 attempted outcomes, balanced top-level totals, and redacted outcomes/summary/report.
- Focused checks confirmed exact selectors, a second profile row audited and failed without confirmation, malformed comment text failed, no raw profile name or comment text in outcomes/CLI stdout, and missing/wrong-root text files with null top-level counts while nested collection totals stayed observed.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network call, UI, branch, commit, or push. No durable retention or identity confirmation was verified or authorized.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: none identified. `messages` remains deliberately unevaluated in this slice.
- Next: stop here for Codex review. `Q-IG-014` remains queued and was not started.

## 2026-11-29 — IG-TEXT-015 profile/comment preview review corrections

### Progress

- Set `opencode/HANDOFF.json` to `IG-TEXT-015` / `working` before beginning. Read `Codex/AGENT.md`, the assigned `Codex/WORK_ORDER.md`, `Codex/WORK_ORDERS/IG-TEXT-014.md`, `Codex/QUEUE.md`, the current adapter, CLI context, and both focused Instagram row test modules. No `Data/` path was accessed or enumerated.
- Corrected comment candidate semantics: every eligible post/reel comment now increments `comment_event_candidates`, including empty-string comments; only eligible nonempty strings increment the new `comment_text_candidates`. The empty-text warning, distinct selectors, unreviewed payload role, and row ledgers are unchanged. Core now reports four event candidates and three text candidates. These remain preview-only counts.
- Corrected inventory handling for selected `*.json` paths that exist as directories. Such paths are inventoried during traversal with `inventory_status: "non_regular"` and `discovery: "discovered"` instead of being synthesized as `expected_selected_missing`. This covers fixed selected paths and discovered `message_*.json` paths; children inside those directories continue to be inventoried as excluded, and `os.walk(followlinks=False)` plus resolved-path checks still prevent symlink escapes.
- Added a shared `_category_status` helper so aggregate statuses say `absent` only for truly absent selected files. Existing non-regular, path-escape, wrong-shape, unreadable, and oversize files keep their precise `unavailable_reason` and now report a non-absent `unavailable` status. Applied consistently to profile, comments, liked/saved actions, and saved collections; valid-file `partial`/`available` aggregates were not changed.
- Kept the inventory-only manifest, `selected_rows_partial` reconciliation, redacted outcomes/CLI, independent ledgers, seven private output files, no completion marker, no message-row or durable-text implementation, and no change to parser/policy versions.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Final result: `Ran 15 tests in 6.985s` / `OK`. Only the two focused Instagram row modules were run.
- Added a synthetic selected-directory test covering fixed selected and discovered message JSON paths: manifest entries are `discovered`/`selected_for_preview`/`non_regular`, child files are `excluded_by_policy`/`available`, the liked file outcome has `reason_code: "non_regular"`, top-level counts are null, `unavailable_files.liked_posts` is `non_regular`, and the summary status is `unavailable` rather than `absent`.
- Extended existing focused tests to assert core comment event/text candidate counts and non-absent statuses for absent, wrong-shape, JSON-null, and selected-directory cases while preserving valid-file aggregates.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network call, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: none identified. No parser/policy version bump was added because this task only corrects review findings.
- Next: stop here for Codex review. `Q-IG-014` remains queued and was not started.

## 2026-11-29 — IG-VER-016 selected-row output version alignment

### Progress

- Set `opencode/HANDOFF.json` to `IG-VER-016` / `working` before beginning. Read the assigned `Codex/WORK_ORDER.md`, `Codex/AGENT.md`, the prior IG-ROW-013 / IG-TEXT-014 / IG-TEXT-015 work orders, the current adapter, and both focused Instagram row test modules. No `Data/` path was accessed or enumerated.
- Bumped labels only: parser `instagram-preview-4-text-rows` -> `instagram-preview-5-selected-rows`, inventory `inventory-only-1` -> `inventory-only-2`, action rows `action-rows-1` -> `action-rows-2`, and text rows `text-rows-1` -> `text-rows-2`. The same constants already flow through selected manifest entries, outcomes, summary, and reconciliation, so no output-layout or propagation rewrite was needed.
- Updated only focused assertions that pinned old strings. Added checks that summary, manifest, reconciliation, and each attempted outcome use the current parser version, selected manifest entries use the current inventory policy, reconciliation policy references use current action/text policies, and attempted outcomes use the action policy for action categories and the text policy for profile/comment categories.
- Version IDs changed because observable output semantics changed across selected inventory, action-row, and text-row work. Earlier private output remains an earlier version of the preview, not corrupted data; this task neither rewrote it nor claimed any migration.
- No parsing, counts, inventory behavior, output layout, message rows, durable storage, or policy meaning was changed.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Final result: `Ran 15 tests in 3.887s` / `OK`. Only the two focused Instagram row modules were run.
- An initial version assertion was too broad for mixed action/text attempted outcomes; it was corrected to select the policy by category before the final passing run. Count, selector, redaction, and privacy assertions were preserved.
- Grep of Python sources found no remaining old version strings; new labels appear only in the adapter constants.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network call, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: none identified. Old private outputs are explicitly treated as earlier-version artifacts, not corrupted data.
- Next: stop here for Codex review. `Q-IG-014` remains queued and was not started.

## 2026-11-29 — Q-IG-014 message-row scaling and privacy audit

### Progress

- Set `opencode/HANDOFF.json` to `Q-IG-014` / `working` before beginning. Read `Codex/QUEUE.md`, `Codex/WORK_ORDER.md`, `opencode/README.md`, the current Instagram adapter, CLI, both focused Instagram row test modules, and the message/text decisions plus recorded aggregates in `Codex/INSTAGRAM_IMPORT_PLAN.md`. No `Data/` path was accessed or enumerated.
- Created `opencode/INSTAGRAM_MESSAGE_ROW_SCALING_AUDIT.md`. It cites current code and plan lines while describing current message handling, memory and output-staging risks, row/file bounds, source-key instability, redaction constraints, share-role handling, provisional sender identity, and coverage-claim risk.
- The audit uses only recorded aggregate figures from the plan (161 message parts, 4,911 owner-candidate messages of at least 30 characters, about 300 of at least 80, 557 nonempty comments, and the earlier 17,023-line action outcome run). It does not re-measure or infer a total message population.
- Suggested bounded approaches for Codex to decide: incremental private JSONL staging, explicit per-file/total row caps with redacted overflow outcomes, preview-only key candidates, fixed sender-status codes, separate payload roles, focused synthetic cases, and a new version label if message rows are later implemented. No implementation or product decision was made.

### Checks

- Static documentation and code review only. No parser, CLI, test, formatter, lint/type check, install, migration, network call, UI action, code edit, fixture edit, branch, commit, or push was performed.
- No cloud processing or external AI use was proposed. No real or personal message content was copied into the audit or Git.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_MESSAGE_ROW_SCALING_AUDIT.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: none raised as a decision; the audit leaves caps, role vocabulary, fingerprint policy, coverage labeling, and output hardening for Codex to decide.
- Next: stop here for Codex review. No further queued item was started.

## 2026-11-29 — IG-COM-017 comment-event evidence preservation

### Progress

- Set `opencode/HANDOFF.json` to `IG-COM-017` / `working` before beginning. Read the assigned `Codex/WORK_ORDER.md`, `Codex/AGENT.md`, `Codex/QUEUE.md`, text-row decision 5 and the scoped v5 real-export note in `Codex/INSTAGRAM_IMPORT_PLAN.md`, the current adapter, and both focused Instagram row test modules. No `Data/` path was accessed or enumerated; the five observed shapes were used only as approved evidence, not copied.
- Comment rows with dict `string_map_data` and string `Comment.value` remain eligible, including empty text with `empty_text`. Absent or non-string comment text now stays eligible as an event-only comment when `Time` or `Media Owner` exists, using `missing_comment_text` or `invalid_comment_text` warnings, no `comment_content_unreviewed` role, and no text candidate. A row with no string comment and no evidence field fails with `missing_comment_evidence`. Invalid `Time.timestamp` remains a separate `unknown_time` warning; no date or media target is invented.
- Added summary counters for `missing_comment_text`, `invalid_comment_text`, `missing_comment_evidence`, and kept `empty_text`/`invalid_time`; comment status is `partial` for any of those or malformed rows. `comment_event_candidates` counts all eligible comment rows; `comment_text_candidates` counts only eligible nonempty string rows. Warning totals remain derived from emitted outcomes and are asserted against outcomes in the new focused case.
- Bumped parser version to `instagram-preview-6-comment-evidence` and text-row policy to `text-rows-3`. Inventory policy `inventory-only-2` and action policy `action-rows-2` were unchanged; manifest inventory phase, `selected_rows_partial`, seven private output files, no completion marker, and messages-unevaluated boundary were preserved.
- No message rows, durable text, PostgreSQL writes, media fetch, network, `Codex/` edit, fixture-byte edit, or architecture/product decision was added.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Final result: `Ran 16 tests in 3.192s` / `OK`. Only the two focused Instagram row modules were run.
- New synthetic post-comment cases cover missing text with `Time`, non-string text with `Time`, no recognizable evidence, empty text, missing text with `Media Owner` only, and valid text. They assert exact selectors, dispositions, reason codes, warning ordering, time status, payload roles, event/text candidate counts, aggregate counters, warning tracing, balanced ledgers, and redaction.
- Updated the prior non-string comment test from a failure to the approved eligible event-only behavior. Core and action counts, post/reel selector distinction, unavailable-file behavior, CLI redaction, and no-completion-marker assertions still pass.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network call, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_text_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: none identified. `Q-IG-015` remains queued and was not started.
- Next: stop here for Codex review.

## 2026-11-29 — Q-IG-015 streaming outcome writer contract review

### Progress

- Confirmed `Codex/WORK_ORDER.md` marks `IG-COM-017` completed and reviewed, and `Codex/QUEUE.md` lists `Q-IG-015` next. Set `opencode/HANDOFF.json` to `Q-IG-015` / `working` before beginning. No `Data/` path was accessed or enumerated.
- Reviewed the current CLI writer, `preview_export` seven-item return shape, outcome append sites, reconciliation counter derivation, focused action/text tests, and the message-row scaling decision at `Codex/INSTAGRAM_IMPORT_PLAN.md:135-139`.
- Created `opencode/INSTAGRAM_OUTCOME_STREAMING_REVIEW.md`. It proposes an optional outcome sink: the CLI streams redacted JSONL directly to a private temporary file, the sink maintains warning/outcome counts and cap counters incrementally, and a default in-memory list sink preserves the current adapter return contract for small synthetic tests.
- The review specifies 25,000 message rows per part and 250,000 emitted outcome lines per preview, fail-closed `row_limit_reached` handling, cleanup on parse/row-limit/staging failure, and no replacement of previous outputs on failure. It keeps the seven output files and no completion marker, and identifies sequential `os.replace` as the still-open non-atomic window.
- The review also notes that outcome streaming alone does not bound the current `message_times` list or the saved-library/collection payloads; message-time aggregation is called out as a separate prerequisite before real message-row outcomes.

### Checks

- Static documentation and code review only. No parser, CLI, test, formatter, lint/type check, install, migration, network call, UI action, code edit, fixture edit, branch, commit, or push was performed.
- No cloud processing or external AI use was proposed. No real or personal message content was copied into the review or Git.

### Final handoff

- Changed paths: `opencode/INSTAGRAM_OUTCOME_STREAMING_REVIEW.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: no decision made for Rohan. The sink API, cap semantics, `message_times` aggregation, and transaction-wide replacement are recommendations for Codex only.
- Next: stop here for Codex review. No further queued item was started.

## 2026-11-29 — IG-STREAM-018 redacted outcome sink and bounded cleanup

### Progress

- Set `opencode/HANDOFF.json` to `IG-STREAM-018` / `working` before beginning. Read the current work order, backlog task 1, `Codex/AGENT.md`, the message-row scaling decision, the outcome streaming review, the adapter/CLI, and focused tests. No `Data/` path was accessed or enumerated.
- Added `backend/src/littleinfinity/ingestion/adapters/instagram_outcome_sink.py` with a counting base sink, in-memory list sink, file sink, discard sink, and `RowLimitExceeded`. Each emitted record is already redacted by the existing outcome helpers; counters update incrementally from the same emitted record. Defaults are 25,000 message rows per part and 250,000 emitted selected-row outcomes per preview.
- Extended `preview_export` with optional sink and test-injectable limit parameters. The seven-item return shape is preserved: default callers get the in-memory outcome list; sink callers receive an empty list while counters come from the sink. Message rows are still unevaluated; the adapter only counts raw rows per part to enforce the cap.
- Refactored `scripts/instagram_export_preview.py` to validate the destination before creating a private temporary JSONL file, stream outcomes directly to that file, stage the other six outputs as before, and replace seven targets only after parse and staging succeed. The old full JSONL string builder is gone. No private directory uses a discard/counting sink and writes no output files.
- Row-limit and injected staging failures close/remove all new temps and leave previous targets untouched. CLI row-limit failures print fixed `{"status": "error", "code": "row_limit_reached"}`. Sequential `os.replace` remains; no completion marker or transaction-wide atomic claim was added.
- Bumped parser version to `instagram-preview-7-streamed-outcomes` and added `writer: writer-1-streamed-jsonl` to reconciliation `policy_versions`. Inventory, action, and text policy IDs are unchanged.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows tests.unit.test_instagram_outcome_sink -v`. Final result: `Ran 24 tests in 4.789s` / `OK`.
- New synthetic sink checks assert collector-versus-file outcome and counter parity, discard-sink counters, exact seven CLI filenames, CLI JSONL line count and redaction, no completion marker, no temp files, no output files without a private directory, fixed CLI row-limit error, and unchanged old targets after injected per-part/total row-limit and staging failures.
- Existing focused action/text checks still pass with the new parser and writer policy versions. No fixture bytes were edited.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, dependency install, migration, network, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_outcome_sink.py`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, `tests/unit/test_instagram_outcome_sink.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Architecture/product question: none identified. Message rows, durable import, output-set completion marker, and transaction-wide replacement remain separate gates.
- Next: stop here for Codex review. Backlog task 2 was not started.

## 2026-11-30 — IG-MSG-019 message row outcomes (synthetic)

### Progress

- Re-read `Codex/WORK_ORDER.md` (now `IG-MSG-019`) using file read, confirmed assignment to backlog task 2. Set `opencode/HANDOFF.json` to `IG-MSG-019` / `working` before edits. No `Data/` path accessed.
- Added `MESSAGE_ROWS_POLICY_VERSION="message-rows-1"`, parser `instagram-preview-8-message-rows`, and message outcome helper in adapter. Emitted one top-level outcome per message array item (`messages/<index>`), used existing sink/caps, batch-local keys, and split message ledger/candidates into reconciliation.
- Message roles: `sender_status` `owner_candidate|other_sender|unknown_sender` from current profile candidate only; raw sender/name never in outcomes. Payload roles `message_content_unreviewed`, `shared_content`, `media_ref`, `empty_text` (source-level). Time `known|unknown` with `unknown_time` warning when invalid/missing. `message_times` replaced by constant-memory min/max.
- File/unreadable/wrong-root (`messages` not a list) message parts now emit `unavailable_file` outcomes, set message category unavailable, null message ledger in reconciliation, mark report incomplete, and add fixed diagnostics codes. Aggregate message counts remain for available parts only.
- Updated synthetic-focused tests: action/text expectations for messages present, new `tests/unit/test_instagram_message_rows.py` (core roles + unavailable part). Removed debug print from text test.

### Checks

- Command: `cd "D:\Learning\AI projects\littleInfinity" && python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows tests.unit.test_instagram_message_rows tests.unit.test_instagram_outcome_sink -v`. Final: `Ran 26 tests in 8.177s` / `OK`.
- No real export, no `Data/` access, no full suite/formatter/lint/typecheck/install/migration/network/UI/branch/commit/push run by this task.
- Limits: synthetic fixtures only; message media still treated as presence signal in roles (no availability slice). No completion marker, no durable import claims.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `backend/src/littleinfinity/ingestion/adapters/instagram_outcome_sink.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, `tests/unit/test_instagram_message_rows.py`, `tests/unit/test_instagram_outcome_sink.py`, `opencode/WORK_LOG.md`, `opencode/HANDOFF.json`.
- Architecture/product question: none identified; Codex decides next backlog promotion.
- Next: stop for Codex review. Do not start task 3.

## 2026-12-01 — IG-MSG-019-FIX message window and candidate corrections

### Progress

- Re-read `Codex/WORK_ORDER.md` and `Codex/WORK_ORDERS/IG-MSG-019.md` from disk, confirmed the review correction, and set `opencode/HANDOFF.json` to `IG-MSG-019-FIX` / `working` before edits. No `Data/` path was accessed or enumerated.
- Restored the established message summary keys `first_utc` and `last_utc`. Added `_utc_instant` and `_render_utc`; constant-memory min/max compares aware `datetime` values, so a whole-second timestamp and a millisecond timestamp inside the same second order correctly while rendered values keep millisecond precision.
- Changed `message_event_candidates` to count eligible valid message objects from the message ledger, excluding malformed non-object rows. The top-level row ledger still counts every array item and remains balanced.
- A known sender is now `unknown_sender` with an `unknown_sender` warning when no usable profile owner candidate exists; it is no longer reported as `other_sender` without a comparison basis. No name or text is emitted.
- Bumped parser to `instagram-preview-9-message-fix` and message-row policy to `message-rows-2`; inventory, action, text, and writer policy versions are unchanged.
- Added synthetic tests for both window keys, reversed same-second seconds/millisecond ordering, malformed row versus event-candidate count, known sender without a profile owner candidate, version propagation, and CLI/outcome redaction. No fixture bytes, `Codex/` file, or `Docs/` file was changed.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows tests.unit.test_instagram_message_rows tests.unit.test_instagram_outcome_sink -v`. Final result: `Ran 29 tests in 8.836s` / `OK`.
- An initial focused run had one error because the new CLI redaction test read a temporary output file after `TemporaryDirectory` cleanup. The file read was moved inside the context and the final focused run passed.
- New checks assert `window == {"first_utc": ..., "last_utc": ...}` with `last_utc` ending in `.123000Z`, ledger `3 = 2 + 0 + 1` for two valid rows and one malformed row, `message_event_candidates == 2`, `unknown_sender` rather than `other_sender` without an owner candidate, and no synthetic sender name or message content in outcomes or CLI stdout.
- No real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network, UI, branch, commit, or push was run.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `tests/unit/test_instagram_message_rows.py`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Corrected contract is documented here; no `Codex/` or `Docs/` file was found stating the prior `earliest_utc` / `latest_utc` keys or the old event-candidate interpretation.
- Architecture/product question: none identified.
- Next: stop for Codex review before `IG-MSG-020`.

## 2026-12-01 — IG-MSG-020 task selection

### Progress

- Re-read `AGENTS.md`, `Codex/AGENT.md`, `Codex/COORDINATION.md`, `Codex/TASK_BACKLOG.md`, and `Codex/WORK_ORDER.md` from disk after Rohan changed the collaboration policy. OpenCode may now continue unblocked backlog work without waiting for Codex assignment or review; Codex reviews asynchronously and corrections take priority at the next safe stopping point.
- Updated `opencode/README.md`: it now records the current handoff protocol, focused-check expectation, and the in-progress preview-adapter status instead of the stale "no application code" status.
- Chose backlog task 3, `IG-MSG-020`, because the `IG-MSG-019-FIX` correction is handed off and task 3 is the first unblocked incomplete item in dependency order. Scope: harden message-row edge coverage and fail-closed limits using split parts, repeated payloads, share-only/media-only rows, missing sender/time, wrong root, and row-cap overflow; prove exact selectors, status codes, limits, and no owner-confirmed claim with synthetic data only.

### Next

- Set `opencode/HANDOFF.json` to `IG-MSG-020` / `working`, implement the bounded scope, run focused checks, then hand off and choose the next unblocked task.

### Completion

- Changed paths: `tests/unit/test_instagram_message_rows.py`, `opencode/README.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`. No adapter or CLI behavior changed; parser/policy versions remain `instagram-preview-9-message-fix` / `message-rows-2` because this task hardens coverage rather than output semantics.
- Added synthetic cases for split parts with exact per-part selectors, repeated payloads with distinct batch-local keys, share-only and media-only roles, missing sender/time status codes, wrong-root reason code, and both fail-closed row caps with code `row_limit_reached`. Added assertions that outcomes and reports contain no owner-confirmed claim or raw URL.
- Command: `python -m unittest tests.unit.test_instagram_message_rows tests.unit.test_instagram_outcome_sink tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Result: `Ran 32 tests in 6.564s` / `OK`.
- Limitations: synthetic fixtures only; no `Data/`, real export, full suite, formatter, lint/type check, install, migration, network, UI, branch, commit, or push. Existing CLI cleanup and no-target-replacement checks remain in the sink suite.
- Architecture/product question: none identified.
- Next chosen task: `IG-MEDIA-021`, the first unblocked incomplete backlog item. Scope: preview message media references as local/missing/web-only/unsafe without copying files or fetching URLs, using synthetic traversal/symlink and missing/web cases with redacted availability counts and safe relative selectors.

## 2026-12-03 — IG-MEDIA-021 redacted message media availability

### Progress

- Confirmed `opencode/HANDOFF.json` was already set to `IG-MEDIA-021` / `working` before implementation; no `Data/` path was accessed or enumerated.
- Added `_media_ref_status(root, uri)` in `backend/src/littleinfinity/ingestion/adapters/instagram_json.py` with `local`, `web_only`, `missing`, and `unsafe` states. HTTP(S) references are web-only; existing regular files under the export root are local; missing local paths are missing. Absolute paths, `..` traversal, UNC/network paths, unsupported schemes, non-string values, non-regular paths, and symlink escapes are unsafe.
- Added per-reference media availability and field selectors to eligible message outcomes. Selectors are `messages/<row>/<field>/<index>` and never include the URI or media filename. Added an `unsafe_media_ref` warning and count when any reference is unsafe.
- Added `messages.media_availability` and `media_availability_policy` to the summary; mirrored the availability counts under the reconciliation messages category; added `media` to `policy_versions`.
- Changed `candidate_counts.message_media_candidates` to count media references rather than only media-bearing messages. Bumped parser to `instagram-preview-10-media-availability` and added `MEDIA_POLICY_VERSION="media-availability-1"`.
- Updated `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md` and `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md` from the old “media ignored” state to the implemented redacted availability contract. Updated `opencode/README.md` current status.
- Handled Codex’s `IG-MEDIA-021` correction: malformed URL parsing failures now classify as `unsafe`; path-resolution, symlink, and parent-link errors return `unsafe` instead of escaping; file type checks classify directories and non-regular paths as `unsafe`; and a per-message cap of 1,000 media references fails closed with `MediaReferenceLimitExceeded.code == "media_ref_limit_reached"`.
- Wired the cap through `preview_export`, `write_preview_outputs`, and the CLI error path. Existing output targets remain untouched when the cap fails; the CLI prints only the fixed redacted code.
- Added focused synthetic coverage in `tests/unit/test_instagram_message_rows.py` for the `preview_media_paths` fixture, exact availability counts/selectors, malformed URLs, traversal and absolute unsafe paths, resolution errors, directories, a real Windows junction escape, the per-message reference cap, and redaction of URLs, filenames, and owner-confirmed claims. Added sink coverage for old-target preservation and the CLI media-cap code.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_message_rows tests.unit.test_instagram_outcome_sink tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Result: `Ran 37 tests in 22.066s` / `OK`.
- The actual filesystem escape test creates a Windows junction with `mklink /J` in a temporary directory and verifies the resolved path is outside the export root. Native symbolic-link creation failed with `OSError [WinError 1314] A required privilege is not held by the client`; no privileged operation was requested. Resolution/error branches also have deterministic patched coverage.
- The media-reference cap test seeds previous output files, triggers `media_ref_limit_reached`, verifies the old target bytes and filenames are unchanged, and verifies no temporary files remain.
- Not run: `Data/` access, real export, full suite, formatter, lint/type check, install, migration, network fetch, file copy, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `backend/src/littleinfinity/ingestion/adapters/instagram_outcome_sink.py`, `scripts/instagram_export_preview.py`, `tests/unit/test_instagram_message_rows.py`, `tests/unit/test_instagram_outcome_sink.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`, `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, `opencode/README.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitations: availability is metadata-only; no media bytes are read, copied, hashed, or fetched. The local-file check uses filesystem metadata and does not validate media content. A native symbolic link could not be created without privilege; the actual traversal check uses a Windows junction. The per-message cap is 1,000 references and is not a claim that larger source messages are invalid.
- Architecture/product question: none identified; durable media evidence and optional hashes remain later decisions.
- Next chosen task: `IG-REC-022`, the first unblocked incomplete backlog item after this handoff. Scope: add a read-only verifier that recomputes manifest/outcome/candidate equations from synthetic output, rejects altered or missing lines, and makes no durable-import claim.

## 2026-12-03 — IG-REC-022 selected

### Selection

- Chose backlog task 5, `IG-REC-022`, because `IG-MEDIA-021` is handed off and no active correction or prerequisite blocks task 5.
- Reason: the preview now writes manifest, outcomes, reconciliation, and selected-category outputs, but no independent consumer-side consistency check exists.
- Scope: add a read-only verifier for manifest, top-level/nested outcome ledgers, candidate counts, and selected-file availability across every selected category. It must recompute the stated equations from synthetic output, reject altered or missing lines/files, and never claim a durable import or authorize source deletion.
- Acceptance: a valid synthetic output set verifies cleanly; altered counts, altered outcomes, missing required files, and unavailable selected files are rejected with fixed redacted reasons.
- Dependencies: existing `write_preview_outputs`, `preview_export`, `manifest.json`, `outcomes.jsonl`, and `reconciliation.json`; no database, real export, `Data/`, network, install, or deployment.

## 2026-12-03 - IG-REC-022 read-only preview verifier

### Progress

- Added `backend/src/littleinfinity/ingestion/instagram_preview_verifier.py`. It independently validates the three required artifacts and rejects `COMPLETE.json`; validates manifest phase/status/counts, unique file IDs, safe POSIX paths, selected/excluded category consistency, parser/inventory policy versions, checksum status, and SHA-256 shapes; then validates reconciliation phase/status/coverage, policy versions, category ledgers, totals, unavailable-file maps, candidate/warning/outcome counts, and completion-marker state.
- The verifier streams `outcomes.jsonl`, validates each record's category/file/ledger/policy/checksum references, rejects duplicate source-row keys, checks disposition/null-field rules and message media metadata, and recomputes top-level/nested ledgers, candidate counts, warning counts, outcome counts, and unavailable-file semantics from the output itself.
- Added `scripts/verify_instagram_preview.py`. Valid output prints the redacted verified report; rejection exits `2` with only a fixed code and generic failures use `verification_failed`. No vault import, database write, network call, media fetch, source deletion, or completion marker is performed.
- Added `tests/unit/test_instagram_preview_verifier.py` with 14 focused tests covering valid core/media/unavailable previews, missing and altered outcome lines, altered checksums, ledger/candidate/warning counts, unavailable zero disguises, missing artifacts, completion markers, and CLI redaction.
- Fixed the initial `attempted` ledger derivation by incrementing the attempted tuple alongside disposition counters. Also moved runtime candidate-count validation after category ledger validation so an altered eligible-to-failed disposition is reported as `ledger_mismatch` rather than the downstream `candidate_count_mismatch`.
- Updated `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md` with the verifier commands, redaction/exit contract, expected fixture counts, and disposable-output warning. Updated `opencode/README.md` current status.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_preview_verifier -v`. Final result: `Ran 14 tests in 13.539s` / `OK`.
- Command: `python -m unittest tests.unit.test_instagram_preview_verifier tests.unit.test_instagram_message_rows tests.unit.test_instagram_outcome_sink tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Final result: `Ran 51 tests in 29.994s` / `OK`.
- Manual verifier CLI succeeded after the ordering fix:
  - `preview_core`: 8 files / 8 selected, 22 attempted, 19 eligible, 3 failed.
  - `preview_absent_likes`: 8 files / 8 selected, 19 attempted, 17 eligible, 2 failed, 1 unavailable file.
  - `preview_media_paths`: 10 files / 9 selected, 23 attempted, 20 eligible, 3 failed.
  - `preview_unreadable_likes`: 8 files / 8 selected, 19 attempted, 17 eligible, 2 failed, 1 unavailable file.
- Removed the disposable `Data/tmp_ig_rec022_check` and `Data/tmp_ig_rec022_absent` synthetic outputs after verification.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network, media fetch, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/instagram_preview_verifier.py`, `scripts/verify_instagram_preview.py`, `tests/unit/test_instagram_preview_verifier.py`, `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`, `opencode/README.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitation: the verifier checks artifact self-consistency and manifest checksum references, not source-export bytes or durable vault contents. It deliberately makes no import-completeness claim.
- Architecture/product question: none identified; durable import, completion markers, and source deletion remain separate decisions.
- Next chosen task: `IG-BUNDLE-023`, the first unblocked incomplete backlog item after this handoff.

## 2026-12-03 - IG-BUNDLE-023 selected

### Selection

- Chose backlog task 6, `IG-BUNDLE-023`, because `IG-REC-022` is handed off and task 6 is the first unblocked incomplete package.
- Scope: publish each preview into a unique versioned generation directory, write a checksum-bearing completion marker last, verify every listed artifact before use, preserve older generations, and leave interrupted staging invisible to readers.
- Acceptance: an interrupted write leaves the previous verified generation usable; a missing or altered marker/artifact is rejected; old generations are not deleted in this initial implementation.
- Dependencies: the verified seven-file preview from `IG-REC-022`; no database, real export, `Data/`, network, install, or deployment.

## 2026-12-03 - IG-BUNDLE-023 versioned preview bundle

### Progress

- Added `backend/src/littleinfinity/ingestion/instagram_preview_bundle.py`. The writer renders the seven preview artifacts into a unique staging directory, writes `COMPLETE.json` last, then atomically publishes the staged directory as `generations/preview-<utc-timestamp>-<hex>/`. A pre-publication failure removes staging and leaves prior generations untouched.
- The marker records marker version `preview-bundle-complete-1`, artifact kind `read_only_preview_bundle`, generation id, parser version, writer policy `writer-2-versioned-bundle`, and size plus `sha256:<hex>` for every artifact. Reconciliation records the same marker version as `completion_marker` and the bundle writer policy.
- Added `verify_preview_bundle` and `verify_preview_generation`. They validate marker shape/ownership, every artifact's size and checksum, and the reconciliation marker, then run the existing read-only preview verifier with the expected completion marker. The bundle verifier selects the lexicographically latest generation and never deletes older generations.
- Extended the existing verifier with an expected completion-marker parameter while preserving legacy flat-preview rejection of `COMPLETE.json`. Updated `scripts/verify_instagram_preview.py` to auto-detect `generations/` and report `artifact_kind: read_only_preview_bundle`.
- Switched `scripts/instagram_export_preview.py --private-output-dir` to the bundle writer. The legacy `write_preview_outputs` path remains for focused flat-output tests. Updated sink/action/message/text CLI tests to read the published generation.
- Added `tests/unit/test_instagram_preview_bundle.py` with success, interrupted staging, old-generation preservation, altered/missing artifact, missing/mismatched marker, duplicate generation id, repository-destination rejection, and CLI auto-detection/redaction coverage.
- Updated `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md` with bundle layout, marker contract, verifier auto-detection, and fixed rejection codes. Updated `opencode/README.md` status.

### Checks

- Command: `python -m unittest tests.unit.test_instagram_preview_bundle tests.unit.test_instagram_preview_verifier tests.unit.test_instagram_outcome_sink tests.unit.test_instagram_message_rows tests.unit.test_instagram_action_rows tests.unit.test_instagram_text_rows -v`. Final result: `Ran 61 tests in 45.500s` / `OK`.
- Manual `preview_core` bundle export verified with `artifact_kind: read_only_preview_bundle`, 8 files / 8 selected, 22 attempted, 19 eligible, 3 failed. A second `preview_media_paths` export preserved both generations; the verifier selected the newer generation with 10 files / 9 selected, 23 attempted, 20 eligible, 3 failed.
- Removed the disposable `Data/tmp_ig_bundle023_check` synthetic output after verification.
- Not run: real export, `Data/` inspection, full suite, formatter, lint/type check, install, migration, network, media fetch, UI, branch, commit, or push.

### Final handoff

- Changed paths: `backend/src/littleinfinity/ingestion/instagram_preview_bundle.py`, `backend/src/littleinfinity/ingestion/instagram_preview_verifier.py`, `scripts/instagram_export_preview.py`, `scripts/verify_instagram_preview.py`, `tests/unit/test_instagram_preview_bundle.py`, `tests/unit/test_instagram_preview_verifier.py`, `tests/unit/test_instagram_outcome_sink.py`, `tests/unit/test_instagram_message_rows.py`, `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`, `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md`, `opencode/README.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitation: checksums detect accidental or uncooperative alteration, not a malicious actor who rewrites both artifact and marker. There is no signing key or external trust anchor. The marker and bundle are still private read-only preview artifacts, not durable import records.
- Architecture/product question: none identified; signed markers, deletion/retention of old generations, and durable import remain separate decisions.
- Next chosen task: `IG-CONTRACT-024`, the first unblocked incomplete backlog item after this handoff.

## 2026-12-03 - IG-CONTRACT-024 selected

### Selection

- Re-read `Codex/WORK_ORDER.md`, `Codex/COORDINATION.md`, `Codex/TASK_BACKLOG.md`, `Codex/R1A_TASK_SPECS.md`, `Docs/DATA_AND_RETENTION.md`, the current domain records/time code, and the synthetic canonical fixtures.
- Chose backlog task 7, `IG-CONTRACT-024`, because `IG-BUNDLE-023` is handed off and task 7 is the next planned package. The dependency on 6 is for final source mapping; this contract prototype uses synthetic fixtures only and does not implement the durable adapter.
- Scope: add v2 typed event and collection candidates, preserve v1 compatibility, add millisecond/unknown time and text/media/post fields, and prove action types cannot masquerade as `message_sent`.

### Completion

- Bumped the active canonical schema to `schema_version: 2` while keeping `schema_version: 1` readable with its original `message_sent`-only shape. Bundle parsing rejects version mismatches and unknown versions rather than reinterpreting them.
- Added v2 record kinds `collection_snapshot` and `collection_membership`; added event types `comment_posted`, `post_liked`, and `post_saved` alongside `message_sent`.
- Added typed `TextRole`, `SourceTime`/`SourceTimeUnit`, `PostReference`, `MediaReference`, `MediaType`, and `MediaAvailability`. Events now preserve `source_time`, text role, optional post reference, media metadata, `occurrence_index`, and namespaced `source_extension`.
- Added strict v2 rules: comments require a post and text role; likes/saves require a post and reject text roles; messages require a text role and reject post references; collection membership has no member-add date; evidence IDs must still match record source IDs.
- Added `TimePrecision.MILLISECOND` and validation for second-vs-millisecond fractional precision. Updated retrieval to iterate `Bundle.events`, so mixed v2 collection records cannot appear in search or timeline results.
- Added `tests/fixtures/synthetic/canonical_bundle_v2.json`, `contracts/examples/canonical_record_v2.json`, v2 round-trip/validity/invalidity tests, and a mixed-record read-path test. v1 fixture round-trip remains unchanged.
- Updated `Docs/DATA_AND_RETENTION.md` with the v2 prototype contract and its limits.

### Checks

- Command: `python -m unittest tests.unit.test_canonical_records tests.unit.test_s1a_read_path tests.unit.test_instagram_preview_verifier -v`. Result: `Ran 58 tests in 13.141s` / `OK`.
- Command: `python -m unittest tests.unit.test_canonical_records tests.unit.test_s1a_read_path tests.unit.test_instagram_action_rows tests.unit.test_instagram_message_rows tests.unit.test_instagram_text_rows tests.unit.test_instagram_outcome_sink tests.unit.test_instagram_preview_verifier tests.unit.test_instagram_preview_bundle tests.integration.test_synthetic_read_demo -v`. Result: `Ran 107 tests in 59.395s` / `OK`.
- `python -m py_compile` passed for the changed domain, retrieval, and test modules.
- Not run: real export, `Data/` access, formatter, lint/type check, install, migration, network, media fetch, UI, branch, commit, or push. No database migration is implied.

### Final handoff

- Changed paths: `backend/src/littleinfinity/domain/records.py`, `backend/src/littleinfinity/domain/time.py`, `backend/src/littleinfinity/retrieval/lexical.py`, `backend/src/littleinfinity/retrieval/timeline.py`, `tests/unit/test_canonical_records.py`, `tests/unit/test_s1a_read_path.py`, `tests/fixtures/synthetic/canonical_bundle_v2.json`, `contracts/examples/canonical_record_v2.json`, `Docs/DATA_AND_RETENTION.md`, `opencode/README.md`, this `opencode/WORK_LOG.md` entry, and `opencode/HANDOFF.json`.
- Limitations: this is a synthetic prototype contract, not a durable PostgreSQL schema or a real Instagram adapter mapping. It adds no database migration, media bytes, real text, or owner-identity/retention decision. `PLAT-001` is next in backlog order but needs a target-toolchain check and authorization for any install or system change.
- Architecture/product question: none identified; durable schema, adapter mapping, real retention, and source deletion remain separate decisions.


