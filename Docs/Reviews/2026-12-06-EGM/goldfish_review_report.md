# Goldfish Annotated Review Report

**Status:** Awaiting Rohan's decisions; no proposed architecture edits applied.
**Prepared:** 7 December 2026.
**Target:** `Docs/ARCHITECTURE_AND_STACK.md` (full file, lines 1–164), with linked contract amendments explicitly identified below.
**FindingsList:** Four completed Major findings from `/root/lifecycle_critic` (L1–L4) and four from `/root/memory_critic` (M1–M4). Their discrepancy text is reproduced below. Both read EGM `design_critic.md` and `feature-spec-standard.md` in fresh conversation contexts. The completed zoom-out and inventive reviewers raised no deficiencies.

**Owner update, 9 December 2026:** Rohan chose immediate use of generated interpretations without per-item confirmation, with rejection triggering reconsideration of every dependent conclusion. The M3 proposed text below predates that decision; its human-confirmation clause and the M3 option table are historical review suggestions, not the selected policy. The selected direction is in [the decision log](../../DECISIONS.md) and [feature handoff](../../FEATURE_ARCHITECTURE_HANDOFF.md). M3 remains open for a precise runtime support contract and an edit consistent with that direction. Rohan also prefers minimal deletion metadata or full removal when requested; the default mode remains open.

This resolves the findings analytically; it does not mark them fixed. All eight are **PROPOSE FIX**, with original severity preserved. None is CONTEST, ESCALATE or DECLINE. Owner-dependent decisions are identified separately; EGM ESCALATE is reserved for an inaccurate critique requiring evidence unavailable to the reviewer, which does not apply here. No application code, original architecture, decision log or task brief has been changed.

## Prioritized Findings & AI Suggestions

### L1 — Identity continuity across policy upgrades [Design Critic: lifecycle] — Severity: Major

- **Affected Scope:** [Master plan](../../PROJECT_MASTER_PLAN.md#L90), lines 90–92; [retention](../../DATA_AND_RETENTION.md#L165), lines 165–167 and 212; architecture lines 133 and 155–158.
- **Discrepancy Description:** Versioned fingerprints and tombstones are already required, but no contract connects identities across fingerprint-policy changes. The same source occurrence processed under version 2 can become a new unique key despite already existing—or having been deleted—under version 1. Preserving the old rows and their version labels does not resolve this.
- **Rationale:** The master plan includes identity-policy version in a uniqueness key. That protects uniqueness within a version, not continuity between versions. Stable IDs, corrections and deletion suppression must survive a supported upgrade.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Retain the existing fingerprint rules and stable internal IDs. Add an explicit reconciliation obligation rather than treating every new fingerprint as a new event. This implements the confirmed continuity requirement without changing the database or introducing automatic fuzzy merging.
- ***Proposed Edit:*** Insert after master-plan line 92:

> Internal record IDs remain stable across supported identity-policy upgrades. Versioned source keys are aliases of those IDs, not replacements for them. Before enabling a changed identity policy, define and validate how its keys reconcile with earlier supported keys, corrections and deletion-suppression entries. Preserve the minimal opaque mappings and older matching rules needed to suppress reimport of deleted records. An unresolved cross-version match is a reviewable conflict, not an automatically accepted new event. Retiring an older matching rule requires a documented migration and a stated limit on unsupported historical reimports.

  Append to `IG-IMPORT-026` acceptance in `opencode/archive/R1A_TASK_SPECS.md:105`:

> A synthetic version-1 record reimported under a changed version-2 identity rule keeps its internal ID and correction; a deleted counterpart stays suppressed; an ambiguous mapping remains unresolved without inflating accepted counts.

- **Trade-off:** Additional source-key mappings and compatibility tests. Suppression keys remain sensitive metadata even when they contain no deleted text; this is not permission to retain additional personal content.
- **Decision/gate:** Technical recommendation for `IG-DB-025`/`IG-IMPORT-026`; exercise before the first identity-policy upgrade. No source permission or retained-field choice is implied.

### L2 — Bind import approval to the consumed bytes [Design Critic: lifecycle] — Severity: Major

- **Affected Scope:** [Architecture](../../ARCHITECTURE_AND_STACK.md#L158), line 158; master plan lines 96–100; `opencode/archive/R1A_TASK_SPECS.md:45–55,103–105`.
- **Discrepancy Description:** The design verifies preview artifacts and retains source checksums, but does not specify what happens if a selected read-only folder changes after preview, during parsing, or before a resumed import. “Read-only” constrains the importer; it does not make the owner's files immutable. A valid old preview marker can therefore accompany new source contents or changed adapter/policy behavior.
- **Rationale:** A verified report proves report integrity. It does not prove that a later read sees the approved source bytes or applies the same mapping and field-selection policy.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Selected-file checksums are already required, including in the Instagram import plan. The missing rule is their use at the import boundary and on resume; this proposal does not claim checksums are absent.
- ***Proposed Edit:*** Insert after the master plan's Import paragraph at line 100:

> Import approval binds the preview generation, selected-source digests, source account, adapter/canonical-contract versions and retained-field policy. Before committing effects, the pipeline must establish that the bytes consumed belong to that approved input generation. A protected bounded copy or a verified immutable input unit may provide that guarantee; checking a pathname or modification time alone may not. When only a whole-file digest is available, verify and protect that file before publishing its record effects. Changed bytes or interpretation versions stop the affected work for a new preview and scope review; already committed verified units remain explicitly partial. Resume performs the same checks. Current privacy revocations always override an earlier import approval.

  Append to `IG-IMPORT-026` and `INTAKE-001` acceptance:

> Mutating a selected folder file after preview, while reading, or before resume cannot commit records under the old approval. The report identifies partial committed work without exposing private contents.

- **Trade-off:** Protected copies need temporary space; validation may require rereading and restarting units. The unit must actually match the digest granularity; hashing a whole mutable file only after committing its records is insufficient.
- **Decision/gate:** Before durable import and intake acceptance. No requirement to duplicate the entire archive permanently; the implementation can select a bounded strategy after capacity measurement.

### L3 — Order privacy changes against worker commits [Design Critic: lifecycle] — Severity: Major

- **Affected Scope:** [Architecture](../../ARCHITECTURE_AND_STACK.md#L95), lines 95–97; retention lines 207–212; `opencode/archive/R1A_TASK_SPECS.md:95–97,163–165`.
- **Discrepancy Description:** Immediate unavailability, invalidation of ongoing work and nonresurrection are already stated invariants. The missing contract is how a worker's final write is ordered against a concurrent deletion or exclusion. A worker can read permitted evidence, the API can commit deletion, and the worker can then commit a new derivative unless both operations share a transactional guard. Cooperative cancellation alone leaves that race open.
- **Rationale:** Checking a policy revision before computation and requesting cancellation leaves a gap before effects commit. A single worker still races with the API process.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Specify the transaction invariant in PostgreSQL without selecting a new coordinator or implementing a lock algorithm in this review.
- ***Proposed Edit:*** Insert after architecture line 97:

> Every bounded effects/checkpoint transaction validates current policy, deletion state and valid job ownership under a transaction guard shared with the corresponding privacy mutation. The guard establishes one commit order: if work commits first, the later privacy operation revokes its results; if privacy changes first, stale work cannot commit those effects. A stale attempt discards its effects and stops or restarts under an explicitly permitted current policy. Cancellation is a responsiveness mechanism, not the authority for accepting writes. Read paths continue to apply current policy while asynchronous cleanup is pending.

  Append to `JOBS-001`/`PRIV-001` acceptance:

> Controlled synthetic interleavings prove both commit orders for deletion and exclusion against import/enrichment work, including work that resumes after losing its lease. No stale derivative becomes visible or survives required cleanup.

- **Trade-off:** Short lock contention and discarded computation. This does not retract an already dispatched cloud request; provider retention remains a separate boundary.
- **Decision/gate:** Design with `JOBS-001`; prove with `PRIV-001`, then repeat for rebuilds. No architecture replacement or product-scope expansion.

### L4 — Establish deletion-journal freshness after loss [Design Critic: lifecycle] — Severity: Major

- **Affected Scope:** [Retention](../../DATA_AND_RETENTION.md#L212), line 212; architecture lines 39, 116 and 139; delivery/recovery lines 87 and 106; `opencode/archive/R1A_TASK_SPECS.md:215–217`.
- **Discrepancy Description:** Independent journal backup, replay and quarantine are already required. However, an intact journal accompanying an old snapshot cannot prove that later deletions never occurred. No authority, sequence/checkpoint or acknowledgement rule distinguishes a stale but valid journal from the latest one after primary-vault loss. Thus the stated stale-journal rejection gate is not yet implementable as written.
- **Rationale:** Integrity and freshness are different. An old snapshot and its old journal may both be intact. A sequence stored only in that snapshot cannot establish that no later sequence existed.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Make the existing quarantine rule operational and expose the limits when every current copy is lost. Do not promise a local checksum can prove freshness or silently require a cloud service.
- ***Proposed Edit:*** Replace retention line 212 with:

> Keep a minimal deletion journal using opaque IDs/keys, not deleted text, with a vault identity and monotonically increasing sequence. Each recovery snapshot records its journal replay position. Retain the current journal and an integrity-checked latest-sequence receipt through an independently maintained recovery channel; an older snapshot must not overwrite that channel. Track local revocation, independent journal durability and backup-byte cleanup as separate states. Local revocation takes effect immediately; report recovery protection as pending until the independent journal/receipt publication is acknowledged. Restore replays through a surviving trusted current checkpoint before exposing data. If freshness cannot be established, including loss of every current checkpoint, the restore remains quarantined for an explicit owner recovery decision and must not claim that deleted data cannot return. An independent receipt proves the acknowledged recovery position, not the absence of later unpublished local deletions; if primary loss may have removed such deletions, retain quarantine unless the owner explicitly accepts that recovery uncertainty. The owner selects the recovery location, custody and acceptable pending interval before real use.

  Append to `BACKUP-001` acceptance:

> Test an intact but superseded journal, a missing current checkpoint, a disconnected recovery target and interruption between journal and receipt publication. Unknown freshness keeps search disabled; no stale snapshot is allowed to replace newer recovery metadata.

- **Trade-off:** Independent recovery metadata must be maintained. A disconnected destination can leave recovery protection pending; owner review cannot reconstruct deletion history that no longer exists.
- **Consequential decision:** Proposed behavior is immediate local hiding/deletion plus clearly pending independent recovery protection. Alternative: require an available recovery channel before acknowledging the deletion as recovery-protected. Both must retain truthful separate states. Choose recovery medium/custody and acceptable offline behavior before changing the operating contract.
- **Gate:** `BACKUP-001`/G4, before real recovery or archive cleanup guarantees.

### M1 — Track corpus membership, not just existing supports [Design Critic: memory] — Severity: Major

- **Affected Scope:** [Architecture](../../ARCHITECTURE_AND_STACK.md#L79), lines 79–81; master-plan line 188; `opencode/archive/R1B_R4_TASK_SPECS.md:143–145`.
- **Discrepancy Description:** The architecture describes dependencies on existing inputs, but does not define how a derived result depends on corpus membership. A newly imported record has no existing dependency edge to an old result. A new counterexample or denominator member could therefore leave that result apparently current.
- **Rationale:** An insight about all eligible records depends on that set, including records not yet present. Positive evidence links alone cannot discover the addition of a new counterexample.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** The plan already requires invalidation on imports and denominator changes. A coarse corpus revision makes this checkable without an elaborate query-dependency engine.
- ***Proposed Edit:*** Insert after architecture line 81:

> Every corpus-dependent result records its versioned analysis scope/query, coverage, policy revision and the corpus revision used. Committed imports, corrections and privacy changes advance the affected corpus revision in the same transaction as their durable state change. Start with a coarse vault or source/category revision and invalidate more results rather than risk missing a dependency. Before serving a result as current, compare these revisions and schedule recomputation when stale. Suppress results whose permissions or supporting evidence were revoked; a stale label never permits disclosure of excluded or deleted content. An otherwise permitted result stale solely because the corpus grew may be labeled stale instead of current. New records can invalidate a result even when they were not among its previous supporting evidence. Direct evidence links remain necessary for provenance and deletion.

  Append to `INSIGHT-001` acceptance:

> Import a new counterexample and a previously missing period without editing any original supports; the old insight and denominator cannot remain current.

- **Trade-off:** More recomputation under coarse invalidation. Do not add exact query-level dependency machinery until measurements justify it.
- **Decision/gate:** Before `INSIGHT-001`; extend through R1b/R2. This is an implementation contract for an existing requirement.

### M2 — Bind query vectors to a specific embedding set [Design Critic: memory] — Severity: Major

- **Affected Scope:** [Architecture](../../ARCHITECTURE_AND_STACK.md#L68), lines 68–70, 85, 91 and 134; retention line 37; research line 41; `opencode/archive/R1B_R4_TASK_SPECS.md:37–39`.
- **Discrepancy Description:** Stored-vector rebuild safety is specified, but the API/worker interaction does not say which embedding generation a query uses. A query queued before an active-set switch could return an old-model vector after the switch. Equal dimensions would not expose the mismatch.
- **Rationale:** A valid vector length is not proof that query and corpus vectors share the same embedding space. Active-set switching must include in-flight queries.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Preserve the planned separate embedding generations and lexical fallback. Add generation identity to their contract.
- ***Proposed Edit:*** Insert after architecture line 91:

> A semantic search binds to one immutable embedding-set ID before requesting its query vector. That ID resolves the model, tokenizer, preprocessing and chunker revisions used for the corpus. The worker returns the set ID with its vector; retrieval searches only a compatible set and applies current privacy policy. An active-set switch does not silently retarget in-flight vectors. If the bound set is unavailable, retry explicitly against the new set within the request's bounded work limit or return lexical results with a visible fallback status. Old sets remain subject to current deletion and exclusion rules until removed.

  Append to `R1B-SEM-002` acceptance:

> Switch between two incompatible models with equal vector dimensions while a query is queued; the old vector cannot search the new set, and lexical fallback remains usable.

- **Trade-off:** Retaining an old set briefly uses disk; rejecting stale work causes occasional retries/fallback. Default to fallback rather than mandatory dual residency on limited hardware.
- **Decision/gate:** R1b semantic readiness. This does not move semantic retrieval into the pilot or require a model installation now.

### M3 — Define the strength of generated-answer support [Design Critic: memory] — Severity: Major

- **Affected Scope:** [Architecture](../../ARCHITECTURE_AND_STACK.md#L72), lines 72–73; `opencode/archive/R1B_R4_TASK_SPECS.md:85`; product blueprint lines 101–103.
- **Discrepancy Description:** These are different checks. The architecture supplies the mechanical checks but does not identify who or what performs semantic support assessment, whether it occurs before display or during release evaluation, or what happens when support is uncertain. A valid citation can accompany an unsupported inference.
- **Rationale:** Citation existence, permission and date checks are deterministic. Whether evidence supports a sentence is a separate judgment. A sampled release evaluation cannot verify every later answer.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Preserve evidence-first answers and optional generation, while making the assurance visible. The current wording overstates what citation validation alone provides. This is a consequential product choice, not a request to weaken attribution or permit uncited facts.
- ***Proposed Edit — recommended discussion option, not approved:*** Insert after architecture line 73:

> Citation validation has two layers. Runtime checks verify evidence identity, current permission, requested time scope, quoted spans and deterministic numerical results; failures block the affected output. Claim-to-evidence support assessment is a separate, recorded judgment. Model-generated interpretations remain candidates with an explicit unreviewed, supported, uncertain or rejected assessment state and its human or model assessor/method revision. A model assessment is fallible and never becomes independent evidence. Unreviewed generated text may be shown only as a clearly labeled draft, separate from source facts; it cannot enter confirmed memories or graph assertions automatically. Human confirmation is required for promotion to confirmed personal knowledge. Uncertain or rejected claims are omitted or explicitly presented as unresolved interpretations. Annotated human release evaluation measures support errors and abstention separately from retrieval recall; passing it does not certify every future answer.

  Replace the semantic-support clause in `R1B-AI-002` with a reference to the selected policy and require acceptance cases for valid-but-nonsupporting citations, quotation changes, negation, unsupported numerical claims, uncertain support and owner rejection.

- **Consequential alternatives:**

| Policy | User experience | Cost and limitation |
| --- | --- | --- |
| Human review before supported presentation | Strongest explicit review gate; generation waits for review | Highest owner effort; review is still a human judgment |
| Draft immediately; confirmation before durable promotion — proposed | Useful chat remains available with visible uncertainty | Some displayed draft statements may be wrong; no claim that all displayed interpretations are verified |
| Additional bounded model assessor | Automated support triage before display | More latency/token cost and correlated errors; cannot replace an honest uncertainty state |

- **Trade-off:** The recommended draft policy limits the assurance of immediate answers while protecting confirmed memory. If Rohan requires every displayed claim to be reviewed first, select the first option and revise the exact paragraph before applying it.
- **Decision/gate:** Decide before `R1B-AI-002`/G7; reuse for R4. No provider enablement or spending is authorized by choosing a policy.

### M4 — Define exact evidence-span coordinates [Design Critic: memory] — Severity: Major

- **Affected Scope:** [Architecture](../../ARCHITECTURE_AND_STACK.md#L85), line 85; master-plan line 82; `opencode/archive/R1B_R4_TASK_SPECS.md:37–39`.
- **Discrepancy Description:** The contract does not say whether chunking uses original or normalized text, which retained text revision offsets address, or what “character” means. Normalization can change length; Python and browser string indexing can also disagree for supplementary Unicode characters. Evidence highlighting can point to the wrong passage despite correct retrieval.
- **Rationale:** Exact-span reopening needs an immutable text reference and a declared coordinate unit. Normalized and original text cannot share offsets by assumption.
- ***AI Suggestion:*** PROPOSE FIX.
- ***Justification:*** Choose the simplest original-text locator first. Keep normalization available only with a verified mapping; do not change retained source text or existing quotations.
- ***Proposed Edit:*** Replace “Preserve original character offsets.” in architecture line 85 with:

> Each chunk locator identifies the retained evidence field, immutable text revision, text representation and a half-open [start, end) span measured in Unicode code points. Start by locating spans in the original retained text; API responses provide the resolved excerpt, and browser highlighting converts the declared units rather than treating them as JavaScript string indices. Model prefixes and other synthetic text are outside the evidence span. If indexing uses length-changing normalized text, preserve a deterministic mapping back to the original span and validate that mapping before using its locator for quotations.

  Append to `R1B-SEM-001` acceptance:

> Round-trip spans through the API and UI using synthetic emoji, combining marks, mixed scripts and length-changing normalization; the opened original excerpt matches the intended evidence revision exactly.

- **Trade-off:** Original-text locations simplify proof; normalized span maps add storage and maintenance only if needed. Code-point coordinates are a proposed contract choice; another explicit unit is possible if all boundaries agree and tests cover it.
- **Decision/gate:** Before exact-span acceptance for semantic search. No chunker implementation or broad Unicode rewrite now.

## Resolution ledger and next action

| Classification | Count | State |
| --- | ---: | --- |
| PROPOSE FIX | 8 | Awaiting owner discussion/approval |
| CONTEST | 0 | None |
| ESCALATE | 0 | None |
| DECLINE | 0 | None |
| Applied fixes | 0 | Architecture, decisions and implementation unchanged |

Rohan requested discussion before consequential changes. Start with M3's answer-trust policy and L4's recovery protection, then review technical proposals L1–L3 and M1–M2/M4. Existing unresolved retention/access/source/budget choices remain in the [consolidated assessment](consolidated_review_report.md); none is silently accepted here.

Under EGM Resolve, the next action is a human gate: comment on issue IDs, request an interactive breakdown, explicitly accept proposed edits, or choose no changes. An approval to edit these documents does not authorize application code, raw-data access, provider calls or archive deletion. Do not mark this report resolved until the requested decision pass is completed; retain any skipped findings as unaddressed.

## Reviewer coverage and execution limits

The lifecycle reviewer completed full reads of the target, EGM persona/standard, `opencode/archive/AGENT.md`, `opencode/archive/WORK_ORDER.md`, `opencode/archive/TASK_BACKLOG.md`, `opencode/archive/COORDINATION.md`, `opencode/archive/R1A_TASK_SPECS.md`, `Docs/PROJECT_MASTER_PLAN.md`, `Docs/SDLC_PLAYBOOK.md`, `Docs/DECISIONS.md`, `Docs/DATA_AND_RETENTION.md`, `Docs/DELIVERY_AND_RECOVERY.md` and `Docs/REFERENCE_CODE_STANDARD.md`.

The memory reviewer completed full reads of the target, EGM persona/standard, `opencode/archive/AGENT.md`, `opencode/archive/WORK_ORDER.md`, `opencode/archive/TASK_BACKLOG.md`, `opencode/archive/COORDINATION.md`, `opencode/archive/R1B_R4_TASK_SPECS.md`, `Docs/PROJECT_MASTER_PLAN.md`, `Docs/SDLC_PLAYBOOK.md`, `Docs/DECISIONS.md`, `Docs/DATA_AND_RETENTION.md`, `Docs/PRODUCT_BLUEPRINT.md`, `Docs/CONNECTING_SCATTERED_INFORMATION.md` and `Docs/RESEARCH_AND_FEASIBILITY.md`.

Both initially failed because the tool reported a usage limit; each completed on its single retry. Neither inspected personal data, ran application code/tests, modified files, retrieved memory or performed external lookup. Public technical checks were performed separately by the parent. The parent checked cited contracts and classified findings; runtime behavior remains unverified.
