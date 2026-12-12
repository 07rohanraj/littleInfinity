# Little Infinity — consolidated architectural assessment

**Review dates:** 6–7 December 2026. **State:** Focused independent architecture audit complete; resolution proposals await discussion. No architecture or implementation changes applied.

**Decision update, 9 December 2026:** Rohan chose immediate use of generated interpretations without per-item confirmation, with rejection triggering reconsideration of dependent conclusions. The M3 discussion table below predates that choice. Rohan prefers deletion to retain only minimal suppression metadata when useful, or to remove everything when explicitly requested; the default and recovery handling remain undecided. See the [decision log](../../DECISIONS.md) and [feature handoff](../../FEATURE_ARCHITECTURE_HANDOFF.md).

## Judgment

Keep the selected modular Python application, React client, PostgreSQL vault, separate durable worker and source adapters. The evidence does not justify replacing the database, adding a graph/vector service, introducing a general agent framework or training a personal model. The main weakness is the gap between stated lifecycle guarantees and the contracts needed to enforce them across changes, retries and recovery.

Eight Major findings need bounded design amendments at the relevant milestones. None is a finding that the project is infeasible; none is a runtime exploit established by testing. The strongest immediate concerns are preserving identity through parser-policy upgrades, binding approval to actual imported bytes, preventing stale workers from undoing deletion, and establishing which deletion history a restore can trust. Later retrieval and interpretation require similarly explicit version and evidence contracts.

The [annotated resolution report](goldfish_review_report.md) contains the full findings, exact proposed wording, evidence references, trade-offs and acceptance cases. All eight are PROPOSE FIX; no changes have been approved or applied. The proposed answer-trust policy and recovery guarantees require owner discussion.

## What remains fixed

The current prompt and [decision log](../../DECISIONS.md) preserve PostgreSQL, source-neutral intake and a modular application. Approved retained knowledge must remain usable after the original input is disconnected; new sources must preserve previous records, corrections and review history. Source evidence, owner corrections and generated interpretations remain distinct. All eleven feature intentions remain in scope, with later stages earning their quality through evaluation. A dedicated contradiction detector, autonomous impersonation and live-account ingestion are not prerequisites.

The older charter and product specification contain superseded stack and implementation-status proposals. They are useful requirements history, not authority to undo the confirmed database or repository direction. `opencode/` notes are status evidence, not architecture decisions. This review does not grant raw-data access, select retained categories, enable cloud processing, spend money, expose a service or delete archives.

## Assessment across the requested areas

| Area | Assessment | Required next evidence or amendment |
| --- | --- | --- |
| Overall architecture | Cohesive responsibilities and a small number of operational components. API/worker separation is justified by durable import and recovery, not merely throughput. | Preserve the shape; make L1–L4 and M1 explicit at their gates. |
| Stack and feasibility | The documented PostgreSQL, Python/API, React and local-embedding path is plausible. Selected public capabilities were checked; the whole installed combination was not. | Resolve the existing isolated-PostgreSQL and real-worker acceptance gates. Measure the actual target machine before claiming the assumed 8 GB profile works. |
| Personal ingestion and normalization | Deterministic adapters, provenance, explicit unknown time, contrasting synthetic sources and reconciliation are appropriate. Read-only input is not immutable; versioned keys alone do not preserve identity. | L1 identity continuity; L2 approved-byte binding. Preserve separate events, snapshots, documents and measurements. |
| Memory extraction and representation | Retained evidence is durable memory; extracted statements and interpretations are derived candidates. Speaker, modality, context, dated validity and correction history are essential. | M1 corpus freshness and M3 explicit support/review states. Evaluate negation, quotation, hypothetical statements and counterevidence before belief/goal claims. |
| Semantic search and graphs | Exact/lexical retrieval first, local embeddings when evaluated, and typed relational edges are proportionate. Graph layout is a view; a graph database is not yet justified. | M2 query/index generation matching; M4 exact spans. Evaluate filtered recall and incorrect identity links. No automatic same-name person merge. |
| Privacy and security | Local-first defaults, session/CSRF controls, archive bounds, current-policy reads and disabled cloud use cover the main boundaries at design level. Their implementation is unverified. | L3 transactional privacy guard; L4 recovery history. Existing host/origin, input rendering, secret handling and adversarial-content tests remain release obligations. |
| Retention and regeneration | The plan correctly separates removable input, durable approved evidence and rebuildable derivatives. It cannot recover fields or media never retained. | Decide retained fields and original-archive policy by source; validate vault-only rebuild and restore. L1/L4 protect continuity and erasure across versions/recovery. |
| Cost and maintainability | One database and no required hosted generation contain service complexity. Operational effort, growing storage and restore/upgrade work remain material. | Measure peak disk/RAM, rebuild time and maintenance effort; budget simultaneous old/new indexes, restore copies and backups. Avoid treating cheap token prices as total cost. |
| New data sources | Structural detection, source-owned mapping and a shared reader/pipeline avoid Instagram coupling. Additive migrations are permitted when a real new concept needs them. | Prove a synthetic document or measurement through the same envelope before freezing persistence. Later inspect a specifically authorized source sample; an open IDE tab is not source permission. |

These assessments reflect the parent synthesis of requirements and completed reviewers. They do not imply every feature has a complete implementation specification.

## Consolidated action and traceability matrix

Original reviewer severity is retained. A milestone gate states when a finding must be closed; it does not convert a Major finding into an EGM Blocker or require all later work now.

| Finding | Priority and affected gate | Proposed resolution | Future verification |
| --- | --- | --- | --- |
| L1 | Major; database/import continuity and first identity-policy upgrade | Stable record IDs plus versioned source-key aliases and explicit reconciliation/suppression compatibility | Reimport changed-key synthetic data; preserve correction and tombstone; hold ambiguous matches |
| L2 | Major; durable import/intake | Bind approval to input digests, generation, versions and retained-field policy; verify protected consumed bytes before effects | Mutate folder input after preview, during processing and before resume |
| L3 | Major; jobs/privacy | Share a PostgreSQL transaction guard between effects and privacy mutation; reject stale ownership/policy | Exercise both delete-versus-commit orderings and a resumed stale worker |
| L4 | Major; backup/restore and G4 | Journal sequence, snapshot position, independent acknowledged recovery checkpoint and explicit unknown-freshness quarantine | Restore intact stale journal; interrupt publication; lose/disconnect latest checkpoint |
| M1 | Major; first corpus-derived insight | Record analysis scope and corpus revision; invalidate on set changes, not just changed positive supports | Import new counterevidence and denominator members without modifying prior supports |
| M2 | Major; R1b semantic retrieval | Bind query vector and searched corpus to one immutable embedding set | Switch equal-dimension incompatible models while query work is queued |
| M3 | Major; optional generation/G7 | Separate mechanical validation, support assessment and human confirmation; choose draft/display policy | Valid citation with unsupported claim, negation, false number, uncertain support, rejected interpretation |
| M4 | Major; exact span reopening | Versioned text locator, declared offset unit and mapping for normalized text | Unicode and normalization round trips through backend and browser |

No raw reviewer finding was dropped. Zoom-out and Inventive Catalyst produced no deficiency IDs; they do not add synthetic zero-finding items to this matrix. No fix was contested simply because the architecture already states the desired outcome: these findings concern the missing transition contracts.

## What can be regenerated

| Operation after input removal | Can be supported from the vault? | Required retained basis and limit |
| --- | --- | --- |
| Rebuild lexical/vector indexes | Yes, for retained eligible content | Exact retained text and metadata, versioned transforms/model manifests; retrieval behavior may change with a new model and must be re-evaluated |
| Recompute counts and insights | Yes, within retained coverage | Supported events/observations, scope, denominator, policy and method; new evidence invalidates old interpretations |
| Re-extract assertions or graph suggestions | Yes, within retained evidence | Speaker/context/time/quotation information and prior review decisions; regenerated candidates are not automatically true |
| Repair a parser's discarded field | Generally no | Requires a retained original or another export containing that field; a clean backup of incomplete evidence cannot repair it |
| Recreate an unretained image or exact original archive | No | Metadata, summaries and vectors cannot reproduce discarded bytes or original formatting |
| Repeat an identical model-generated answer | Not guaranteed | Version tracking makes the method attributable, not perfectly reproducible when models or execution differ |

Recommendation: retain the approved evidence needed for supported features; treat original-archive cleanup as a separate, explicit action after field checks, inbox-disconnect tests and restore. Keeping an encrypted original during the pilot improves repair options but is an owner choice, not a new permanent requirement.

## Technology and cost findings

The [public reference check record](public_reference_checks.md) documents checked sources and limits. PostgreSQL 18 remains within its documented support window; there is no evidence here to reopen the confirmed database choice. [PostgreSQL version policy](https://www.postgresql.org/support/versioning/).

Keep the selected E5 model as an evaluation candidate. Its documented dimensions and token limits match the plan, but model-card language coverage does not prove mixed-language recall on this corpus. Approximate vector filtering needs explicit recall evaluation; exact-vector search remains the simplest reference baseline. [E5 model card](https://huggingface.co/intfloat/multilingual-e5-small), [pgvector filtering](https://github.com/pgvector/pgvector#filtering).

At the rates checked during this review, the existing illustrative 600-answer workload is $0.78 in standard uncached text-token charges for 8,000 input and 1,000 output tokens per answer. This excludes additional validation calls, retries, fees and taxes; it is not a usage forecast. M3's extra model-assessment option would change that workload. The proposed $5 cap remains a proposal and cloud use stays disabled. [Model pricing](https://developers.openai.com/api/docs/models/gpt-6-luna).

100,000 384-dimensional float32 vectors have 153.6 MB of numeric payload alone. Two embedding generations double that payload before indexes, database overhead and text. Media, staged input, backup dumps and isolated restore can dominate space. Measure peak temporary space as well as steady state; do not infer an 8 GB RAM fit from vector payload arithmetic.

For long-term operation, preserve portable approved records, model/tokenizer manifests, versioned schemas, locked dependencies and verified recovery copies. Test upgrades on a restored copy and recheck support after inactivity. Choose a sustainable maintenance cadence and recovery objective with the owner rather than inventing an uptime or recovery-time promise. Backup pruning consumes time and can exclude concurrent backup operations; include it in planning. [restic retention/pruning](https://restic.readthedocs.io/en/stable/060_forget.html).

## Consequential discussion queue

These are questions, not decisions recorded on Rohan's behalf. The first two come directly from the independent findings; the others were already open in project documents.

| Decision | Proposed starting position | Consequence or alternative |
| --- | --- | --- |
| M3: how much trust an immediate generated answer earns | Show generated interpretations as explicit drafts; require human confirmation before promotion to confirmed personal knowledge | Human review before any supported presentation is stricter but slower. An extra model assessor adds cost and remains fallible. |
| L4: deletion while the recovery destination is unavailable | Revoke locally immediately; report independent journal durability and backup erasure as pending separately | If primary storage then fails, unpublished deletion history may be lost. Stronger recovery protection requires an available independent channel before acknowledging that protection. |
| What survives original-archive cleanup | Approved original text, attribution, necessary context/time/provenance; selected media only | Summaries alone cannot support exact quotation or reliable regeneration. Keeping an encrypted archive improves later parser repair but retains more personal data. Clarify whether cleanup is for space, privacy or repository separation. |
| Third-party conversation context | Local context only for explicitly chosen categories; separate it from owner claims and external use | Keeping only owner-authored text reduces retained third-party data but can remove context needed to interpret a statement. Select concrete fields before any real import. |
| Target device/access | Loopback-first until a different operating need is chosen; confirm the actual target OS, RAM and backup media | Phone/remote use while the main machine is off changes hosting, availability, security and cost requirements. |
| Cloud and budget | Disabled; local evidence retrieval remains useful | If enabled later, select provider/categories/budget and review current retention, including caching; `store=false` alone is not zero retention. [Provider data controls](https://developers.openai.com/api/docs/guides/your-data). |
| Second source and first useful discovery | Choose an authorized note/document source that contrasts with activity records; select one concrete evidence-backed question | No source is selected from IDE filenames or assumed availability. A synthetic contract check can precede source permission; real mapping cannot. |

## Review provenance and limits

Four independent native reviewers completed: initial Inventive Catalyst, recovered Skeptical Architect, lifecycle Design Critic and memory Design Critic. Each was launched with `fork_turns: none`; reviewers read explicit files and received no parent conclusions. They share the filesystem and may inherit host instructions, so full instruction-file isolation is not claimed. The [zoom-out report](zoom_out_report.md), [inventive report](inventive_report.md) and [annotated report](goldfish_review_report.md) preserve completion/read coverage and finding provenance.

The original five-stage EGM review was interrupted. Rohan subsequently invoked Resolve. Recovery completed the strategic audit and two focused design critiques to produce the actual findings being resolved. The standalone comprehension, structural/style, intermediate zoom-out and implementation-readiness rubrics were **not run**. This document consolidates the completed focused architecture audits; it does not claim completion or convergence of the originally planned five-stage pipeline. Three recovery calls initially hit a tool-reported usage limit and each completed on its one retry. The first interrupted zoom-out's tentative comments are not counted as findings.

The parent read the governing documents, charter/decisions, product and original planning specification, architecture, retention, recovery, research, relevant task briefs and OpenCode handoff context. Public capabilities were checked separately. Narrow source searches by the zoom-out reviewer established reuse candidates only. No raw personal data was read, no application code was changed or executed, no tests/builds/installs/migrations/benchmarks/provider calls ran, and no release gate was marked passed. All application-state statements rely on documented handoffs, not a fresh implementation audit.

Only review artifacts under this folder were written. Existing uncommitted work and confirmed requirements are preserved. Resolution remains open until Rohan accepts, rejects or revises the proposed edits.
