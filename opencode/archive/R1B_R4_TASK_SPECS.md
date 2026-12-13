# Later-release task briefs: R1b through R4

**Owner:** Codex. **Prepared:** 3 December 2026. **Scope:** Packages 30–56 in [the whole-project backlog](TASK_BACKLOG.md). These are implementation briefs at the current evidence level, not approval to inspect new personal exports, run a cloud model, spend money or release a product. Read with the [master plan](../../Docs/PROJECT_MASTER_PLAN.md), [data and retention rules](../../Docs/DATA_AND_RETENTION.md), [SDLC playbook](../../Docs/SDLC_PLAYBOOK.md) and [reference code standard](../../Docs/REFERENCE_CODE_STANDARD.md). The [active work order](WORK_ORDER.md) and R1a tasks take priority.

Each package names a dependency, where work belongs, what to build and what evidence would establish completion. At readiness review, Codex must turn any source-specific or model-dependent assumptions into concrete fixtures, limits and acceptance examples. Split a package into smaller reviewed work orders if it crosses unrelated boundaries; keep its parent ID. Optional packages remain `planned`, `deferred` or `skipped by decision`, never falsely `accepted`.

## R1b — broader sources and useful retrieval

### 30. `R1B-SOURCE-001` — Add another verified source

**Depends on:** Accepted R1a release and permission for the named source. **Area:** one new source adapter, synthetic fixtures, shared intake/pipeline.

**Build:** Choose an available export based on a useful question, inspect a small authorized sample, map its actual fields and missing values, then implement detection, bounded preview, redacted diagnostics, typed candidates and idempotent reimport. Reuse source account, evidence, time, actor and policy contracts. Do not guess Google/Notion/ChatGPT schemas from a service name.

**Done when:** Synthetic normal/malformed/version/reimport cases reconcile; a permitted private comparison confirms field retention and attribution; existing records and corrections are unchanged; the source works with the same import UI and database. Additional chosen sources each get their own numbered child package rather than silently expanding this one.

### 31. `R1B-EXPORT-001` — Make the vault portable

**Depends on:** Backup, privacy and durable evidence. **Area:** storage/export service, versioned contract and operator UI/script.

**Build:** Export approved canonical records, evidence, provenance, relationship and review history in a documented format with schema/policy versions. Keep secrets, excluded/deleted fields, raw temporary uploads and source files out. State which source fields/media cannot be reconstructed because they were never retained.

**Done when:** An isolated round-trip preserves stable IDs, links, corrections, unknown dates and privacy state; a deleted item cannot reappear; an incompatible version fails with an actionable error rather than partial silent import. This is a knowledge export, not a byte-for-byte recreation of source archives.

### 32. `R1B-LEX-001` — Improve literal and text search

**Depends on:** Accepted first release and a reference-question set. **Area:** `retrieval/`, PostgreSQL query/index migrations and API status.

**Build:** Benchmark literal exact matching separately from optional PostgreSQL full-text matching, including Hindi/English/mixed text, captions, names and punctuation. Keep source/role/author/date/policy filtering before excerpts. Add only indexes justified by measured query plans and test a text-index rebuild after import/deletion.

**Done when:** Quoted phrases remain literal, full-text behavior is labeled, false matches and missed cases are recorded, p50/p95/resource results are repeatable, and no excluded or third-party item leaks into an owner-only query.

### 33. `R1B-SEM-001` — Index approved evidence locally

**Depends on:** 32 and privacy controls. **Area:** `retrieval/`, one worker job, optional pgvector table and model manifest.

**Build:** Split only retained approved text into sentence/message-aware chunks with offsets and evidence IDs. Pin model/tokenizer/chunker revisions; create a separate embedding set on model change; schedule bounded CPU batches and resumable checkpoints. Keep exact search available if model files or vectors are missing.

**Done when:** A chunk reopens its exact source span, repeated records are not counted as extra events, exclusion/deletion removes affected chunks/vectors, and interrupted rebuild can resume or roll back without a mixed active set. Record actual disk/memory/index cost.

### 34. `R1B-SEM-002` — Rank text and semantic candidates

**Depends on:** 33. **Area:** retrieval fusion, result contract and search UI status.

**Build:** Run bounded lexical and vector candidate queries, apply permission/time/source filters, deduplicate evidence, and combine rankings with a versioned method. Keep result text directly linked to retained evidence and expose whether semantic search ran or fell back.

**Done when:** The reference set reports top-k recall, false positives, p95 latency and resource use on declared hardware; low-match queries say so; an unavailable model yields usable lexical results; filtered approximate vector queries never show ineligible items.

### 35. `R1B-RESURFACE-001` — Show older eligible records

**Depends on:** R1a release and privacy controls. **Area:** deterministic selection, presentation state and web cards.

**Build:** Choose older permitted records not recently shown *in this app*, with a bounded frequency and source/date coverage. Provide hide and snooze separately from exclude/delete. A card explains its source, date precision and why it appeared; feedback affects future selection without changing source evidence.

**Done when:** Synthetic selection handles no dates, sparse history, repeated evidence and user feedback; hidden/snoozed items behave predictably; excluded/deleted items vanish; UI never claims that a person had forgotten a memory.

### 36. `R1B-INTEREST-001` — Count reviewable topic recurrence

**Depends on:** R1a descriptive insight; additional source if selected. **Area:** corpus analysis, method manifest and label review.

**Build:** Define a narrow topic-label method over a declared eligible corpus, with source, role, date window, coverage, denominator and exclusions. Keep creator/shared content separate from owner-authored interests; labels can be confirmed, renamed or rejected. Compute counts over the full eligible set, not search top hits.

**Done when:** Reference examples explain why each label applies, counts and missing periods are checkable, a policy/source change triggers recomputation, and cards do not turn an Instagram save into proof of a personal belief.

### 37. `R1B-INSIGHT-001` — Present evidence-backed insight cards

**Depends on:** 36. **Area:** derived insight storage/API and accessible web cards.

**Build:** Store each card's metric result, method/policy/source versions, eligible count, coverage, examples and review state. Separate measured observation from interpretation. Let Rohan open supporting evidence and reject or correct an interpretation; invalidate a card when its inputs change.

**Done when:** Synthetic cards cover supported, sparse, contradicted and stale cases; a deleted input suppresses the card; no summary claims more than its declared source/time coverage supports.

### 38. `R1B-AI-001` — Optional provider and spending boundary

**Depends on:** Privacy and backup controls; real calls require Rohan's provider, category and budget choice. **Area:** `intelligence/` provider adapter, settings, policy and usage record.

**Build:** Keep cloud generation disabled by default. For each proposed request, preview exact permitted excerpts/categories, enforce a bounded context and conservative per-request/monthly budget, and record model/prompt revision plus redacted usage. Store keys outside Git; block entire-archive and background bulk dispatch. A fake provider can support synthetic development before any real enablement.

**Done when:** No request can leave the machine without explicit enablement and allowed scope; budget/unknown-price/expired-session/provider-error cases fail safely; exact local search still works. Recheck provider retention terms at enablement time.

### 39. `R1B-AI-002` — Optional cited answers

**Depends on:** 38 and evaluated eligible retrieval (34 or a measured lexical path). **Area:** bounded answer pipeline, citation validator and chat UI.

**Build:** Feed only permitted, dated evidence and deterministic metric functions into the provider. Require structured answer claims with citation IDs; verify each ID exists, is allowed, falls in the requested time scope, and actually supports the sentence. Store the answer as a derived, invalidatable claim; keep evidence visually distinct from generated text.

**Done when:** Reference questions include answerable, conflicting, missing-data and unsupported cases; unsupported answers admit limits, citations reopen evidence, privacy changes invalidate cached claims, and model output cannot execute SQL, shell or arbitrary tools. User can leave the provider disabled.

### 40. `R1B-QA-001` — Review and release R1b

**Depends on:** Applicable packages 30–37; 38–39 only if enabled. **Area:** acceptance report, release manifest and recovery drill.

**Build:** Exercise new-source import/reimport, portable export, exact/hybrid retrieval, resurfacing, interests and insight review with synthetic plus permitted annotated reference cases. Repeat privacy/deletion, backup/restore, accessibility and resource gates. If generated chat is off, state that clearly in the UI and release notes.

**Done when:** Measured benefit and remaining limits are visible to Rohan, an isolated restore is sound, no privacy regression remains, and he accepts a concrete local release. A passing model demo alone is insufficient.

## R2 — graph, patterns and belief review

### 41. `R2-GRAPH-001` — Store supported relationships

**Depends on:** Accepted R1b. **Area:** domain contracts, PostgreSQL migration, storage and dependency rules.

**Build:** Define typed entity/relationship/assertion records with source evidence IDs, link method/version, time validity, confidence description and `candidate/confirmed/rejected` state. Keep imported source statements separate from inferred connections. Define duplicate and independent-source rules before linking accounts, people or topics.

**Done when:** Migration/restore retains old evidence and corrections; foreign keys prevent orphan edges; one copied statement is not counted as several independent supports; deletion/exclusion invalidates dependent edges.

### 42. `R2-GRAPH-002` — Review suggested connections

**Depends on:** 41. **Area:** deterministic candidate-link job, review API and audit history.

**Build:** Suggest links only with a stated match rule and source evidence. Surface ambiguous names, aliases and conflicting clues for confirmation/rejection; maintain correction history. Keep review decisions idempotent across reimport and recalculate affected neighborhoods when evidence changes.

**Done when:** A same-name/different-person synthetic case never auto-merges, a reviewed link survives reimport, and deletion or alias correction withdraws unsupported connections without rewriting original evidence.

### 43. `R2-GRAPH-003` — Browse a bounded graph

**Depends on:** 42. **Area:** graph query/API and accessible web view.

**Build:** Fetch a small typed neighborhood with explicit depth/result limits, edge labels, evidence counts, date/policy context and review status. Open original supporting evidence in the existing drawer. Provide list/table access for keyboard and screen readers; graph layout is presentation only.

**Done when:** Dense/cyclic synthetic graphs do not hang the browser or expose extra records, uncertain and rejected edges are visually distinguishable, and a user can inspect why a shown connection exists.

### 44. `R2-PATTERN-001` — Calculate bounded behavioral patterns

**Depends on:** Accepted R1b and source-specific coverage definitions. **Area:** deterministic analysis and method manifest.

**Build:** Implement only supported frequency/duration measures for a chosen source and window. Record units, denominator, observed days, missing periods and overlap rules. Refuse to derive watch duration from a watch event or sum overlapping usage snapshots. Use source evidence examples to explain, not to calculate, the aggregate.

**Done when:** Synthetic overlap, missing-period, duplicate-event and timezone cases produce checkable totals; p95 query/resource results fit the target machine; the UI distinguishes observation from cause or diagnosis.

### 45. `R2-BELIEF-001` — Compare dated owner statements carefully

**Depends on:** Alias review and graph support. **Area:** attributed statement selection, comparison contract and review UI.

**Build:** Select only dated confirmed Rohan-authored statements about a reviewable topic; retain quote context, modality, negation and retraction. Compare earlier and later supported statements while presenting alternative readings, conflicting cases and unknown current status. A generated or copied quote is not an independent statement.

**Done when:** Synthetic other-speaker, copied text, joke/conditional statement, negation and changed-view examples are handled without an unsupported belief-change claim. Every comparison opens its original dated evidence.

### 46. `R2-INSIGHT-001` — Add richer reviewable interpretations

**Depends on:** 44–45, with graph evidence where useful. **Area:** derived insight job, dependency ledger and card API/UI.

**Build:** Combine deterministic measures and reviewed relationships into candidate insight cards with eligible-corpus query, policy/method/model revisions, supporting and counterevidence, and human review state. Require a limitation when source coverage or attribution is weak. Never count only retrieved top hits as a population.

**Done when:** Changing an alias, deleting input or importing a missing period invalidates the affected card; unsupported causal/diagnostic interpretations are suppressed; measured observation and optional narrative are shown separately.

### 47. `R2-QA-001` — Review and release R2

**Depends on:** 41–46 accepted. **Area:** acceptance set, migration and release report.

**Build:** Test graph identity/edge review, bounded navigation, pattern calculations and belief comparisons against synthetic and authorized annotated examples. Re-run privacy, backup/restore, performance and accessibility checks after new tables and views. Review Rohan's actual usefulness questions.

**Done when:** False-merge, false-belief and stale-insight cases are measured and acceptable; all derived content remains evidence-linked and recoverable; Rohan accepts the release with recorded limits.

## R3 — goals and decisions

### 48. `R3-GOAL-001` — Model candidate goals

**Depends on:** Accepted R2, attributed owner statements. **Area:** domain/storage migration and candidate extraction.

**Build:** Represent an expressed intention, a suggested goal, user confirmation, status, due-date precision and outcome evidence as different fields/states. Extract candidates only from owner-confirmed evidence, using a versioned method and explicit uncertainty. Do not equate an old plan, a wish, or another speaker's suggestion with a current commitment.

**Done when:** Synthetic wish/plan/negation/abandoned/completed examples preserve original context; absent outcome evidence remains unknown; privacy/correction changes invalidate a candidate without altering source text.

### 49. `R3-GOAL-002` — Review and update goals in the UI

**Depends on:** 48. **Area:** versioned goal API and accessible web route.

**Build:** Let Rohan confirm, reject, amend or mark a goal's status with a dated user action. Show the source statements separately from the current user decision and any later outcome evidence. Keep missing due dates and unknown completion visible.

**Done when:** A correction survives reimport, conflicting old/new statements remain inspectable, deletion removes unsupported candidates, and loading/empty/error/keyboard states work.

### 50. `R3-DECISION-001` — Model decisions and reasons

**Depends on:** Accepted R2 and typed evidence links. **Area:** domain/storage migration and candidate relation rules.

**Build:** Store a decision candidate, options available then, contemporaneous reasons, later reflections and outcomes as separate dated evidence classes. Preserve speaker, modality and unknown time; use user review for ambiguous links. A later explanation must not be rewritten as a reason known before the choice.

**Done when:** Synthetic hindsight, alternative, undecided and other-speaker cases stay separate; all links have evidence and versioned rule/review status; reimport/privacy changes do not resurrect rejected or deleted interpretations.

### 51. `R3-DECISION-002` — Build a decision review journey

**Depends on:** 50. **Area:** decision API, chronological UI and evidence drawer.

**Build:** Show the choice with dated context, options, known-at-the-time reasons, later reflection and outcome in separate sections. Permit confirmation/correction, open each source item, and show unavailable or uncertain evidence. Avoid automated causal claims.

**Done when:** A synthetic user can trace and correct a decision without losing the original record; an unknown outcome is not displayed as success/failure; responsive, keyboard and empty/error states pass acceptance.

### 52. `R3-QA-001` — Review and release R3

**Depends on:** 48–51 accepted. **Area:** annotated quality set, privacy regression and release manifest.

**Build:** Compare goal/decision candidates with an annotated sample and record false positives, missing evidence, attribution errors and user correction behavior. Rehearse schema upgrade, isolated restore and deletion/correction invalidation. Ask Rohan whether the screens help with actual review questions.

**Done when:** Candidate and UI quality is demonstrated rather than inferred from a passing test suite, no privacy or recovery regression remains, and Rohan accepts the release limitations.

## R4 — optional historical-response experiment

R4 is not a faithful replica of Rohan and is not required to call R1–R3 useful. It remains disabled unless Rohan explicitly chooses the experiment and a permissible provider/cost scope. A pretrained model may know later-world facts; the evidence cutoff limits supplied personal evidence, not all of the model's background knowledge.

### 53. `R4-SNAPSHOT-001` — Freeze an allowed historical evidence view

**Depends on:** Accepted R3 and privacy controls. **Area:** snapshot manifest, retrieval and invalidation job.

**Build:** Select only currently permitted evidence with supported time at or before a chosen cutoff; record source coverage, unknown-time exclusions, parser/policy/model revisions and stable evidence IDs. A snapshot is a revocable derived view, not a second independent store of truth.

**Done when:** Post-cutoff and unknown-time evidence cannot silently enter the snapshot; deleting or correcting an input revokes affected snapshots; restored backups recheck current policy before use.

### 54. `R4-TWIN-001` — Generate bounded hypothetical responses

**Depends on:** 53, an evaluated generation adapter and Rohan's enablement choice. **Area:** intelligence adapter, time-scoped retrieval and claim validation.

**Build:** Feed only approved snapshot evidence within a fixed token/cost limit, request a hypothetical response with citations, and validate citation permission, time scope and sentence support. Keep unsupported current-world or personal claims uncertain. Disallow identity impersonation, external actions and model-generated SQL/shell/tool execution.

**Done when:** Adversarial examples for post-cutoff leakage, false citation, sparse evidence and provider failure yield bounded, honestly labeled results or refusal/uncertainty; local search remains available when this feature is disabled.

### 55. `R4-TWIN-002` — Show the experiment transparently

**Depends on:** 54. **Area:** dedicated web route and evidence drawer.

**Build:** Show cutoff, eligible-source coverage, hypothetical label, cited records, uncertainty and disabled/unsupported states before and after a response. Let Rohan inspect each cited historical item and revoke/exclude data; do not style the answer as a live message from his identity.

**Done when:** An accessible synthetic journey makes the time and evidence limits obvious, a revoked citation invalidates the shown answer, and error/empty/limited-data states do not suggest the model knows more than the vault supports.

### 56. `R4-QA-001` — Decide whether the experiment may ship

**Depends on:** 53–55 accepted and Rohan's explicit decision. **Area:** quality/security/cost report, rollback and release gate.

**Build:** Run a dated adversarial/reference set for unsupported claims, citation support, later-knowledge leakage and missing source coverage. Check privacy, cost caps, model/provider failure, accessibility, backup/restore and complete disablement. Document how to revoke snapshots and cached answers.

**Done when:** Rohan sees concrete outputs and risks and makes an explicit release decision; the feature can be disabled without affecting the evidence vault or search. If the evidence is insufficient, keep it experimental or omit it.

## Owner and evidence gates across later packages

- Choose and authorize each actual additional source before its private sample is inspected; synthetic adapter scaffolding alone cannot prove compatibility.
- Decide cloud/local generation, permitted categories, request-preview behavior and spending before real provider calls. R1b release can omit tasks 38–39 with a recorded decision; R4 depends on an approved evaluated generation path.
- Confirm usefulness at each release gate. A feature that is technically possible but not valuable may be deferred without changing the canonical vault.
- Recheck actual versions, export layouts, performance and provider terms when the relevant package becomes ready; the architecture boundaries remain the baseline, while format mappings and lockfiles are versioned.
