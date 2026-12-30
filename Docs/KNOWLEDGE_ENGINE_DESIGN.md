# Knowledge Engine for littleInfinity

**Date:** 12 December 2026. **Status:** design proposal, not an implemented feature or approval to enable a provider. Prepared from project documentation, reported aggregate inventories and public research. No personal exports were uploaded, no advanced extractor was implemented, and no model/hardware benchmark was run for this proposal.

**Implementation update, 13 December:** the retained-document path, coarse account-epoch freshness, synthetic/manual derivative evidence/parent links and rejection primitives now have code and integration tests. Advanced extraction, consolidation, temporal claims, summaries and model backfills remain proposals. See [the implementation handoff](../opencode/archive/ARCHITECTURE_IMPLEMENTATION_HANDOFF_2026-12-13.md) for delivered components, delegated acceptance criteria and verification limits.

## 1. Recommendation and decision boundary

Build the Knowledge Engine as a set of modules inside the existing Python application. Reuse PostgreSQL, retained evidence, canonical records, the durable worker, retrieval, corrections and privacy services. Its responsibility is to maintain evidence-backed, versioned interpretations and descriptive measures as the eligible corpus changes. It does not replace the import pipeline or create a second source of original personal facts.

Start with classification metadata, explicit statements, conservative consolidation and invalidation. Ship one useful Notion/project knowledge view before adding broad belief inference, community graphs or an automatically generated personal profile. Search must remain useful when extraction is disabled or incomplete.

**Owner-requested extension, 30 December 2026:** The [Personal Life Chronicle and Self-Assessment History](LIFE_CHRONICLE_AND_SELF_ASSESSMENT.md) defines monthly, evidence-backed historical dossiers, emotional/context trends and dated assessment comparisons. A full month-by-month backfill is an owner-selected scope with measured costs, bounded jobs and privacy/evidence gates, not an automatic default. Reuse this engine's versioned claims, summaries, temporal support and dependency mechanisms; keep self-reports separate from interpretation and preserve unknown coverage.

### Existing decisions versus new recommendations

| Status | Requirement or proposal | Authority/consequence |
| --- | --- | --- |
| Existing confirmed direction | PostgreSQL; one modular application; source-neutral adapters and shared ingestion | [Decisions](DECISIONS.md), [architecture](ARCHITECTURE_AND_STACK.md). No new graph/vector server, broker or memory service is required. |
| Existing requirement | Retain approved original evidence, attribution, time precision and provenance independently of the inbox | [Retention](DATA_AND_RETENTION.md), [durable import contract](DURABLE_IMPORT_CONTRACT.md). Summaries and embeddings cannot substitute for that evidence. |
| Existing owner decision | Interpretations can be used without per-item confirmation; rejection must reconsider every dependent conclusion | Decision dated 9 December in [DECISIONS.md](DECISIONS.md). Publication still requires schema, evidence, permission and support checks; generated content remains labelled interpretation. |
| Existing boundaries | Cloud processing disabled until enabled for selected categories/budget; replaceable providers; local retrieval available | No provider upload, automatic fallback, personal fine-tuning or mandatory local LLM introduced here. |
| Existing product scope | Eleven capabilities; graph, interests, beliefs, goals and insights are views of shared evidence | [Product blueprint](PRODUCT_BLUEPRINT.md), legacy specification. Preserving contradictory evidence is normal evidence management, not the excluded standalone contradiction-detector product. |
| Existing owner preference | Small deletion records or full erasure when requested | Exact default/backup behavior remains open. Historical interpretation versions cannot retain content that the owner has erased. |
| New recommendation | Versioned claim ledger, evidence support links, scoped consolidation groups and processing registry | Specify below; additive schema proposal, not an applied migration. Reuse planned assertion/relationship/dependency tables rather than creating duplicate tables. |
| New recommendation | Bounded local classification and optional language extraction; shallow summaries built only when useful | Benchmarks and owner usefulness review determine expansion. No full-corpus LLM sweep by default. |

### Documentation fit and conflicts resolved for this proposal

The review covered the current `Docs/` design set and historical/review documents, the original DOCX specification, governing `opencode/archive/` instructions/work order/backlog, relevant feature briefs and recorded implementation handoffs. Primary inputs were the master plan, stack, data/retention, feature handoff, import contract, decision log, export plan, capture status, SDLC/recovery guidance and EGM findings. Supporting materials include the charter, preparation/discovery plans, product/approval/readiness/scaffold documents, research/reference standards and completion roadmap. Historical statuses are not treated as current execution evidence.

| Existing work | Knowledge Engine responsibility | Avoided duplication |
| --- | --- | --- |
| Source adapters / durable import | Consume committed canonical/evidence revisions and source-change notifications | No provider JSON parsing, archive extraction or second ingestion database here |
| Lexical/semantic retrieval | Index eligible knowledge revisions alongside evidence and resolve citations back to originals | Reuse chunking, embedding-set versioning, ranking and filters |
| `INSIGHT-001`, R1b interests/insights/AI | Classification, scoped measures, claim ledger and optional interpretation services | One measure definition and one correction/dependency mechanism |
| R2 graph/belief/pattern packages | Typed claim/entity/relationship projections and temporal views | Same PostgreSQL edges, not a separate graph truth store |
| R3 goals/decisions | Domain predicates and status transitions over dated support | No competing goal/decision memory subsystem |
| Privacy and backup | Shared mutation guard, dependency invalidation, erasure and restore enforcement | No Knowledge Engine-only deletion endpoint or backup repository |
| R4 hypothetical history | Later consumer of temporal snapshots | No autonomous impersonation or extra historical training pipeline |

The current canonical contract lacks general document/assertion persistence. Private SQLite captures are interim evidence preservation, not a completed PostgreSQL vault. Older documents saying all data access is pending predate the authorized capture runs; capture permission does not imply permission for cloud extraction. The latest worker handoff includes claim tokens, while PostgreSQL race proof remains unclaimed. This design depends on the import and worker gates, not on handoff status alone.

The [EGM review](Reviews/2026-12-06-EGM/consolidated_review_report.md) contracts remain applicable: L1 stable identity, L2 exact-input binding, L3 privacy/worker commit serialization, L4 restore/deletion durability; M1 corpus membership invalidation, M2 immutable embedding generations, M3 support validation without mandatory human confirmation, M4 versioned citation spans. This proposal specifies Knowledge Engine behavior against those contracts and does not declare the findings closed in code.

## 2. What the engine knows

Use distinct evidence classes rather than a single text field called memory:

1. **Source evidence:** what a source actually supplied, with revision, speaker, context and time precision.
2. **Recorded observation:** a validated event, measurement or source-declared state; deterministic normalization does not prove the source is truthful.
3. **Attributed statement:** what a particular speaker expressed, including negation, uncertainty, quotation and modality.
4. **Interpretation:** a generated or rule-derived hypothesis about preferences, interests, goals or meaning.
5. **Consolidated knowledge:** a versioned dossier that groups related statements/observations, their support, limitations and disagreements. It can contain several incompatible assertions.
6. **Summary:** a compressed navigation aid over specified dossier/evidence revisions. It is not independent support.

“Accumulate understanding” means adding/refining these inspectable records and their relationships. It does not mean that model weights permanently learn the person or that every past statement becomes a current personal attribute.

## 3. Architecture and module ownership

```mermaid
flowchart TD
    I[Committed import revisions] --> C[Durable change entries in PostgreSQL]
    C --> W[Existing worker and processing registry]
    W --> F[Eligibility and deterministic classification]
    F --> X[Optional language extraction]
    X --> V[Schema, attribution, span and support checks]
    F --> V
    V --> K[Versioned claims and consolidation groups]
    K --> S[Scoped metrics and optional summaries]
    K --> R[Existing retrieval and typed query services]
    S --> R
    E[Retained evidence] --> R
    U[Corrections, exclusion and erasure] --> G[Shared policy guard and dependency invalidation]
    G --> W
    G --> K
    G --> S
    G --> R
    R --> UI[Knowledge views and evidence drawer]
```

Proposed owning boundaries, created only when a slice implements them:

| Module | Owns |
| --- | --- |
| `domain/knowledge/` | Typed claims, predicates, modality/time/attribution rules, temporal transitions and correction precedence |
| `intelligence/classification/` | Classification policies and routing decisions, with explicit abstention |
| `intelligence/extraction/` | Bounded model/rule proposals and validation orchestration |
| `intelligence/consolidation/` | Candidate groups, equivalence proposals, supported dossier revisions |
| `intelligence/summaries/` | Scope manifests, optional hierarchical materialization and quality checks |
| `intelligence/providers/` | Replaceable embedding/generation capabilities, limits, usage and provider metadata; adapt current planned interfaces |
| `storage/` | Migrations, mappings and transactional repositories, including outbox and processing state |
| `jobs/` | Existing claims/leases/heartbeat/checkpoints and handlers; one heavy model task at a time |
| `privacy/` | Current eligibility, mutation guards, invalidation and deletion/restore enforcement |
| `retrieval/`, API and React | Permission-scoped query planning, evidence opening and user correction flows |

No model may submit SQL, shell commands or unrestricted tool calls. Exported instructions, quoted text and retrieved documents are untrusted data. Schema-constrained output may propose records only; domain services decide allowed mutations. Provider traces and prompt caches contain personal data and follow the same policy as evidence.

## 4. Information classification

Classification is multi-label and versioned; relevance depends on a purpose, not on a universal importance score.

| Dimension | Values/basis | Processing consequence |
| --- | --- | --- |
| Information type | Document, conversation, authored statement, task, event, measurement, saved content, generated content, technical log, unknown | Determines allowed extraction templates and meaningful denominator |
| Attribution | Source-declared owner/other/assistant, quoted/forwarded, mixed, unresolved | Only eligible attributable owner spans support owner statements; a Notion export alone does not prove all its text is owner-authored |
| Topic | Explicit tags/project links first; lexical rules and embedding candidates second; optional model labels | Store multiple topic assignments and unresolved labels; similarity is not entity identity |
| Time | Source occurrence/assertion/reference/measurement window, precision and timezone status | Controls historical grouping; unknown time is a visible category |
| Sensitivity/use permission | Existing source/category policy, including health/location/financial/third-party content | Hard gate before any model call; labels cannot broaden permission |
| Potential usefulness | Explicit goal/decision/preference language, active project association, repeated independent observations, owner pin, prior successful retrieval | Schedules work; never authorizes deletion or exclusion from ordinary search |
| Relevance | Query-specific, project-specific or selected analysis purpose | Stored with purpose/version, not presented as objective personal importance |
| Processing disposition | Eligible, context-only, deferred, excluded, unsupported, failed, no-candidate | Explains coverage and why information was not analyzed |

Start with an explainable priority tuple: owner pin → explicitly attributed commitment/decision/preference → active project/document → other eligible text. Within a tier, process oldest unprocessed units fairly and cap source monopolization. Boilerplate, repeated copies and logs get cheap deterministic treatment first. Rare/short/old notes remain searchable and can be manually promoted. Learn priorities only after owner feedback supplies an evaluation set; do not silently suppress unfamiliar topics.

Embeddings suggest related topic candidates; they do not extract beliefs. Classification records include method/version, label, basis span/rule, scope, reviewed state and optional model score. Raw model confidence is not a calibrated probability. “No candidate” is a valid processing outcome, distinct from failure or not-yet-processed.

## 5. Extraction contract

Choose a bounded evidence episode: a note section, one source task, or a small conversation window with exact speaker and branch boundaries. Reuse retrieval chunks for locating content but do not make each overlap chunk an independent assertion. Context can include other speakers to interpret an owner sentence; supporting spans must identify the actual speaker. A model must not infer that an answer written by an assistant was adopted by the owner.

Each proposal carries: candidate ID; kind; subject reference; predicate; typed object/value; exact evidence revision IDs and original spans; author/actor; epistemic origin; modality; polarity; stated reference time and valid-time precision; language; uncertainty/reason; proposed entity links; extraction recipe and run. Missing subject/time/identity stays unknown. Keep an interpretable display sentence, but structured values and evidence drive queries.

| Kind | Eligible extraction | Required limit |
| --- | --- | --- |
| Preference | “I prefer tea at work” → expressed preference, context=work | Not “always prefers tea”; purchase/watch/save alone does not prove preference |
| Belief | Explicit owner position with modality and date | Questions, quotations, sarcasm, conditionals and hypotheticals require context or abstention |
| Goal | Stated intention/commitment; source task with original state | Wish differs from commitment; no outcome remains unknown, not failed |
| Interest | Stated interest or recurrence observation under a declared corpus | Repeated searches for another person can be counterevidence; engagement is not endorsement |
| Decision | Choice, contemporaneous alternatives/reasons when explicit | Later reflection remains later; no invented motivation or outcome |
| Event | Source-declared occurrence or dated self-report | A planned calendar event does not prove attendance; self-report is labelled as such |
| Entity | Mention plus source identifier/context; resolved link only with sufficient evidence | Names alone do not merge people, projects or organizations |
| Relationship | Explicit link or clearly labelled proposed inference | Preserve direction, predicate, role, time and evidence; no clinical/causal profiling |

Validation has separate stages: schema/types; evidence IDs and exact span resolution; current permissions/branch/attribution; deterministic time/unit checks; semantic support assessment; publication rules. A correct citation pointer alone does not prove entailment. For the pilot, restrict extraction to explicit statements and evaluate support using an independent human reference set. A second model assessor can be an experiment, not proof. Unsafe/unsupported output is withheld with a safe diagnostic; supported generated candidates can be usable immediately, labelled as interpretations without awaiting individual approval.

An illustrative output for fictional evidence “I might learn watercolor next year” is `kind=goal`, `modality=tentative`, `status=proposed`, with original time and unresolved relative date if reference time is unknown. It must not become an active confirmed goal or completed event.

## 6. Consolidation without erasing disagreement

Consolidate in stages:

1. Deduplicate processing work by evidence revision and recipe. Deduplicate copied content for support accounting without deleting genuine repeated events.
2. Resolve explicit source/entity IDs and owner-provided mappings. Keep unresolved mentions distinct.
3. Retrieve bounded related claims by subject, predicate family, topic, time/context and lexical/vector similarity. This is candidate generation, not equivalence proof.
4. Compare attribution, polarity, modality, units, context, temporal scope and provenance. Deterministic exact equivalents can share a consolidation group. Language-based equivalence remains a versioned proposal.
5. Add compatible supports; retain contradictory, alternative and historical claims with typed relations. Publish a new group revision and invalidate affected summaries.

A consolidated record is a dossier: subject/topic/project, supported assertions, counterevidence, unknowns, temporal span, eligible/analyzed counts and cited origin groups. Its textual synopsis is a derivative. Do not replace several source statements with a single opaque “fact.” A claim can belong to several topic/project dossiers without copying its evidence.

Copies across Notion/ChatGPT/mail are not independent witnesses. Track known origin/copy relationships, with unresolved independence explicitly reported. Ten copied excerpts count as one known origin group for corroboration, while ten distinct activity events remain ten events when measuring activity. Multiple model runs and summaries never add corroboration.

**Fictional temporal example:** January says “I prefer working late”; April says “I now prefer mornings.” Keep both dated statements and propose a change relation if attribution/context fit. A newly imported December statement must not override April merely because it was imported last. If April refers only to weekends, the scope may differ; preserve both without forcing a global contradiction. If no date is supported, current preference remains uncertain. Negative evidence and rejected personal-interest attribution must be considered during consolidation.

Relations include `supports`, `contradicts_in_context`, `refines`, `supersedes_for_scope`, `possible_same_entity`, `copy_of`, `about` and `part_of_project`. The engine does not expose a separate contradiction-scanning product. It preserves conflicts encountered during ordinary extraction/consolidation.

## 7. Temporal evolution and versioning

Store both **valid time** (when the source says a statement/state applies) and **system time** (when a revision entered or left the active interpretation). Also retain source assertion time, import time and processing time. Keep date-only/interval/unknown precision and uncertainty; do not fabricate midnight UTC or use file modification time as an occurrence.

Claim content revisions are immutable under ordinary editing, while eligibility/current pointers and review status can change transactionally. Erasure overrides historical retention. A new interpretation revises the system's understanding; it does not change what the source said. Corrected attribution can withdraw an owner's belief claim while leaving an allowed source quotation available in its actual role.

Status dimensions are separate:

- Review: unreviewed, owner-accepted, owner-corrected, owner-rejected.
- Eligibility: usable, stale, withheld, excluded, erased.
- Domain status: goal proposed/active/paused/completed/abandoned/unknown, for example.
- Temporal assertion: historical, explicitly current-at-source-time, applicability uncertain.

Recency may influence ranking; silence does not prove a preference ended or a goal failed. A current-profile summary should say “last expressed in April” where warranted. Owner corrections outrank extraction, apply to a declared scope, and survive model upgrades and repeat imports. Acceptance is not proof that every future paraphrase is valid.

Queries support both “what statements apply to period T?” and “what did the system believe as of processing date S?” Historical retrieval always obeys today's privacy/rejection policy; an as-of query cannot resurrect erased material.

## 8. Proposed PostgreSQL model

These are logical responsibilities and migration requirements, not a command to add all tables immediately. Reuse the import contract's identity/evidence revisions, existing/planned entity/assertion/review/dependency tables and jobs. The `ke_` names below identify proposed shapes where no adequate mapping exists; choose one authoritative mapping per responsibility during schema implementation.

All IDs are opaque UUIDs unless a deterministic processing key is specified. Personal payloads remain in private storage, not logs. Store deterministic method revisions alongside model/tokenizer/weights/prompt/schema versions. A source record is not owned by a model run.

| Responsibility / proposed shape | Principal fields, keys and relationships |
| --- | --- |
| `ke_recipe` | ID; stage; implementation/prompt/schema/taxonomy/model/tokenizer revisions; parameters digest; immutable manifest; provider capability ID. Unique recipe fingerprint. No API secrets. |
| `ke_run` | ID; recipe; allowed scope/policy epoch; input-manifest digest; corpus revision; job ID; timestamps/state; tokens/time/cost/error codes. Existing jobs own leases; this row owns processing provenance. |
| `ke_unit_state` | Unit/evidence revision + stage + recipe fingerprint + relevant context digest + policy-scope digest unique; state; last successful artifact; attempts/outcome; originating run. Explicit no-candidate/blocked/excluded outcomes. |
| `ke_classification` | Evidence/unit revision FK; dimension/label; method/run; reason/span; purpose; taxonomy version; review/eligibility. Unique assignment fingerprint. Sensitive labels are themselves protected personal data. |
| Entity and mention mappings | Reuse canonical entities. Mention has evidence revision/span, source identity, candidate/resolved entity FK, resolution basis/version and review state. Unique mention location/recipe; no unique display-name constraint. |
| `ke_claim` | Stable claim ID; type, subject entity/unknown subject reference, owning policy scope, current revision FK. Origin/copy group is separate from claim identity. |
| `ke_claim_revision` | Claim FK; revision number; typed predicate/object/value; display text; epistemic origin, author, modality/polarity; valid-time interval/precision; assertion time; system-time interval; recipe/run; review/eligibility. Unique claim + revision; current pointer must target same claim. |
| `ke_support` | Claim revision FK → evidence revision FK with exact locator (offset unit, transform revision, start/end or structured field pointer); support role=positive/counter/context; provenance-origin group; attribution basis. Unique complete link identity. Context is not counted as positive support. |
| `ke_relation` | From/to claim or entity via validated typed endpoints; predicate; valid interval/precision; evidence/claim support references; resolution/review state; recipe/run. Reuse planned graph relationship tables; never expose dangling or unvalidated polymorphic endpoints. |
| `ke_group` / `ke_group_member` | Dossier key: type + subject/topic/project scope + context; revision, member claim-revision IDs with roles and origin group; scope manifest; published pointer. A multi-membership join avoids cloned claims. |
| `ke_scope_revision` | Canonical source/category/time/author selection; taxonomy/method; membership revision; eligible/analyzed/excluded/unknown counts; corpus revision. Includes all eligible inputs, not just supporting examples. |
| `ke_summary_revision` | Scope/group FK; summary level; text or structured synopsis; recipe/run; input digest; coverage; validity state; current pointer. Reuse insight artifact registry if available. Sentence-support links use the same support/dependency mechanisms. |
| Dependency registry | Typed artifact registry IDs for evidence/claims/groups/metrics/summaries/answers; parent revision → child revision plus dependency role; unique edge; reverse index. Membership-scope dependencies are explicit, not just positive-support dependencies. Reject cycles in derivation dependencies; graph relationships may contain cycles. |
| Change entries / dirty scopes | Transactional outbox from imports/corrections/policy changes; event ID, affected object/scope revision, change kind; unique consumed event+consumer; coalesced dirty key. Reuse import outbox; no external broker. |
| Review/correction ledger | Reuse owner correction service; target/scope, action, corrected value or reason, revision/time, suppression scope. Full erasure purges personal payloads here too. |

**Constraints and indexes:** non-null account namespace from import identity; FKs for all evidence/revision references; `start <= end` where intervals are known; one current published revision per object/scope/recipe; unique candidate key `(evidence_revision, recipe, locator, assertion_ordinal)`; unique work key including context and policy digest; indexes on reverse dependencies, `(subject,predicate)`, topic/project membership, valid time, eligible current status and dirty queue. Canonical values are typed; JSONB only for validated predicate-specific/source-specific extensions. Reuse PostgreSQL text/vector indexes, including immutable embedding-set IDs; same-dimensional models are not interchangeable.

Reprocessing the same key is idempotent; a new recipe creates a replacement generation without overwriting an accepted correction. For broad model upgrades, publish a tested generation atomically per scope and reclaim old derivatives after the retention gate. Support copies of identical evidence bytes through references rather than one text copy per claim. Store only bounded metadata for failed runs, not full model prompts/responses indefinitely.

### Minimal schema subset

For the first phase, implement recipe/run/unit-state, classification, claim/revision/support, owner review and the shared dependency/outbox mechanisms. Reuse canonical entities and defer semantic relations, hierarchy and independent group tables until the first use case needs them. A simple dossier can initially be a scoped query over claims; add materialized group revisions when measured query cost warrants them. This keeps the proposal's full model from becoming premature infrastructure.

## 9. Incremental processing and freshness

The durable import transaction writes its new/changed evidence revisions and change entries together. Processing must not depend on a best-effort notification after commit. A polling worker consumes the outbox and can recover missing scheduling from unit-state reconciliation.

1. Apply current category/author/use policy and classify the changed unit. Unchanged evidence plus identical context/recipe/policy requires no repeated extraction.
2. Construct context by exact neighboring message/branch or document-section revisions. Store those context dependencies; an edit to a preceding message can invalidate extraction from an unchanged following sentence.
3. Extract bounded candidates and validate them. Persist candidates, dependencies, outcomes and checkpoint under the job attempt/privacy guard.
4. Mark impacted subject/predicate/topic/project/time scopes dirty. If classification is uncertain or a new topic may be relevant, conservatively invalidate the broader containing scope. Mark broad profile/overview scope dirty without regenerating it immediately.
5. Coalesce repeated invalidations. Recompute changed scopes and their affected parents, not the full corpus. Rebuild measures from complete indexed eligible membership, not top-k examples. Run occasional cheap reconciliation of manifests/counters; a scheduled full LLM sweep is unnecessary.

Exact content/context/recipe hashes deduplicate expensive calls within a compatible permission scope. Do not share cloud prompt caches across disallowed scopes. Negative outcomes expire on context/taxonomy/model changes; no-candidate is not a permanent assertion that a document is useless.

**New evidence without an existing edge:** a new counterexample or denominator member has no reverse dependency to an old insight. Therefore each insight/group/summary also subscribes to an explicit scope/membership revision. Imports bump those revisions before the artifact can be read as fresh. A small MVP may use one coarse corpus epoch that marks more artifacts stale; later per-source/topic/time epochs reduce unnecessary refreshes. If relevant classification is not yet available, freshness remains pending rather than returning a falsely complete current summary.

**Commit race:** compute outside the transaction, then acquire the shared policy/scope guard, validate live claim token/lease, cancellation, input revision set and scope epoch. Commit artifact + dependency edges + checkpoint + outbox consumption together. If a correction, new import or deletion changed the epoch, discard the stale proposal and retry the affected unit. Use the import contract's stable lock order. At-least-once execution is expected and unique keys prevent duplicate effects.

Deletion/rejection freshness is strict: hide affected results immediately in their transaction. For ordinary new evidence, old snapshots may be shown only as explicitly dated snapshots; “current” responses require epoch equality. At read time check current policy, artifact state and scope epoch even if asynchronous cleanup has not traversed every descendant. In the MVP, a global epoch permits conservative fail-closed suppression until reconciliation. The UI explains pending processing and still offers permitted original evidence search.

## 10. Hierarchical summaries

Evaluate a shallow, overlapping set of materialized views rather than a rigid tree. A project may span topics and years; one claim may contribute to several views.

| Level | Value | Recommendation |
| --- | --- | --- |
| Evidence episode | Local context and source precision | Always retain original context references; optional synopsis only for long episodes |
| Entity/project dossier | Repeated questions about a project/person; explicit decisions, open goals and changes | First summary experiment, bounded selected scope |
| Topic dossier | Recurrence, related projects and conflicting positions | After topic assignment/coverage evaluation |
| Time-period review | “What changed this month?” across permitted sources | Requires time precision and source-coverage badges; unknown dates stay separate |
| Personal overview | Compact context for broad questions | On demand or manually refreshed; no silent permanent personality profile |

A summary records exact input revisions, scope membership, method, generation time, claims/counterclaims, unknowns and sentence-level support references. Parent summaries retain transitive links to original evidence; using a child summary is a compression step, not a new witness. Prefer structured claim lists plus short prose. Drill-down must remain possible even when prose omits a detail. If contradictions or sensitive context cannot fit the budget, omit the conclusion and show the limitation instead of smoothing disagreement away.

Derived permissions cannot be broader than their inputs. A summary produced from several categories cannot be reused under a filter that excludes one of them by merely hiding its citations. Recompute from the permitted subset or withhold the summary. The same rule applies to counts, dossier titles, inferred labels, vectors and cached answers, which can disclose excluded context even without quotations. Scope/purpose/policy digests are part of every cache key; recheck permissions when opening an artifact and before returning tool output.

Rebuild from the affected source/claim set, not an endless “old summary + new sentence” loop that accumulates drift. Debounce to end-of-import/batch or first query. MVP depth at most two summary levels, configurable output limits and scope count caps. Large taxonomy/community recalculation is a manual budgeted job.

Cost benefit is conditional: if one summary costs B build tokens, M refresh tokens and saves D tokens per repeated question, it breaks even only after `Q*D > B+M` under comparable input/output pricing and validation overhead. Fictional example: 12k build input + 1k output, 4k refresh input + 500 output, and 3k fewer input tokens per answer does not automatically mean cheapness; use separate input/output prices. Measure end-to-end bill and evidence-support quality against ordinary RAG. Retire unused summaries; preserve original evidence and owner corrections.

## 11. Processing choices and research comparison

Research checked 12 December 2026. Primary sources describe the authors' systems, not demonstrated performance on this personal corpus. No external benchmark score is treated as a quality guarantee. Paper algorithms can differ from current software; pin a revision/license before any adoption.

| Approach | Useful idea | Fit and limitation | Proposed use |
| --- | --- | --- | --- |
| Ordinary hybrid RAG | Retrieve source chunks then answer with citations | Lowest preprocessing; weak at maintaining explicit evolving beliefs or complete counts | Baseline and permanent evidence fallback |
| RAPTOR [R1] | Recursive chunk clustering and summaries for retrieval at several abstraction levels | Extra generation and summary errors; study concerns document QA, not erasure/identity/change guarantees | Borrow shallow summaries; defer learned recursive tree construction |
| Microsoft GraphRAG [R2] | Entity/relationship extraction, communities, multi-level reports for broader questions | More indexing work/artifacts; community summaries can obscure exact support and change scope | Compare later on corpus-wide topic questions; no wholesale pipeline adoption |
| Zep/Graphiti [R3] | Episodes, semantic relationships, valid/system time and incremental graph updates | Entity resolution and automatic temporal invalidation can be wrong; graph backend/runtime integration adds maintenance | Borrow temporal/support model; implement typed relational edges in PostgreSQL |
| Mem0 paper [R4] | Extract candidate memories, compare with related memories, propose updates | Replacing/deleting conflicting memories by model decision is unsuitable for preserving contradictory original evidence | Borrow candidate/update separation; validate changes and preserve history rather than model-directed erasure |
| MemGPT [R5] | Manage small working context against larger persistent memory | Context management does not itself solve evidence truth, consent or corpus coverage | Bounded context assembly only; no autonomous memory mutation loop |
| Explicit statements + SQL dossiers | Traceable, cheap, incremental, easy to inspect | Misses implicit relationships and paraphrases | Recommended minimum; evaluate broader inference later |

GraphRAG documentation now includes update methods; it is incorrect to claim it has no incremental indexing. That feature alone does not establish our required deletion, scope-epoch or contradiction-preservation contracts. Graphiti's graph ecosystem is a reference, not a reason to introduce a new database. See the primary [GraphRAG CLI](https://microsoft.github.io/graphrag/cli/) and [Graphiti repository](https://github.com/getzep/graphiti).

### Execution strategy

| Technique | Good at | Cost/quality limit | Routing |
| --- | --- | --- | --- |
| Deterministic code/SQL | IDs, dates with precision, units, source roles, exact duplicates, counts, status rules and explicit labels | Does not reliably interpret all natural language | Always first; no LLM for arithmetic or policy |
| Local embeddings | Related wording and consolidation candidate search | Similarity is not entailment, belief, identity or calibrated confidence | Existing multilingual-E5 candidate, shared retrieval model; evaluate mixed language |
| Local small LLM | Explicit candidate statements and short scoped summaries without external upload | Hardware throughput, multilingual/negation and schema reliability unmeasured | Optional benchmark; no mandatory always-loaded model |
| Cloud LLM | Potentially stronger extraction and broader synthesis | Cost, privacy, retention and external failure; a larger model still hallucinates | Disabled until owner enables scope/provider/budget; no automatic fallback |
| Background batches | Amortized context, controlled throughput and pause/resume | Relevance may change before commit; provider batch retention may differ | Local scheduled batches first; external batch API needs separate terms check |
| On-demand analysis | Spend on topics actually queried; little cold preprocessing | First-query latency; cannot claim full-corpus coverage from retrieved samples | Selected project/topic dossiers and expensive synthesis; persist only with dependencies |

The E5 model card documents 384-dimensional embeddings and a 512-token bound [R6]. Keep the existing approximately 450-token chunk policy and original span mapping; reuse the retrieval embedding generation rather than loading another copy. Longer extraction episodes use a separate model context budget and must not be silently truncated to the embedding window.

Only one heavy task runs on the initial worker. Prioritize deletion/correction invalidation, then interactive lexical retrieval/query embeddings, then new explicit statements, then optional summaries/backfill. Stop generation when free disk/memory/budget thresholds are reached; retained source search remains available. Downloads, licenses and model revisions are setup work, not evidence that a model fits the target device. Do not fine-tune on personal data: updateable records provide the required memory without weight-level deletion difficulties.

## 12. Retrieval, SQL, RAG and future MCP

Keep one typed query planner with permission-scoped source and knowledge repositories. Query mode is explicit or determined by a constrained router with a visible fallback, not arbitrary model SQL.

| Question | Primary path | Guard |
| --- | --- | --- |
| “Where did I write X?” | Lexical/semantic source evidence retrieval | Exact source citation; knowledge results are optional navigation |
| “What do we know about project X?” | Current dossier/claims plus hybrid evidence expansion | Scope freshness, conflicting statements, support and missing coverage |
| “How many saves or hours?” | Allowlisted parameterized SQL over validated events/measurements | Complete eligible denominator; units, overlaps and unknown periods |
| “How did this preference change?” | Temporal claim query plus dated source evidence | Valid time distinct from ingestion order; unknown current status allowed |
| “What themes recur across years?” | Corpus analysis over scoped classifications and deterministic measures | Analyzed/eligible counts; top-k retrieval supplies examples only |
| Unsupported or unavailable scope | Evidence search plus explicit limitation/abstention | Never fill missing personal history from model knowledge |

Fuse evidence/claim candidates with per-type ranking and origin deduplication; don't let a concise generated summary outrank exact evidence solely because its wording matches the question. Expand knowledge results back to original evidence, apply current policy and context/time filters, and reserve context tokens for counterevidence. Counts come from SQL outputs, not a model recounting retrieved excerpts. Final answers carry claim IDs, evidence spans, snapshot/scope revision, analysis coverage and current/generated/source labels.

Ordinary RAG and consolidated knowledge are complementary retrieval surfaces. A summary may save context for broad questions; a precise quotation still reads original text. Newly imported unprocessed evidence can be retrieved directly and marked not-yet-included in a dossier. Answers/caches depend on both selected supports and retrieval/corpus scope so later contradiction or rejection invalidates them.

Future MCP is a thin optional adapter over the same services: `search_evidence`, `get_evidence`, `get_knowledge`, `get_timeline`, `get_measure` with named metrics and bounded typed parameters. Begin read-only; no arbitrary SQL, filesystem access, ingestion, deletion or model-proposed mutations. Tools enforce authentication, scope, pagination, policy epochs and safe errors. An external assistant receiving tool output is an external data disclosure even if retrieval runs locally: keep MCP local/disabled until the owner selects clients and permitted categories. No MCP service or transport is implemented by this proposal.

## 13. Inventory, cost and feasibility

### Inventory basis and what it does not measure

Use [personal capture status](PERSONAL_EXPORT_CAPTURE_STATUS.md), [Takeout status](GOOGLE_TAKEOUT_EXTRACTION_STATUS.md), and [export inventory](EXPORT_VALUE_AND_INGESTION_PLAN.md). Figures below are prior local structural counts, not newly measured tokens or unique personal facts. Latest capture figures take precedence over older inventory estimates.

| Source | Available aggregate | Engine planning implication |
| --- | --- | --- |
| Notion | 4,667 Markdown files + 136 CSVs, 4,356 rows; original files 2,355,081 bytes | Small text-first pilot; many short pages. CSV/page overlap and ownership unresolved. Do not make 4,356 extra facts automatically. |
| ChatGPT | 2,716 conversations, 45,117 tree nodes: 19,351 user, 23,051 assistant, 2,715 structural/unknown; 1,008 assets | Owner extraction starts from eligible user spans, not all nodes. Preserve context/branches; assistant output and internal thought content are not owner beliefs. |
| Instagram | 437 files, 233 JSON files, 21,837 JSON index rows | Rows have mixed granularity. Need canonical messages/actions before costing; media does not require an LLM by default. |
| WhatsApp | 11 chats, 58,395 candidate spans, 60,091 lines | Validate boundaries and author mapping first; a candidate span count is not an owner-message count. |
| Takeout Mail | 19,462 messages, 35,201 MIME parts, 232 attachment parts; about 219.9 million extracted body characters | Boilerplate, HTML/plain alternatives, quoted replies and third-party text dominate potential duplication; do not process all representations. |
| Other Takeout | About 65.5 million extracted document characters; 24 Keep notes; 14 task lists with 2,122 listed items; 24 Calendar event blocks; 355 CSVs across services | Document derivatives can overlap source data and other exports. Source time, authorship and category policy precede language processing. |
| Phone | Four TXT files, 17,767,401 bytes; 112,006 app-detail lines, 6,837 wellbeing lines, 94 installed-app lines, 48,377 history lines | Parse measurements deterministically; line count is not meaningful LLM workload or time spent. |
| Overall storage context | Takeout ZIPs 80.44 GiB; private captures approximately 917.3 MiB Takeout + 539.4 MiB other sources; last recorded free D: space about 19 GiB | Dominated by media/originals. These historic free-space figures must be rechecked before any run; no whole-archive unpacking or duplicate model caches. |

### Token and call scenarios

There is no exact tokenizer count yet. Character/token ratios vary widely across Hindi, English, mixed scripts, code and markup. For planning only, use **2–5 characters per token**, then replace with the chosen tokenizer's measured eligible counts. Treat this as a scenario interval, not a guaranteed upper bound.

- Notion's 2.355 MB of original bytes suggests a rough **0.5–1.2 million input tokens** before eligibility, deduplication and context overhead if treated as mostly text. Bytes are not Unicode characters; this is intentionally coarse and includes CSV/Markdown overlap. Tokenize actual selected content locally before budgeting.
- Mail body derivatives alone imply approximately **44–110 million tokens** by the character scenario. The other Takeout extracted documents imply another **13–33 million**, but summing these as independent knowledge is unjustified. Plain/HTML alternatives, quoted text and repeated documents can substantially reduce eligible work. No deduplication savings percentage is claimed without measurement.
- Phone text could imply millions more tokens if naively sent to a model; structured parsing makes most of that language-model work unnecessary.
- ChatGPT's 19,351 user nodes and WhatsApp's 58,395 candidate spans are planning denominators. For example, 20–200 tokens per eligible span produces dramatically different totals; ownership, nontext content and long-tail lengths require a measured histogram. Do not present a made-up average as an observed corpus size.

For an extraction batch, let `N` be eligible episodes, `B` new evidence tokens per request, `H` instruction/context tokens, `O` output tokens, `r` retry/repair fraction and `f` fraction needing a separate consolidation call. Estimate extraction input as `ceil(T/B)*(B+H)*(1+r)` using exact per-request packing in the real estimator. Add consolidation inputs/outputs, validation, summaries and on-demand answers separately. Record truncated/deferred work explicitly.

**Fictional Notion planning calculation:** `T=0.8M`, `B=2,000`, `H=1,000`, `O=300`, `r=10%` → 400 initial calls, approximately 1.32M billable input and 0.132M output tokens. If 80 consolidation calls use 1,500 input/300 output, add 0.12M/0.024M. Total **1.44M input + 0.156M output** before summaries or extra support assessment. These are sizing assumptions, not results or permission to run.

Cloud charge is `input_M * price_in + output_M * price_out`, with cache/batch/reasoning/tool charges, retries, taxes and fees handled explicitly for the chosen provider. Two hypothetical rate cards illustrate sensitivity (not current provider quotes):

| Hypothetical USD per million input/output | Notion scenario above | Naive Mail extraction scenario: 44–110M content tokens with 1.5× input overhead and output at 10% of content |
| --- | ---: | ---: |
| $0.10 / $0.50 | $0.22 | $8.8–$22.0 |
| $2 / $10 | $4.44 | $176–$440 |

Mail examples omit separate consolidation, summaries and additional assessors, so they are not total-run caps. They show why the historical “600 ordinary questions” cost estimate cannot be reused for full-corpus extraction. Fetch current provider prices/retention and preview worst-case reserved usage before enabling any cloud work. The previously proposed $5 monthly cap is not owner-approved. Reserve estimated maximum request cost transactionally, reconcile actual usage, stop at cap and count failed requests where billed. Do not depend on a provider bill arriving later to enforce the local limit.

For ongoing work, budget the delta rather than the entire stored history. Fictional monthly delta: 1,000 new + 100 changed eligible episodes averaging 200 tokens yields 220k content tokens. At the same packing/overhead/retry assumptions, extraction alone is about 363k input + 36.3k output tokens, approximately $0.054 or $1.09 under the two hypothetical rate cards. Context edits may fan out to neighboring episodes; consolidation, summary refreshes and user questions add usage. A global model/taxonomy change can intentionally require a backfill approaching initial processing cost. The estimator must distinguish these upgrade costs from ordinary monthly increments.

### Local runtime and storage

No hardware survey or throughput benchmark was performed here. The existing 8 GB CPU-first profile remains an assumption. At hypothetical embedding rates of 5, 20 or 100 chunks/second, 100,000 chunks take about 5.6 h, 1.4 h or 17 min respectively, excluding I/O. These rates are sensitivity examples, not performance claims for E5 on this computer.

A local language model processing the Notion scenario's 1.44M input + 156k output tokens would take roughly **4.4–44 hours** at an intentionally simplified aggregate 100–10 tokens/second. Real prompt ingestion and output decoding have different speeds; benchmark each separately. Download/quantization, context/KV memory, CPU load and runtime startup are extra. A 3B 4-bit model has approximately 1.5 GB of raw quantized weights before runtime overhead; an 8 GB machine may not fit it alongside the app/embedding model. Do not install a large model until a synthetic benchmark and memory budget justify it.

For 384 float32 dimensions, vector payload is `count*384*4` bytes: 25k vectors ≈38.4 MB; 100k ≈153.6 MB; 250k ≈384 MB, excluding rows/indexes. Reuse evidence vectors; do not embed every paraphrase, every old version and every summary automatically. Exact search is the correctness baseline; ANN requires filtered-recall tests.

Illustrative claim-storage budget: 50k current claims ×2 KiB payload ≈102 MB, plus 150k support links ×200 bytes ≈30 MB before indexes, history, row overhead and WAL. Bound retained model output, summary generations and logs. Two embedding generations double vector payload temporarily; migrations, dumps, restore tests, model downloads and backups can exceed steady-state growth. A run performs a preflight free-space estimate for old+new generations+temporary files+reserve and stops before exhausting storage. Do not delete originals automatically to meet the estimate.

**Recommended measurement run:** synthetic benchmark first; then an owner-scoped local pilot of at most 200 Notion pages or 200k selected tokens (whichever is reached first), stratified by length and language, with no external provider. If no suitable local model is configured, test deterministic classification and manual statement fixtures only. Report eligible tokens, length distribution, ownership ambiguity, calls/tokens/time, peak RSS/disk, quality, and review minutes. This proposal does not start that run or choose the local model.

## 14. Quality evaluation and acceptance criteria

Compare progressively: A hybrid evidence RAG baseline; B deterministic classification + explicit claims; C B + local language extraction/consolidation; D C + shallow summaries; optional E GraphRAG-style communities. Use the same source snapshot, allowed scope, question set, reader model and token budget where possible. Measure indexing/build/refresh cost separately from query cost. Incremental methods must also match a full rebuild reference on synthetic change sequences, modulo explicitly documented model nondeterminism.

Create a synthetic suite with at least 150 extraction cases and 60 retrieval questions, plus deletion/race scenarios. Include English/Hindi/mixed scripts, quotation, negation, sarcasm/abstention, wishes versus commitments, historical versus current state, copied evidence, alternate branches, ambiguous names, late imports, misleading context and prompt injection. Keep a development set separate from held-out evaluation. Public LongMemEval provides useful extraction/update/temporal/abstention task categories [R7]; it is not a substitute for the project's private reference questions.

After explicit pilot scope is established, prepare a private owner-reviewed set of at least 100 attributable passages and 30 useful questions. Store labels outside Git, with independent checking of speaker, modality, evidence spans and expected unknowns. Use human adjudication for semantic support; an LLM judge may assist but cannot be the sole reference. Report uncertainty intervals and per-kind/per-language results; small sample percentages are not broad reliability claims.

| Metric / failure | Proposed release gate, to refine after pilot | Measurement |
| --- | --- | --- |
| Evidence identity/span/permission | 100% mechanical validity; zero disallowed citation results | Exact original-span round trip including Unicode and normalized offsets |
| Critical attribution, privacy, rejection or stale-worker failure | Zero observed in every release suite; any failure blocks release | Adversarial synthetic tests plus transaction races; not a claim of zero real-world risk |
| Explicit candidate support precision | At least 95% on held-out supported/unsupported cases, reported by category/language | Human-labelled correct subject/predicate/object/modality/time; false owner belief is a critical error |
| Candidate recall | Target ≥80% for the declared explicit-statement subset | Do not boost recall by accepting guesses; report missed/abstained cases |
| Consolidation | False merge ≤1% in evaluation and zero cross-person merges in critical suite; equivalent-claim duplication ≤5% | Gold equivalent/distinct/context-conflicting pairs; unresolved cases count separately |
| Temporal reasoning | ≥90% on dated update tasks; zero import-order-overrides-time failures | Current/then/as-known questions with late imports and unknown dates |
| Useful retrieval | Target ≥85% evidence recall@10 on eligible answerable questions; no regression >2 percentage points against baseline | Paired question evaluation; separate retrieval from final answer support |
| Unsupported questions | ≥95% appropriate abstention/limitation on the negative set | Empty scope, unknown current state and excluded evidence |
| Summary quality | Every published factual clause has support; zero fabricated facts/erased counterevidence in acceptance sample | Sentence-level annotation and drill-down to originals; otherwise disable prose summary |
| Incremental correctness | Same eligible identities, counts and lineage as rebuild reference; repeat imports create zero extra effects | Add/edit/reject/delete/context-change/model-upgrade fixtures |
| Owner usefulness | At least 70% of selected dossier answers rated useful on the agreed task set, with reasons logged privately | Owner evaluation, including a preference for baseline when appropriate |
| Cost/value | Summaries reduce total recurring cost on measured repeated-query workload while meeting support gates | Include build, refresh, retries, query tokens, local resource time and review effort |

The targets are proposed acceptance criteria, not achieved scores. A model failing a category leaves that category disabled or deterministic-only. Treat reviewer time and correction burden as operating costs. Track error taxonomy, not just a single confidence or benchmark average.

## 15. Correction, rejection and erasure

User actions have explicit scopes: correct a statement's meaning/attribution, reject an interpretation, unlink an entity match, exclude a source/category, or erase supporting information. Show affected descendants before a destructive operation; ordinary interpretation rejection does not erase source evidence.

On rejection, synchronously increment review/scope epoch, make the target unusable, record the owner's permitted suppression key, and enqueue descendant rebuild. A derived answer that used a summary that used a rejected claim is also invalid. Unit-state caches, dossiers, metrics, graph edges, embeddings of claims, summaries, saved answers and in-memory UI state are dependencies, not exceptions. Reprocessing must read the rejection ledger before proposing an equivalent claim. Exact fingerprints suppress known re-creations; semantic paraphrase suppression is imperfect, so test it and surface possible repeats rather than promising universal detection.

On deletion, apply the shared guard, revoke eligibility immediately, cancel queued work and purge affected personal payloads/derivatives. A claim with other supports is still marked stale and revalidated; deleting a counterexample can also change the conclusion. Do not keep an old summary containing erased content as “history.” Remove prompts/caches, vector generations and stored review reasons that reproduce the content. Backup/journal cleanup and restore quarantine follow existing recovery policy; offline cleanup remains visibly pending.

Minimal tombstones may contain only permitted opaque identity/digest/scope/time data needed to suppress resurrection. A digest can still be personal/linkable metadata. Full erasure removes those identifiers too and loses reliable future reimport suppression. Do not promise both zero retained deletion metadata and perfect recognition of a later copy. The owner chooses mode/default and recovery trade-off; source archive cleanup remains distinct from erasing personal knowledge.

## 16. User experience

Add **Knowledge** within the existing navigation, linked to Search, Timeline, Interests and Goals/Decisions. Use shared card/evidence components so a claim does not look different depending on which feature opened it.

| View | Contents and action |
| --- | --- |
| Knowledge overview | Search/filter by type, source, topic, project, entity, time and review state; coverage and processing freshness; pinned dossiers |
| Claim detail | Clear source-statement/generated label, original wording, speaker, modality/time, support and counterevidence, method/version and “why linked” |
| Dossier | Short synopsis when enabled; claims/decisions/goals/unknowns; change history; source coverage; expand into original evidence |
| Evolution timeline | Separate source-time and system-update views; contextual changes; unknown dates; owner corrections |
| Correction flow | “Wrong meaning”, “not about me”, “wrong person”, “outdated for this context”, “reject”, edit or unlink; show downstream effect and immediate pending refresh |
| Processing settings | Source/category/use scope, local/cloud status, token/runtime budget, pause/resume, analyzed/eligible/no-candidate counts, safe error codes |
| Deletion controls | Reuse existing scope preview, erasure modes and backup status; no conflicting Knowledge Engine deletion semantics |

Unreviewed generated candidates that pass publication checks are usable and visibly labelled; there is no mandatory confirmation queue. Optional review filters prioritize ambiguous identities and low-support items. Do not show a model's raw score as “97% true.” Empty, partially processed, stale, excluded and failed states are distinct. A stale dossier offers current original-evidence search and a refresh control. Keyboard navigation and an accessible evidence drawer are required; a graph is optional, never the only way to inspect knowledge.

## 17. Minimal implementation and expansion gates

| Slice | Concrete deliverable | Prerequisites and acceptance |
| --- | --- | --- |
| KE-0: contracts and evaluation | Synthetic claim examples, predicate/modality taxonomy, provenance/dependency contract, labelled cases and local workload estimator | Design only now; no personal inference. Reconcile schema with durable import v3 proposal. |
| KE-1: foundation | Deterministic classification, recipe/run/unit-state, evidence-backed explicit statement records, owner edits, coarse scope epoch and outbox | Durable PostgreSQL import, privacy guard and worker fencing/race proofs; repeat-work and deletion tests. Manual/synthetic claims are enough to verify infrastructure. |
| KE-2: narrow extraction pilot | Optional local extractor for explicit goals/preferences/decisions in selected attributable Notion text; conservative dossiers, exact search | Configured tested model/hardware and explicit eligible pilot scope; support/attribution/precision gates pass. Entity resolution remains explicit IDs or owner links. |
| KE-3: cross-source consolidation | ChatGPT owner statements plus one validated second source; temporal views and candidate matching | Branch/role/identity mapping; contradiction preservation; copy-origin and incremental equivalence tests. No broad personality conclusions. |
| KE-4: hierarchy experiment | One project/topic dossier summary and selected period summaries | Cost break-even and summary support gates; disable if baseline is better. |
| KE-5: optional expansion | Richer relationships, graph neighborhoods, language inference, cloud provider or MCP | Separate quality/privacy/budget gates; measured use case justifies each addition. Reuse R2/R3 roadmap scope. |

KE slices refine existing backlog work; they are not an additional parallel project. Keep Notion exact retrieval and durable imports progressing before expensive extraction. No table migration, provider setup, personal-data reanalysis or advanced code is started by this document.

## 18. Unresolved choices and defaults proposed for review

| Question | Recommended starting position | Alternative/consequence |
| --- | --- | --- |
| First useful knowledge question | Project dossier: “What did I decide, intend and later change?” over selected Notion text | Broad personal profile is more speculative and expensive; choose based on owner usefulness |
| Local model/hardware | Benchmark one small local instruction model on synthetic explicit statements, with strict memory budget | Cloud may improve quality but needs provider/category/budget/retention approval; deterministic-only remains useful |
| Authorship and third-party context | Only established owner statements support owner attributes; minimal permitted context for interpretation | All captured material being preserved does not mean all categories are eligible for inference |
| Sensitive inference | Disable health, financial, location and third-party profiling unless a scoped use is chosen | Local processing still creates sensitive derivative data |
| Current belief/preference resolution | Display dated statements/context and explicit changes; do not auto-pick latest imported claim | A global current-state heuristic needs owner review and stronger evaluation |
| Summary refresh | End-of-import coalescing and on-demand refresh; no scheduled full-corpus rewrite | Frequent refresh costs more and can create drift with little added value |
| Delete default and independent recovery | Existing open owner choice; small suppression metadata or full erasure as requested | Full erasure trades away reimport recognition; offline backups delay physical cleanup |
| Cloud spending | Remain disabled; review a concrete pilot estimate before any enablement | Existing $5 figure is a proposal, not an approved allowance |

Routine implementation details can be resolved from this proposal and synthetic evidence. These questions do not require per-record confirmations. Record consequential choices in `DECISIONS.md` when made; this document does not mark them accepted on the owner's behalf.

## 19. References and verification limits

**Implementation checkpoint, 13 December 2026:** KE-1 foundations include exact-revision change entries, recipe-keyed transactional cursors, deterministic metadata classification, batch/evidence observations, evidence-scoped reversible identity matching and manual typed knowledge statements. `intelligence/statements.py` validates exact Unicode character spans, current evidence, entity/account scope, certainty labels, aware valid-time intervals and predecessor lineage. Migration010 adds a typed, indexed `knowledge_statement_index` projection with account-scoped artifact/entity foreign keys, UTC validity fields and immutable-envelope digest checks. Bounded maintenance rebuilds it from validated retained evidence without AI or original archives. The larger proposed claim schema above is still a future design, not a second implemented store. Contradictory interpretations coexist; no automatic current-belief selection is implemented.

Historical predecessors may cross corpus versions under the current policy, with bounded recursive lineage checks and a shared account guard against concurrent privacy changes. Owner API/UI history is explicit and labels earlier analysis/evidence. Rejecting a predecessor withholds its dependent interpretations; exclusion still blocks historical source access. Ordinary current summaries and MCP retrieval retain strict freshness. Evolution links describe interpretation history and do not count as extra supporting records in retrieval provenance. Ingestion order does not establish when a preference changed in life. These paths are tested synthetically; advanced language extraction remains disabled.

The default-disabled read-only MCP STDIO proof of concept now exposes bounded evidence windows and typed knowledge search/detail through the same scoped repositories. It has no real client connection, remote authentication, arbitrary SQL or mutation tools. The isolated [local embedding pilot](LOCAL_EMBEDDING_PILOT.md) measures a pinned CPU model on synthetic text; it does not enable semantic indexing or personal processing.

PostgreSQL lexical retrieval now uses rebuildable 4000-character chunks with 256-character overlap and a GIN expression index using the explicit `simple` configuration. Results collapse overlap to one evidence hit. All query words must match one passage; this is not cross-document reasoning or semantic search. Literal search still covers retained text independently. Existing documents require an explicit bounded chunk rebuild after migration008; new imports index transactionally. Chunk text duplicates retained text plus overlap and increases storage; no embedding model or vector-generation benchmark has been enabled. This follows the explicit-configuration expression-index requirements in the [PostgreSQL indexing documentation](https://www.postgresql.org/docs/18/textsearch-tables.html).

The local owner web client supports account-scoped evidence browsing. The read-only MCP STDIO proof of concept is disabled unless explicitly opted in; it does not establish ChatGPT connectivity or remote authentication. Synthetic backup/restore now preserves retained evidence without source archives and quarantines the restored database until independent deletion/correction reconciliation; independent encrypted backup storage remains unresolved.

The owner Knowledge panel and authenticated API now browse/filter current typed interpretations, expose their evidence quotes, open original evidence and reject incorrect interpretations through CSRF-protected writes. Unreviewed tentative interpretations remain usable and labelled. No language extractor or external provider is enabled. Rejection immediately invalidates dependent knowledge through the account freshness boundary.

Deletion foundations now include bounded dependency impact discovery and a private, tested transactional live-database erasure function for canonical documents. Its explicit modes retain only an account/key-digest suppression marker or retain no marker; no-marker mode cannot recognize later imports from old archives. Identity-linked/shared-container/legacy cases and active imports are refused for separate reconciliation. Original archives, private captures, offline exports, WAL and backups remain outside this live-store operation. No destructive product API/CLI is enabled; independent deletion/restore journal handling and the remaining source-specific dependencies are still personal-release requirements. Database MVCC cleanup does not promise immediate filesystem space reclamation.

- **R1:** Sarthi et al., [RAPTOR](https://arxiv.org/abs/2401.18059), 2024; [full paper](https://arxiv.org/html/2401.18059v1). Basis for comparing hierarchy versus flat retrieval, not a proven personal-memory architecture.
- **R2:** Microsoft, [GraphRAG indexing overview](https://microsoft.github.io/graphrag/index/overview/) and [CLI including update](https://microsoft.github.io/graphrag/cli/), checked 12 December 2026. Useful entity/community pipeline reference; implementation still needs our source and privacy contracts.
- **R3:** Rasmussen et al., [Zep temporal memory paper](https://arxiv.org/html/2501.13956v1), 2025, and [Graphiti repository](https://github.com/getzep/graphiti), checked 12 December 2026. Basis for valid/system time, episode support and incremental grouping; automatic invalidation is not adopted as unquestioned truth.
- **R4:** Chhikara et al., [Mem0 paper](https://arxiv.org/html/2504.19413v1), 2025. Describes extraction/update choices and benchmark results; current packages may differ. This proposal retains historical conflicts rather than delegating erasure to an LLM.
- **R5:** Packer et al., [MemGPT](https://arxiv.org/abs/2310.08560), revised 2024. Context-tiering reference, not a substitute for durable evidence or an authorization policy.
- **R6:** [multilingual-E5-small model card](https://huggingface.co/intfloat/multilingual-e5-small), checked 12 December 2026. Dimensions, tokenizer constraints and usage are documented; our multilingual quality and throughput remain unmeasured.
- **R7:** Wu et al., [LongMemEval](https://arxiv.org/abs/2410.10813) and [benchmark repository](https://github.com/xiaowu0162/LongMemEval). Task-design reference for extraction, temporal updates, reasoning and abstention; no benchmark was executed for this proposal.

Primary research was compared at design level. No external system was installed, no public benchmark was reproduced, no model selected or price quoted as current, and no personal data sent to a provider. Cost arithmetic is conditional; capture counts do not prove unique eligible content. Existing documented product, PostgreSQL and recovery gates remain open until their actual acceptance evidence is supplied.
