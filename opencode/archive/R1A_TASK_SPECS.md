# Foundation and R1a task briefs

**Owner:** Codex. **Prepared:** 3 December 2026. **Scope:** Detail for packages 1–29 in [the whole-project backlog](TASK_BACKLOG.md). The backlog controls order and IDs; [the active work order](WORK_ORDER.md) controls immediate work; [the master plan](../../Docs/PROJECT_MASTER_PLAN.md), [data rules](../../Docs/DATA_AND_RETENTION.md), [source plan](INSTAGRAM_IMPORT_PLAN.md), [reference code standard](../../Docs/REFERENCE_CODE_STANDARD.md), and [SDLC playbook](../../Docs/SDLC_PLAYBOOK.md) control architecture and gates. If a brief conflicts with a newer approved contract, preserve data and ask Codex to amend the brief before implementation.

**How to use these briefs:** Each package has a purpose, bounded implementation, and evidence needed for Codex review. OpenCode may split a package into smaller `OC-` subtasks when the real code boundary warrants it, retaining the parent ID in its work log. Do not create placeholder files for every future module. A `ready_for_review` handoff is not Codex acceptance. Only use synthetic fixtures in Git; this document grants no `Data/` access, real-data import, installs, provider call, spending, deployment, or archive deletion. Run checks when a work order or the chosen package requires them, and record exact commands/results. Status is read from the latest handoff and review record, never inferred from file presence.

## A. Finish the trustworthy read-only preview

### 1. `IG-STREAM-018` — Stream redacted row outcomes

**Depends on:** Earlier read-only Instagram preview. **State:** OpenCode handoff exists; review/acceptance is separate. **Area:** Instagram adapter, outcome sink and CLI.

**Build:** Emit one bounded JSONL outcome at a time while maintaining incremental counters. Cap message-part and total selected-row work. Keep private temporary output separate from the previous complete report and remove the temporary file on failure.

**Done when:** Synthetic rows produce matching counters and redacted outcomes; oversize input fails with a fixed code; interrupted output does not replace the previous report. Do not rerun this work merely because it appears in the list—review the handoff and create a correction only for a concrete defect.

### 2. `IG-MSG-019` — Account for every message row

**Depends on:** 1. **State:** Handoff and separate fix recorded; Codex review remains distinct. **Area:** Instagram message adapter and synthetic fixtures.

**Build:** Represent each top-level message object once, including repeated-looking rows. Keep sender attribution provisional, distinguish message text, shared content, media reference and empty payload, and preserve unknown event times.

**Done when:** The selected message ledger balances and source selectors resolve to distinct row attempts; malformed or absent fields yield fixed diagnostics without raw sender/text/URI in public outcomes. Inspect the correction as part of acceptance.

### 3. `IG-MSG-020` — Harden split message parts

**Depends on:** 2. **State:** OpenCode handoff exists; Codex review remains distinct. **Area:** Instagram adapter, limits and fixtures.

**Build:** Handle numbered part files, missing parts, repeated payloads, absent sender/time, and per-part/overall caps without treating a missing part as an empty one. Keep output memory bounded.

**Done when:** Focused synthetic cases demonstrate correct selectors, status/counts and unknown attribution, including an over-limit failure that leaves the prior output intact.

### 4. `IG-MEDIA-021` — Classify message media availability

**Depends on:** 3. **State:** OpenCode reported a handoff; Codex acceptance must inspect actual files and checks. **Area:** Instagram media-preview helper and outcome sink.

**Build:** Classify each message media reference as `local`, `missing`, `web_only` or `unsafe`; count references separately from message rows. Check malformed URLs, path traversal, symlink escape/loops, file type and very large reference lists. Do not read media bytes, copy files or fetch URLs.

**Done when:** Real symlink and synthetic malformed/path/large-reference cases are covered, redacted counts and relative selectors balance, and a failure preserves prior targets. The detailed [work order](WORK_ORDER.md) remains the review checklist until Codex supersedes it.

### 5. `IG-REC-022` — Verify a preview independently

**Depends on:** 4. **State:** OpenCode handed this off `ready_for_review` when this brief was checked; Codex acceptance is pending. **Area:** Separate verifier, manifest/outcomes/reconciliation contracts.

**Build:** Re-read the selected-file manifest, top-level outcomes, nested collection-member ledger, warnings and candidate counters without trusting the producer's totals. Distinguish excluded files, missing/unreadable selected files and unknown row counts. Verify file checksum references and policy versions; use bounded streaming reads.

**Done when:** Untampered synthetic output passes; removed/added/changed outcome lines, wrong counters, unknown-as-zero, missing selected file and mismatched checksum/version fail with redacted reasons. The verifier reports preview integrity only, never vault import success.

### 6. `IG-BUNDLE-023` — Publish a complete preview generation

**Depends on:** 5. **Area:** Shared preview-output writer and verifier entry point.

**Build:** Stage all private preview files under one generation ID, calculate hashes, verify the whole set, then publish one completion marker last. A consumer must reject absent or altered markers/files. Define cleanup/retry behavior for interrupted generations.

**Done when:** A crash before the final marker leaves the last verified generation usable; a mixed generation, missing member or changed byte is rejected; no source archive or old verified report is overwritten on failure.

## B. Shared contract, runtime and durable core

### 7. `IG-CONTRACT-024` — Expand the canonical record contract

**Depends on:** 6 for final source mapping. **Area:** `backend/src/littleinfinity/domain/`, versioned `contracts/`, synthetic fixtures.

**Build:** Define typed candidates for like, save, comment, collection membership/snapshot, message evidence and media metadata. Preserve source account/selector, speaker and text role, privacy scope, original time/unit, timezone/precision and unknown states. Keep source-specific extras in validated namespaced extensions.

**Done when:** Valid and invalid synthetic examples show that different actions do not masquerade as `message_sent`, repeated occurrences remain representable, source/evidence IDs match, and old contract versions are not silently reinterpreted. No database migration is implied by a prototype-only type change.

### 8. `PLAT-001` — Create a reproducible application scaffold

**Coordinate with:** 7; run a target-toolchain check and resolve missing tools as ordinary local setup. **Area:** `backend/`, `apps/web/`, `deploy/`, configuration examples and lockfiles.

**Build:** Pin a reviewed upstream FastAPI-template revision, adapt only compatible API/router, React/Vite, generated client, Compose and quality conventions from [the reference standard](../../Docs/REFERENCE_CODE_STANDARD.md). Use Python 3.13, SQLAlchemy/Pydantic and npm unless an architecture amendment is recorded. Set up a small API entry point, frontend shell, health/empty states, database connection configuration, basic migration path and three-service loopback Compose plan. Keep `.env` secrets untracked and private directories outside Git.

**Done when:** On a documented compatible machine, a fresh locked setup starts the synthetic shell, calls a versioned health endpoint through generated types, runs an isolated migration and stops cleanly. Record upstream revision, copied-file license notices, exact commands, incompatibilities and memory/disk observation. Rohan has authorized ordinary local development tool and dependency setup; follow platform approval requirements if they apply.

### 9. `SEC-001` — Protect the local app session

**Depends on:** 8. **Area:** API auth/config, session store, web login/locked state.

**Build:** Add one-owner passphrase hashing, short-lived same-origin `HttpOnly`/`SameSite` session cookies, CSRF checks for writes, logout/expiry, loopback bind and host/origin validation. Keep personal responses `no-store`; clear in-memory UI data on logout or permission change. Do not import template email, public JWT or superuser defaults.

**Done when:** Synthetic unauthorized, expired, CSRF, invalid-host and logout requests cannot read or change private records; a fresh browser shows a locked state; errors and health checks reveal no personal paths/content. Test actual loopback HTTP cookie behavior before release.

### 10. `IG-DB-025` — Build the PostgreSQL vault schema

**Depends on:** 7–8 and an isolated database. **Area:** `backend/migrations/`, storage mappings/repositories.

**Build:** Before freezing the first migration, check a synthetic contrasting document or measurement against the same source/account, provenance, identity, time, privacy and evidence envelope. Add the smallest source-neutral entity or observation representation demonstrated by that case; do not force it into `message_sent` or an Instagram collection. Do not infer a real second-source export layout from the synthetic case. Add reviewed migrations for source accounts, actors/aliases, batches/files, source records/evidence, event/entity links, supported observations, collection snapshots/members, media references, review/correction and privacy state. Use opaque IDs, foreign keys, named uniqueness and source/policy/parser versions. Store unknown dates explicitly and retain source selectors/checksums separately from cross-export identity keys.

**Done when:** Fresh migration, Instagram and contrasting synthetic inserts, FK/unique violations and isolated downgrade-or-restore path behave as designed; reimport identities can be checked without treating file paths as durable IDs. The contrasting case preserves source/evidence/role/time/privacy without pretending to be an Instagram event. Migrations never run as a hidden side effect of API startup.

### 11. `JOBS-001` — Run durable background work

**Depends on:** 10. **Area:** `jobs/`, worker entry point and PostgreSQL job table.

**Build:** Store job type/scope, policy version, idempotency key, lease, heartbeat, attempts, checkpoint, cancel request and redacted error/status. Claim jobs transactionally; commit effects and checkpoints together. Keep one worker initially and bounded work units so it can stop or retry safely.

**Done when:** Synthetic crash, expired lease, retry, duplicate delivery, cancellation and permission/deletion change do not duplicate effects or expose raw content. API requests return a job ID rather than running a long import in-process.

### 12. `IG-IMPORT-026` — Persist an import idempotently

**Depends on:** 7, 10–11. **Area:** shared ingestion pipeline, storage and worker.

**Build:** Consume versioned adapter candidates through a source-neutral reader, stage approved evidence, apply field/role policy, write bounded transactions, and reconcile each file/row: enumerated = new + matched/updated + skipped + failed. Keep parser/policy versions, conflicts and retained-field checks. Preserve owner corrections, tombstones and two genuine identical occurrences.

**Done when:** Reimporting the same synthetic batch creates no duplicate events; a changed same-key payload produces a reviewable conflict; interruption resumes from committed units; search/evidence reads work after the inbox is disconnected. `eligible preview` and `verified import` remain visibly different states. Real import requires the relevant owner retention decision.

### 13. `INTAKE-001` — Add one generic export intake

**Depends on:** 9, 11–12. **Area:** `ingestion/intake/`, `/api/v1/imports` intake endpoint and adapter registry.

**Build:** Accept an authenticated supported export upload or read-only local folder. ZIP is the first upload container. Stream to private bounded staging, enforce request/compressed/expanded size, entry count, path/symlink/duplicate-name and time limits, and produce a structural manifest. Detect exactly one compatible adapter from content/structure, not a filename or forced dropdown. Inventory private preview generations, define cleanup for abandoned and superseded copies, and retain a verified generation while a batch depends on it. Clean abandoned staging; never import just because upload finished.

**Done when:** The same synthetic Instagram content via ZIP and folder produces equivalent preview identities/counts; unknown, ambiguous, forged, unsafe, over-limit or interrupted input fails closed with a redacted status. A synthetic abandoned upload and repeated preview have bounded private copies without removing the only verified report in use. No Instagram-only upload route or source-specific SQL exists.

## C. First useful Instagram library

### 14. `IG-ACTION-027` — Store like and save actions

**Depends on:** 12. **Area:** Instagram candidate mapping and event/entity storage.

**Build:** Map liked and saved rows to distinct event types linked to a post entity, keeping original link/key, raw/normalized time, provenance and explicit unknown time. Avoid merging separate occurrences merely because URLs match.

**Done when:** One synthetic post can have both actions and return both evidence links; reimport does not inflate counts; missing dates remain unknown; malformed post identifiers become reviewable failures, not invented entities.

### 15. `IG-COLLECTION-028` — Store saved collections

**Depends on:** 14. **Area:** Instagram collection mapping and snapshot/member storage.

**Build:** Persist collection snapshots and member links to saved post entities, preserving source selectors and batch context. Treat collection names and membership as source observations; do not invent a member-add date from an export timestamp. Leave rename/cross-export identity ambiguity reviewable.

**Done when:** Synthetic collection parent and member ledgers balance, a missing target or duplicate member is reported, and later imports do not silently rewrite old snapshots or corrections.

### 16. `IG-SAVED-031` — Query the saved-post library

**Depends on:** 14–15. **Area:** retrieval repositories and versioned query contract.

**Build:** Support bounded caption/creator literal search, save-date and collection browsing, liked-and-saved overlap, source links and provenance. A creator caption is attributed to its creator; it cannot become an owner-authored statement. Return unknown-date and missing-caption states rather than dropping records.

**Done when:** Captioned/captionless and mixed-language synthetic posts can be found by the supported filters; overlap includes separate like/save evidence; cursor order is stable; permission/exclusion rules are applied before results. Measure representative query plans before adding indexes.

## D. Private text, identity and control

### 17. `IG-TEXT-029` — Retain approved message/comment evidence

**Depends on:** 12 and a concrete retention scope for real data. **Area:** Instagram text candidates, evidence storage and policy checks.

**Build:** Keep original and safely normalized text, transform version, role, sender/recipient status, source selector and raw time only for selected categories/fields. Separate message content, shared text, creator text and comment event-only rows. Do not auto-label a current-name alias as Rohan.

**Done when:** Synthetic exact evidence reopens without the source folder, repairs are reversible from retained original text, missing comment text still yields an event where supported, and third-party/shared words cannot enter owner-authored queries. The real export stays out of the vault until Rohan chooses fields and scope.

### 18. `IG-ALIAS-030` — Review account identities

**Depends on:** 17. **Area:** alias review domain/storage and API contract.

**Build:** Store account and historical alias candidates with source/time evidence, review state, correction history and explicit `confirmed`, `provisional` or `other` attribution. Permit Rohan to correct an earlier identity decision without rewriting original text.

**Done when:** A renamed/ambiguous sender remains provisional until confirmed; a correction changes eligible owner queries and survives reimport; display-name equality alone never confirms identity. All changes leave an audit trail.

### 19. `PRIV-001` — Enforce hide, exclude, correct and delete

**Depends on:** 10, 12, 18. **Area:** `privacy/`, storage, jobs and retrieval policy.

**Build:** Give the four actions distinct semantics: hide affects presentation; exclude removes a record from retrieval/enrichment; correction adds a reviewed interpretation; delete removes scoped evidence and derivatives while retaining opaque reimport/restore tombstones. Version policy decisions and track derived dependencies. Cancel or invalidate queued/ongoing work when policy changes.

**Done when:** Synthetic excluded/deleted content cannot return through search, timeline, embeddings, cards, jobs or reimport; corrected evidence remains traceable; a restored older backup cannot expose deleted content before journal replay. UI must preview affected scope for irreversible deletion.

### 20. `IG-SEARCH-032` — Search scoped text and timeline

**Depends on:** 17–19. **Area:** exact retrieval, timeline projection and result contracts.

**Build:** Query retained message/comment text with source, text role, author-review state and date filters before constructing excerpts. Return source/selector/evidence link, text role, time precision and coverage. A generic `author_role: user` or `actor_id: self` must not imply confirmed ownership; owner-confirmed results require reviewed attribution. Put undated records in a separate timeline group. Start with exact literal matching; do not imply semantic understanding.

**Done when:** Synthetic third-party/shared content is not returned as Rohan's own words, unknown time is not replaced with import time, excluded/deleted records are absent, cursor boundaries are stable, and empty/partial-coverage states are explicit.

## E. Connect the real app

### 21. `IG-API-033` — Expose versioned product endpoints

**Depends on:** 9, 12–13, 16, 18–20. **Area:** `api/`, generated OpenAPI/types and integration contracts.

**Build:** Add versioned session-protected endpoints for intake/import progress and reconciliation, source/alias review, saved library, evidence, exact search, timeline and privacy controls. Validate bounded inputs/outputs, stable codes and cursor sorting. Translate internal failures to redacted `{code, message, request_id}` and keep paths/content out of logs and health responses.

**Done when:** Generated TypeScript types match the reviewed OpenAPI contract; unauthorized and policy-disallowed requests fail; cancellation/retry and partial states are represented; database/worker interruptions return a safe status rather than a false `verified` result.

### 22. `IG-UI-034` — Build import and review screens

**Depends on:** 21. **Area:** `apps/web/` import route, generated client and accessible components.

**Build:** Let Rohan upload a supported export or select a local folder, see detected/ambiguous source, choose categories and retained fields, inspect counts/failures/identity warnings, then explicitly start a durable import. Show progress, retry/cancel, partial/verified outcome and the distinction between staged, previewed and imported. No fake live controls.

**Done when:** A synthetic user journey handles a good ZIP, unsupported format, partial preview, rejected field choice, cancellation and completed import. Keyboard/error announcements work; no personal excerpts persist in browser storage. The screen never suggests that a staged ZIP is already knowledge in the vault.

### 23. `IG-UI-035` — Build the saved-post library screen

**Depends on:** 16, 21. **Area:** `apps/web/` saved library route and evidence drawer.

**Build:** Browse creator/date/collection views, search captions, show like/save badges separately, and open validated source links and retained evidence. Keep visible creator attribution and unknown/captionless states. Use stable pagination and scoped loading/error/empty views.

**Done when:** Synthetic captioned and captionless posts, a collection member and a liked/saved overlap are easy to find and inspect; API failure or missing source link is explained; responsive and keyboard flows remain usable.

### 24. `IG-UI-036` — Build text search and timeline screens

**Depends on:** 20–21. **Area:** `apps/web/` search/timeline routes and evidence drawer.

**Build:** Provide source, role, reviewed-author and date filters, dated/unknown-date timeline sections, visible coverage warnings and evidence detail. Show provisional sender and creator/shared text labels as such. Make correction/exclusion controls visible only where their API path works.

**Done when:** Synthetic journeys find an owner-confirmed message, another speaker's message, an undated comment and an excluded item with correct visibility. Keyboard focus, narrow-screen drawer, loading, empty, partial and expired-session states are checked.

## F. Recovery, second source and release

### 25. `BACKUP-001` — Back up and restore the private vault

**Depends on:** 10, 12, 19. **Area:** backup job, `scripts/`, manifest and operator runbook.

**Build:** Coordinate a consistent PostgreSQL dump with retained media/file manifest; encrypt outside Git; keep keys separate; exclude staged uploads and source inbox. Restore into a new isolated vault, compare counts/checksums and run reference queries. Apply the latest deletion journal before exposing restored content and document snapshot expiration/pruning.

**Done when:** A synthetic restore works with the inbox disconnected, retains corrections and evidence links, rejects a stale/missing deletion journal, and demonstrates failure recovery. A successful archive write alone is not accepted as proof of restore.

### 26. `SOURCE2-001` — Prove a contrasting source adapter

**Depends on:** 7, 12–13, 19, 25 and source-specific permission for real inspection. **Area:** a new adapter under `ingestion/adapters/`, shared contract tests and source review.

**Build:** Select an available source that contrasts with Instagram, preferably Rohan-authored notes/conversation if permitted. First record a small annotated source-shape and retained-field mapping; implement detection, preview, redacted diagnostics, versioned candidates, idempotent import and identity/time handling through the existing intake/pipeline/vault. Do not guess an unseen Google/Notion/ChatGPT layout or fork the database.

**Done when:** Synthetic normal/malformed/reimport cases pass the same reconciliation and privacy contracts, a permitted private sample confirms real fields when authorized, and both sources can coexist without resetting Instagram evidence or corrections. If no second source is available, record the blocker; do not claim R1a.

### 27. `INSIGHT-001` — Produce one defensible cross-source insight

**Depends on:** 20, 26. **Area:** deterministic aggregate query, evidence/coverage contract and simple card.

**Build:** Choose one narrow useful question supported by the two sources. Define eligible records, date window, source coverage, denominator, exclusions, units and method version. Compute over the full eligible set and show supporting examples as examples, not as the count basis.

**Done when:** A synthetic reference set verifies the number and attribution; a missing source period stays unknown; changing a policy or imported batch invalidates/recomputes the result; Rohan can open the evidence and understand the limitation.

### 28. `IG-QA-037` — Accept the integrated R1a workflow

**Depends on:** applicable packages 1–27 and owner-approved scope for any real-sample quality check. **Area:** integration/e2e checks and acceptance report.

**Build:** Exercise upload and folder parity, preview/reconciliation, explicit import, reimport/conflict, saved library, text search, alias correction, privacy actions, second source, insight, backup and isolated restore. Measure declared dataset size, memory, disk, import rate and p95 search latency on the target profile. Inspect a small authorized sample for retained-field coverage; do not put it in Git.

**Done when:** The report names exact commands/environment, pass/fail/skipped checks, reference questions, counts, performance, remaining defects and reviewer disposition. A green synthetic test suite alone cannot prove real export completeness or useful answers.

### 29. `RELEASE-001` — Package a recoverable local release

**Depends on:** 28 and the required Rohan decisions on real retained fields, access mode and release usefulness. **Area:** `deploy/`, version manifest, runbooks and release decision.

**Build:** Produce pinned three-service loopback packaging, migration/upgrade and restore instructions, configuration examples without secrets, explicit first-run/locked/error states and a release manifest of schema/parser/policy/dependency/model revisions. Rehearse fresh install, upgrade on a restored copy, backup recovery, stop/restart and provider-disabled behavior. Check accessibility/security gates and clean Git artifacts.

**Done when:** Rohan can install, open, stop and recover the accepted local product on the target machine; the release report records known limitations and explicit owner acceptance. No archive cleanup, remote exposure, cloud call or publication is implied by packaging.

## Owner decisions needed at task gates

1. Before real message/comment/media import: which exact categories and third-party fields may be retained; current synthetic-only work can continue.
2. Before task 26's real sample: which contrasting export is available and authorized for this purpose.
3. Before tasks 28–29's real-use acceptance: target device, local-only versus remote access, recovery key/storage location, and acceptable evidence quality. Loopback remains the baseline until Rohan chooses otherwise.
4. Cloud AI, spending and archive deletion are outside these 29 packages and remain disabled/unperformed without separate decisions.
