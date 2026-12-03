# Design Review and Proposed Amendments

Date: 2026-11-27  
Status: Historical review completed on 2026-11-27; owner-dependent choices still await decision. Synthetic preview code was built later. Use [the master plan](PROJECT_MASTER_PLAN.md) and [current status](WHERE_WE_ARE.md) for present execution state; no personal-data product or release benchmark has been completed.

## Verdict

The direction is sound: separate code, temporary imports, and durable private knowledge; retain evidence; add sources through adapters; keep models replaceable. A wholesale redesign is not justified by the information available.

The plan was too confident about how much can be settled before samples and too ambitious for the first release. The purpose of planning is to make necessary changes local and inexpensive. It cannot eliminate future parser fixes, migrations, or model replacements.

## Findings

| ID | Priority | Finding | Recommended correction |
| --- | --- | --- | --- |
| DR01 | Before archive deletion | Successful import counts and a database backup cannot prove that every useful original field was captured correctly | Validate retained content at field level against representative samples. Keep originals during the pilot if acceptable, preferably in an encrypted offline backup. Explain discarded fields before cleanup; respect an explicit decision not to retain originals |
| DR02 | Before implementation | Even the proposed R1 combines many sources and several discovery features | Split R1 into R1a, a focused proof with two contrasting sources, and R1b, expansion after quality gates pass |
| DR03 | Before analytics | Top-ranked search passages are not a representative analysis of a person's history | Separate evidence retrieval from corpus analysis. Compute metrics over a declared eligible dataset and expose the analyzed portion, exclusions, and limitations |
| DR04 | Before backup cleanup | A blanket maximum backup age of 30 days conflicts with recovery after a year of inactivity | Preserve the newest three verified recovery snapshots by count. Age alone must not erase the last good copy. Handle deletion requests through a separate scoped purge policy |
| DR05 | Before insight generation | Generated summaries or repeated copies could become their own apparent corroboration | Track evidence origin and lineage; never count a generated claim or its copies as independent source evidence |
| DR06 | Before durable imports | The custom job subsystem and model-sharing arrangements add engineering risk | Keep one worker and bounded checkpointed tasks; implement only required retry/cancellation behavior, not a generalized workflow platform |
| DR07 | Before selecting final runtime | The 8 GB machine profile and laptop-only use are assumptions, not confirmed operating requirements | Confirm device/access expectations and benchmark the chosen profile. Phone use while the laptop is off requires an available host or another deliberate deployment |
| DR08 | Before final cloud decision | A local knowledge store does not by itself provide offline generative chat | Make offline retrieval versus narrative generation explicit; cloud opt-in or a separately benchmarked local LLM are different choices |
| DR09 | Before expanding source coverage | A shared schema can be extensible, but arbitrary future formats will not be understood automatically | Version adapters and domain extensions; preserve unknown-format inventory and avoid silent fallback mappings |
| DR10 | Before prioritizing the roadmap | A technically correct archive can still fail the self-discovery goal | Add one useful, evidence-backed descriptive discovery to R1a, with the owner able to inspect and correct it |

## R1a and R1b

R1a: one owner; two contrasting sources, ideally user-authored conversations/notes plus activity records; import preview and reconciliation; retained evidence; exact and basic semantic search; a timeline; one narrow descriptive insight; correction/exclusion/deletion; and backup/restore.

Start synthetically while exports are absent. Use the first available real samples for validation. A synthetic demonstration is not proof of real personal insight.

The descriptive insight must state exactly what was counted. For example, a configured topic's matched records by month with source breakdown is acceptable; a claim about motivation or causes is not established by that chart.

R1b adds more adapters, resurfacing, richer interest navigation, and optional generated answers after R1a demonstrates evidence quality and useful retrieval. All eleven long-term features remain in scope.

## Retention and information loss

The permanent vault should preserve enough approved original content to revisit an interpretation. A cleaned record and a vector cannot reconstruct a discarded source field. A parser bug can survive into a perfectly restorable backup.

Therefore use both record-count reconciliation and field-level spot checks. Verify attribution, timestamps, content, branches, relevant metadata, and media mappings. A pilot copy of original exports helps repair missed fields; whether to keep that copy depends on why the owner wants raw files removed. It is a proposed precaution during validation, not a permanent runtime dependency or permission to keep extra data against the owner's wishes.

The trade-off needs a direct answer: is cleanup mainly for disk space, privacy, or separation from code? A private permanent vault solves code separation, but retaining full evidence may not dramatically reduce total storage and is not complete personal-data erasure.

## Knowledge quality and changing interpretations

Classify original source records, owner corrections, generated interpretations, and copied/quoted material separately. A regenerated summary is not new corroboration. When new evidence arrives, invalidate dependent interpretations and recompute affected metrics; preserve prior versions and the owner's review history.

Different historical statements may coexist with dates and attribution. This is ordinary evidence management and does not add the excluded standalone contradiction-detection feature.

For broad claims, record scope and method: eligible records, analyzed records, sources, time range, exclusions, taxonomy/model version, and unresolved classification. Search snippets can explain a finding, but their existence does not validate an aggregate.

## Database and structure alternatives

Keep React, Python, and a modular backend. The future directory map is a responsibility map, not a requirement to create every folder or service immediately. Build the modules needed by R1a first.

PostgreSQL + pgvector remains the recommended integrated storage path. SQLite is a credible simpler alternative for a local single-user application. SQLite WAL allows simultaneous readers and a writer; “we have an API and a worker” alone is not a sufficient reason to reject it. The real comparison is deployment simplicity versus the chosen relational/text/vector capabilities, operational needs, and measured resource footprint.

Do not build both databases or promise transparent interchangeability. Preserve versioned portable records and clear storage boundaries so a deliberate migration is possible if justified. Final runtime choice may be affected by the owner's access expectations; no switch is made by this review.

## Corrected backup proposal

Normal recovery retention: keep the newest three verified successful snapshots until replaced. Run cleanup only after verifying a replacement; do not age out the last known-good copy on startup after a long pause.

Personal-data deletion: identify all snapshots containing the deleted scope, produce a verified snapshot of the remaining permitted data when feasible, and then expire/prune affected snapshots. Proposed cleanup target is within 30 days while the application and media are available. Show delays explicitly. A snapshot retained for recovery is not an excuse to claim the deleted content has been erased.

If no clean replacement can be made, surface the conflict rather than silently keeping deleted content or destroying the only recovery copy. An explicit request to erase everything may intentionally remove every snapshot and takes precedence over normal recovery retention. The app cannot remove copies on disconnected or unknown devices.

## Questions that materially affect the design

1. Is removing raw exports mainly about freeing storage, privacy, or keeping the repository clean?
2. Is laptop-only use enough, or should it work on the phone/away from home while the laptop is off?
3. May selected excerpts be sent to a cloud AI service after explicit opt-in, or must generative answers also stay completely offline?

## Evidence consulted

- [SQLite use cases](https://www.sqlite.org/whentouse.html) and [WAL behavior](https://www.sqlite.org/wal.html) support the narrower concurrency distinction above.
- [restic retention](https://restic.readthedocs.io/en/stable/060_forget.html) distinguishes removing snapshot references from pruning stored data.
- [FastAPI background tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) supports separating heavy jobs from ordinary request handling; it does not validate our proposed job implementation.
- [Timelinize's source-retention guidance](https://timelinize.com/docs/data-preparation) illustrates the recovery value of originals during early development; our retention policy still needs to fit this owner's intent.

This is a documentation and architecture review. Hardware, adapters, database behavior, and AI outputs still need execution-based validation.
