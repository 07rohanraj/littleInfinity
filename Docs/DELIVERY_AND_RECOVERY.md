# Delivery Gates and Recovery Plan

Date: 2026-11-27  
Status: Historical 2026-11-27 proposal. The current task order and acceptance gates are in [the master plan](PROJECT_MASTER_PLAN.md) and [SDLC playbook](SDLC_PLAYBOOK.md). Some synthetic prototype tests have since run; no runnable personal-data application, migrations, or release benchmark has been completed.

## Current completion state

Completed in the planning phase: specification review; related-project research; recommended scope, storage/retention, architecture, stack, interfaces, cost controls, and delivery sequence; evidence sources documented.

This section records the state on 2026-11-27. Since then, the previous agent inspected the authorized Instagram export for preview design and OpenCode built synthetic preview code. Current progress is in [Where we are](WHERE_WE_ARE.md). Runtime/dependency installation, durable vault import, measured product quality and performance remain pending.

## Build sequence

| Stage | Deliverable | Exit gate |
| --- | --- | --- |
| 0. Approval | Accept or amend the baseline, especially retained evidence and optional cloud policy | Decisions marked accepted with approval date/commit |
| 1. Reproducible scaffold | UI/API/worker/database startup, locked dependencies, migrations, configuration examples, local login, synthetic-only CI | Fresh environment starts with no personal files or external AI calls; secrets/data paths outside repo |
| 2. Synthetic vertical slice | One synthetic adapter, canonical evidence, repeated-import handling, lexical search, timeline | Correct counts, exact evidence after inbox removal, interruption recovery, deletion, and backup restore |
| 3. Sample validation | Inspect small approved ChatGPT/Notion/Google samples; implement source mappings and streaming | Every enumerated item reconciles; unreadable files visible; attribution/time cases checked |
| 4a. R1a | Two contrasting sources, local search, timeline, one descriptive discovery, and data controls | Evidence quality, field-level import checks, deletion/restore, and resource profile validated |
| 4b. R1b | Broader sources, resurfacing, richer interests, optional cited chat | Expanded reference questions pass; corpus coverage and generated-evidence lineage checked |
| 5. R2 | Graph, behavioral patterns, belief evolution, richer interests and insights | Typed links, coverage-aware metrics, user corrections, and reviewed language interpretation |
| 6. R3 | Goals and decision analysis | Unknown outcomes preserved; user confirmation outranks inference; historical reasoning distinguished from hindsight |
| 7. R4 | Experimental historical Twin | Personal evidence cutoff enforced, hypothetical label, reference examples, explicit limitations |

Real data may arrive during stages 1–2. Arrival changes which adapter can be validated next; it does not justify bypassing retention, attribution, or recovery checks. No calendar delivery promises are made before sample and environment inspection.

## First scaffold contents

- Create the agreed repository structure and a small runnable UI/API.
- Pin Python/Node/database families, resolve compatible package versions, and create lockfiles.
- Build one release image and run the API and worker from it; serve the built frontend from the API.
- Configure explicit external inbox/vault/backup locations and a model cache.
- Add minimal migrations for sources, batches, retained evidence, events/entities, jobs, and permissions.
- Add a health view reporting database/schema, worker, model availability, and provider-disabled status without exposing private paths or secrets.
- Set local-only access, secret redaction, synthetic fixtures, and data-leak checks.
- Provide setup, start/stop, diagnostics, and backup/restore scripts with clearly documented effects.

No blanket account export or personal-data ingestion is required to make this scaffold work.

## Meaningful validation cases

| Area | Required cases and pass condition |
| --- | --- |
| Reconciliation | All input items accounted for; unreadable files are separate errors; no silent drops |
| Identity | Same import twice creates no extra event; distinct repeated watches survive |
| Time | Offset, date-only, unknown zone, out-of-order, interval/snapshot, and cutoff cases behave as specified |
| Attribution | Assistant/other-speaker/quoted/hypothetical text does not become a user belief |
| Resilience | Interrupt and resume from committed progress; stale lease recovery; cancellation; bounded retries |
| Retrieval | Exact and semantic reference queries retrieve expected evidence under filters |
| Citation | Every displayed reference resolves to allowed retained content; manual review checks actual support |
| Privacy | Excluded/deleted material absent from search, graph expansion, cached answers, and dependent insights |
| Inbox independence | Disconnect the inbox and verify search, citations, metrics, and selected media still work |
| Backup | Restore to an isolated vault, compare counts/checksums, replay deletion journal, and run reference queries |
| Budget | Disabled provider makes zero generation calls; preflight blocks over-budget jobs and model escalation |
| Resource use | Measure memory, disk growth, batch throughput, and latency; no assumption of unlimited RAM |
| UI | Import preview/report, partial/error states, evidence inspection, and correction/deletion flow work end to end |

Proposed starting evaluation set: 30 synthetic/reference questions spanning exact lookup, semantic matches, date/source filters, counts, attribution, absence of evidence, and deletion. Every deterministic expected result must pass. For semantic retrieval, target the expected supporting record in the top 10 for at least 90% of the clearly answerable reference queries; record failures and revise the benchmark as real samples expose gaps. This is a project acceptance target, not a measured result or a universal quality guarantee.

Suggested interactive target: p95 lexical retrieval under 1 second and semantic retrieval under 3 seconds on a declared 100,000-chunk test dataset with imports paused. Record hardware, cold/warm cache, and concurrency. A failure triggers query/index/batch tuning; do not promise this target before measurement.

## Release discipline

Keep changes reviewable in small commits or branches. Use migrations rather than ad-hoc database edits. CI receives synthetic fixtures only. Preserve an artifact manifest with Git revision, schema version, dependency locks, image digests, and embedding model/tokenizer revisions.

A setup check must validate external paths, an owner-verified encrypted storage location, permissions, free space, and available memory before personal import. The app must not pretend that checking a path proves full-disk encryption. If the personal-data boundary is not ready, keep using synthetic data.

Locking versions preserves repeatability; it does not replace security updates. Review dependencies before a release, when an advisory affects the application, and after a long pause. No automatic ChatGPT reminder or monitoring task is created by this document.

## Backup design

Use a consistent PostgreSQL logical dump and a manifest of copied media/evidence files. Pause mutations that could change/delete referenced files during the backup window, or take an equivalent coordinated snapshot. Do not claim that copying a live database directory is a complete backup.

Encrypt dumps/manifests/media with restic. Temporary dump staging stays within the encrypted vault and is removed after successful backup. Store recovery credentials separately from the encrypted backup and test them.

Create a backup after a verified import and before schema upgrades or destructive maintenance. Offer a daily backup while the app is running and the target is connected. Keep the newest three verified successful recovery snapshots until replacements are verified; age alone must not delete the last known-good copy after inactivity. Treat personal-data deletion separately: create a clean verified recovery snapshot where feasible, then expire and prune affected older snapshots, with a proposed 30-day cleanup target while the app and backup media are available. Show delays and any recovery-versus-erasure conflict explicitly. An explicit full-erasure request may remove all recovery copies. Use a second device/location for protection against loss of the primary disk.

A snapshot deletion is not the same as removing its stored data; follow the backup tool's prune procedure and verify repository health afterward. A restore test must precede offering source-archive cleanup.

## Restart after a year

1. Preserve the existing vault and make a recovery copy before changes.
2. Read the last known-good release manifest and the current migration/recovery notes.
3. Restore or start the matching database version in an isolated environment.
4. Check application/database support status before normal networked use; apply compatible security updates deliberately.
5. Restore the database and selected files, verify checksums/counts, and apply the latest deletion journal before exposing results.
6. Load the pinned embedding model or rebuild a new versioned index from retained evidence.
7. Run the reference questions and core privacy/recovery checks.
8. Start local search and timeline. Re-enable external generation only after rechecking provider availability, pricing, and data permissions.

If a historic image is unavailable, build from lockfiles or migrate a restored copy with documented versions. An archived image can aid recovery but is not proof that old software remains secure.

## Recovery and replacement scenarios

| Failure | Expected response |
| --- | --- |
| Cloud model retired / API unavailable | Keep local features; evaluate a replacement provider/model using the reference set; update config and price table |
| Embedding model unavailable | Use retained model files; otherwise re-embed retained text into a new index without overwriting the old set until checked |
| Export layout changes | Update only the affected adapter/version and regression samples |
| Database schema upgrade fails | Stop writes, keep diagnostics, restore the pre-upgrade snapshot into an isolated vault; do not improvise destructive fixes |
| Disk nearly full | Pause imports before allocating more space; retain resumable state and report actual requirements |
| Backup drive disconnected | Show stale backup and pending deletion cleanup; block claims that backup-dependent operations are complete |
| Original import removed | Continue from retained evidence; explain limitations for discarded fields or unretained media |
| Owner deletes a source | Immediately exclude it, cancel related jobs, remove derivatives, and track affected backup snapshots |
| Old backup contains deleted content | Replay current deletion journal; quarantine the restore if the journal is missing or stale |

## Changes requiring another design decision

Return to the owner with evidence before changing local-only operation to hosted access, sending a new category of personal data externally, increasing the spending policy, reducing retained evidence, replacing the primary database, or treating an inferred trait as an accepted fact.

Routine patch updates, parser fixes, and indexing improvements can proceed within the approved design and existing authorization, with relevant checks and documentation.
