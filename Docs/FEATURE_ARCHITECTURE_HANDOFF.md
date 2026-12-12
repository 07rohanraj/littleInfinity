# Little Infinity feature architecture and handoff

**Prepared:** 9 December 2026. **Status:** Planning guidance for synthetic development. This document refines the [master plan](PROJECT_MASTER_PLAN.md), [product blueprint](PRODUCT_BLUEPRINT.md), [retention design](DATA_AND_RETENTION.md), and [EGM review](Reviews/2026-12-06-EGM/consolidated_review_report.md). It does not declare a release ready or choose real personal-data categories.

## 1. The product contract

The useful unit is a retained piece of evidence with a clear origin, time status, speaker or actor, and permission. Events, documents, observations, and quoted statements remain different kinds of records. Search, timeline, graph, metrics, and AI answers are views or derivatives over those records. A derived result names its inputs and method and is rechecked when inputs or permissions change.

The UI must answer four questions for any personal claim: **What is being claimed? What exact record supports it? Whose words or activity are they? What is unknown or missing?** An unanswered question is a product state, not a hidden error. A top search result is not a population count. A model interpretation is not an original source statement.

Rohan has chosen that generated answers may be used immediately without asking him to confirm each one. Present those interpretations as generated, with citations and uncertainty. They may feed other derived features while carrying their provisional origin and dependency links; they never become original source evidence. If he rejects one, withdraw it from future answers and reconsider every saved insight, link, goal, or other derivative that used it. A rejection does not rewrite the original record. The exact runtime support check remains [EGM finding M3](Reviews/2026-12-06-EGM/goldfish_review_report.md); its earlier confirmation gate must be replaced with this choice before implementation of generated answers.

Rohan prefers deletion to consume little space. Approved text and structured records belong in PostgreSQL; optional media bytes live in approved private file storage. Vectors are rebuildable search artifacts. Deletion must offer a minimal suppression option and a full-erasure option; the default, backup cleanup behavior, and warning about reimport remain open. Do not silently treat inbox removal as erasure. A tiny identifier retained to prevent reimport is still sensitive metadata and must be disclosed. See [retention](DATA_AND_RETENTION.md) and [EGM finding L4](Reviews/2026-12-06-EGM/goldfish_review_report.md).

## 2. Build order and decision authority

The established PostgreSQL and source-neutral modular architecture remain. Codex owns architecture guidance, integration review, consequential contract changes, and acceptance evidence. OpenCode can implement and make routine local design decisions within documented contracts; Codex review is asynchronous feedback, not a work-start gate. Rohan decides which personal information to retain, whether to allow external processing, how to access the app, and when to release or erase data.

OpenCode should turn each section below into small work items. Before a work item, state the owning module, input and output contract, permission checks, failure result, migration/rollback effect, and one ordinary plus one adverse synthetic case. Where a consequential decision is pending, implement the synthetic, reversible part and leave the dependent real-data behavior disabled. Do not expand a route merely because a backend helper exists. Do not claim a task complete from a handoff flag, SQLite-only test, mock screen, or unverified backup.

The near-term integrated path is: verify PostgreSQL migrations and a truthful worker; persist one small synthetic source with evidence; prove reimport and inbox disconnection; apply privacy controls; complete a saved-library screen; prove backup/restore; add one contrasting source; then compute one narrow cross-source measure. The [current work order](../Codex/WORK_ORDER.md) describes the foundation correction. Use the [backlog](../Codex/TASK_BACKLOG.md) for package IDs and the [SDLC playbook](SDLC_PLAYBOOK.md) for release gates.

## 3. Cross-cutting contracts that every feature uses

| Contract | Required behavior | Example of a failure that must stay visible |
| --- | --- | --- |
| Source coverage | Record what files, accounts, categories and periods were included, excluded, unreadable, or unknown. | A month without records is shown as a coverage gap, not zero activity. |
| Time | Keep original value, meaning, precision and timezone status. Event time, record time, import time and inference time differ. | A day-only note does not appear at invented midnight. |
| Identity and authorship | Stable internal IDs, versioned source keys, aliases with review state and speaker/actor separation. | A matching display name cannot confirm the owner; a parser upgrade cannot resurrect a deleted record. |
| Evidence | Each displayed quote reopens approved retained content and its source selector after the inbox is disconnected. | An unretained attachment is shown as unavailable, not reconstructed from metadata. |
| Policy | Filter at reads and before effects commit; invalidate results when current policy removes input. | A running worker cannot publish an excluded item after a deletion. |
| Derived state | Store input IDs, corpus scope, coverage, method/model revision and review state. | A new counterexample or newly imported period makes an older insight stale. |
| Work status | A status of done follows committed effects and reconciliation, with bounded retry/cancel behavior. | An API call cannot mark a job complete merely by changing its status row. |
| Recovery | Restore database, retained files, corrections and current deletion policy into an isolated vault before use. | An intact but stale deletion journal cannot unlock an older backup. |

The [EGM resolution report](Reviews/2026-12-06-EGM/goldfish_review_report.md) gives precise proposals and synthetic tests for eight missing transition contracts: identity-policy continuity, preview-byte binding, privacy/job commit order, deletion-journal freshness, corpus revision, embedding-set identity, answer support, and text-span coordinates. Treat these as design work to reconcile before each named feature gate, not as implemented facts.

## 4. Feature behavior and acceptance design

### F01 — Search and optional AI answers

Start with exact evidence search over permitted retained text. Query filters include source, time precision/range, role, author review state, and privacy scope. A result states whether it matched literally or through a later semantic index. When the index is absent or rebuilding, exact search remains usable and status is visible.

Optional generation receives only a bounded set of currently permitted records and deterministic counts. It returns sentences linked to evidence and keeps an unsupported-answer state. Generated interpretations are immediately usable as clearly marked output and may contribute to further provisional interpretations; they do not become source evidence. Rejection records the rejected claim/method and invalidates derivatives that depended on it. Corrections by Rohan outrank later regenerated interpretations. A valid citation ID alone does not prove sentence support; define the support gate and measure false support before enabling this feature on personal data.

**Accept when:** exact search still works without models; quoted spans reopen precisely; source/role/privacy filters hold; unsupported premises get an honest answer; a rejected interpretation stops influencing future saved knowledge and related views.

### F02 — Knowledge graph

Keep graph facts as typed relational edges with evidence, date validity and review state. A topic mention, an identity match, a source statement and a model suggestion are different edge types. Candidate person/account merges need corroborating identifiers or owner confirmation. A graph screen fetches one bounded neighborhood at a time and has a list view with the same information.

**Accept when:** the same name for two people stays separate; a copied statement does not count twice; rejecting or deleting support withdraws affected edges; a dense/cyclic neighborhood remains bounded; every visible edge opens its evidence or says why support is unavailable. A graph database is a later measured choice, not part of this feature by default.

### F03 — Timeline

Project only supported occurrence times onto the timeline. Show day-only precision and unknown timezone explicitly; keep unknown-date items in a separate group. Snapshots and intervals show their observed window, not a guessed instant. Import date is provenance, not event date. Duplicate imports do not add duplicate occurrences, while genuinely repeated actions remain distinct.

**Accept when:** same-day events sort stably; unknown dates stay visible; a collection snapshot is not presented as the date each item was saved; source coverage is shown alongside apparent quiet periods.

### F04 — Behavioral patterns

Define each measure by its eligible source records, unit, observed window, overlap rule and denominator. Count distinct events only where the source actually establishes separate occurrences. For duration, use only source intervals or measured durations; a watch event alone cannot establish time watched. Compare like units and coverage before writing any interpretation.

**Accept when:** overlapping phone snapshots do not inflate totals; missing months remain unknown; source filters change numerator and denominator together; examples support but never replace the corpus calculation. Start with a small number of source-specific measures rather than a universal behavior score.

### F05 — Historical statement and belief review

Extract candidate propositions only from text with attributable speaker, context and modality. Questions, quotations, jokes, hypotheticals, assistant replies and third-party messages cannot become confirmed owner positions. Keep each dated source statement and any later retraction. The screen may compare statements but does not infer the owner's present belief from silence.

**Accept when:** a change view opens both original passages; negation and later retraction remain visible; uncertain attribution suppresses an owner-belief label; a rejected interpretation cannot reappear as confirmed after regeneration.

### F06 — Resurfacing older records

Choose permitted older evidence using stated age and recent-in-app display history. Provide hide and snooze for presentation, separate from exclude and delete. Say why a record is shown. Do not imply that Rohan had forgotten it or that it was important simply because it is old.

**Accept when:** repeated cards respect snooze, excluded records disappear, missing-date records are handled explicitly, and a removed input cannot be resurfaced from a stale cache.

### F07 — Interest mapping

Topics are reviewable labels attached to evidence with method version and role. Compute recurrence over a declared eligible set and show source mix and observed periods. Search, save, author statement and creator caption are different signals; do not turn a save or a creator's caption into an owner belief. Keep unique items and repeated events as separate measures.

**Accept when:** a label can be renamed or rejected without changing the original text; counts survive repeated import; added counterexamples or newly covered periods invalidate old cards; source exclusion changes the visible scope and measure.

### F08 — Goals

An intention extracted from a statement is a candidate goal. Distinguish proposed, owner-confirmed, paused, completed, abandoned and unknown states using dated supporting evidence. An old wish is not automatically an active commitment; no outcome record is not a failure. A user edit changes the reviewed state with history, leaving the original words intact.

**Accept when:** casual wishes and negations are not silently promoted, due-date precision is preserved, completed status cites outcome evidence or explicit owner confirmation, and rejected candidates remain rejected after reimport.

### F09 — Decisions

Represent a choice, alternatives known at the time, contemporaneous reasons, later reflections and outcomes as separate evidence classes. Link them cautiously with role/time checks. Present missing alternatives as unknown rather than inventing them. Never backdate hindsight as the original reason.

**Accept when:** a later explanation remains visibly later, uncertain actor/time prevents an asserted decision, a correction changes the interpretation without rewriting the source, and the screen opens every cited record.

### F10 — Insights

Begin with one descriptive cross-source measure whose counted rule, denominator, coverage and method can be explained in one sentence. Add interpretations only as reviewable derivatives with support and counterevidence. A claim depends on the eligible corpus as well as the records it cites; a new record can change the answer even if old supports remain unchanged.

**Accept when:** source/permission changes and a newly imported counterexample mark a card stale, a rejected AI interpretation is reconsidered wherever reused, and unsupported causal or clinical claims are not presented as established facts.

### F11 — Historical hypothetical response

This remains optional and experimental. Build a revocable evidence snapshot with an explicit cutoff, permitted sources, missing-period notice and policy/model versions. A response uses only evidence available under that snapshot and is labelled hypothetical. It cannot act as Rohan or issue external actions. A model's general background knowledge may extend past the cutoff; explain that limit in the feature.

**Accept when:** post-cutoff personal evidence stays out, a deleted or corrected input revokes dependent responses, sparse evidence leads to uncertainty, and disabling the experiment leaves ordinary search intact. Do not begin real generation without the separate provider/category/budget choice.

## 5. Expansion to new sources

For each proposed adapter, first state the question that source helps answer and the exact categories Rohan permits. Inventory the real format only under a source-specific instruction. Make synthetic examples for ordinary, missing, malformed, duplicated and changed-version records. Detection uses structure; a filename or UI selection is not authority. The adapter yields versioned candidates; shared intake, import, policy, storage and retrieval keep their contracts.

Use at least one contrasting synthetic document or measurement against any shared-schema change. A new source must preserve existing IDs, corrections and deletions under reimport. If it introduces a truly new concept, use an additive versioned migration. Do not force a document, snapshot or interval into a message or Instagram action. State which original fields were retained and what future recomputation would be impossible after source removal.

## 6. Storage and cost discipline

PostgreSQL is the authoritative vault for approved original text, structured records, evidence, provenance, permissions, corrections, job state and derived metadata. Selected media bytes, if any, are private files with database references. Embeddings and generated interpretations are rebuildable and removable. Do not keep duplicate copies of source text merely to make each feature independent; use evidence IDs and versioned views.

Measure actual input size, retained-text size, optional media size, vector/index size, peak temporary disk, backup size, import throughput, search latency and restore time on the intended machine. A vector payload estimate alone excludes row/index overhead and the space needed for old and new generations during a rebuild. Keep budget and resource reports tied to a declared dataset and hardware profile. If a feature's usefulness is low or maintenance exceeds its value, defer its enrichment while keeping the evidence foundation.

## 7. Reviewable handoff to OpenCode

For each completed slice, OpenCode records changed paths; source/policy/schema versions; one normal and one adverse synthetic check; exact commands/results; migration and recovery effect; and user-visible states. Codex compares those claims with the delivered files and the feature contract, then records corrections when evidence warrants. Rohan reviews product usefulness and personal-data decisions. A handoff marked ready for review is not a release acceptance.

Before a release, require the [SDLC gates](SDLC_PLAYBOOK.md): isolated PostgreSQL migration, real worker transactions, import reconciliation, inbox independence, privacy enforcement, isolated restore and current deletion protection, target-machine resource measurements, a second contrasting authorized source for R1a, and a useful end-to-end owner journey. Later semantic, graph and AI releases repeat those gates with their own adverse reference sets.

## 8. Choices still with Rohan

1. Which message/comment and third-party fields may remain in the real vault; which media bytes, if any, may be copied.
2. Whether normal Delete keeps a tiny suppression identifier or defaults to full erasure. Full erasure also requires affected backup cleanup and a warning that an old export could bring the item back.
3. Where independent recovery material lives, and whether deletion while that location is disconnected is shown as recovery protection pending.
4. Whether the app must work away from the primary computer, and the actual target device profile.
5. Whether optional cloud answers may receive selected excerpts, with which categories, provider and spending limit.
6. Which second real source and which first cross-source question matter most.

These choices do not block synthetic implementation of unrelated parts. The [decision log](DECISIONS.md) records confirmed decisions; proposal text here does not grant personal-data access or approve a release.
