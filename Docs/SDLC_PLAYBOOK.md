# littleInfinity software delivery playbook

**Prepared:** 3 December 2026. **Status:** Working delivery standard for synthetic development and later approved releases. Read with the [master plan](PROJECT_MASTER_PLAN.md). Rohan has authorized ordinary local development setup and dependencies; personal-data processing, spending, Git history changes, external deployment and publication retain their own decisions.

## 1. Roles and working agreement

| Role | Accountable for | Handoff |
| --- | --- | --- |
| Rohan, product owner | User value, acceptable retained information, device access, external AI/cost policy, release acceptance and any archive cleanup | Gives a decision on a concrete proposal with visible consequences |
| Codex, planning/review partner | Complex architecture, contracts, risk review and suggested work | Maintains `Codex/` plans and offers corrections after reviewing evidence |
| OpenCode, implementation agent | Selects and builds useful slices, makes routine design choices, checks code and records progress | Updates `opencode/WORK_LOG.md` and `opencode/HANDOFF.json`; can continue without Codex assignment or review |

One bounded change is active per agent workspace. OpenCode can select useful work on its own and solve ordinary setup needs without a Codex prompt. Handoff flags are progress signals; review needs actual code, output and checks. A CLI session ending does not automatically restart itself. Personal-data, spending and release choices remain Rohan's.

## 2. Lifecycle for each feature or work package

| Stage | Required artifact or action | Exit question |
| --- | --- | --- |
| Discover | User problem, source/data evidence, existing project/library check, privacy class, alternatives | Is this useful and feasible with known data? |
| Specify | Work item with scope, behavior, API/data contract, acceptance examples, constraints, dependencies and rollback | Can another implementer tell exactly what done means? |
| Design | Component boundary, migration/change impact, failure modes, threat and recovery notes; ADR for a consequential change | Does this fit the master architecture without hidden coupling? |
| Build | Small code/fixture/docs change in the established path; version contract/policy changes | Is the change isolated, reviewable and reversible? |
| Verify | Focused unit/contract checks, then integration/security/e2e as the change requires; record exact commands/results | Does evidence cover behavior and a meaningful failure case? |
| Review | Codex compares deliverable with acceptance criteria and privacy/evidence rules; files reviewed, not just handoff text | Are claims supported, and are corrections needed? |
| Release | Only after release gate: lockfiles, migrations, backup/restore, smoke checks, version manifest and explicit deployment authority | Can the owner recover and trust the release? |
| Observe and learn | Redacted diagnostics, user feedback, measured latency/coverage, defect classification | Did the feature help, and what should change next? |

This is an iterative SDLC: each phase produces a usable, checkable increment. The architecture fixes responsibility boundaries; source mappings and indexes can evolve under version control. A stage may be revisited on new evidence. “We planned everything” is not a substitute for testing uninspected exports or user experience.

## 3. Work-item template and state

Every backlog item or independent `OC-` task should state: **ID; user outcome; current evidence; scope and non-scope; dependency IDs; data classification; files/modules likely touched; exact contract changes; normal/empty/error flows; acceptance examples; focused checks; migration and rollback effect; unresolved decision; reviewer.** A large item is split before implementation when it spans unrelated boundaries or cannot be reviewed as one change.

Possible state sequence: `planned → working → ready_for_review → accepted` or `changes_requested`; `blocked` records a specific obstacle but does not prevent other work. “Ready for review” does not mean safe for real data. The work log records delivered tasks even after the single `HANDOFF.json` flag moves to a newer task. Codex may record an independent review; OpenCode does not wait for that review to continue.

**Definition of ready:** the work is bounded, prerequisites are met, synthetic fixtures exist or can be created, data permissions are known, and acceptance conditions include at least one adverse case. If a required product/privacy decision is open, the synthetic part may proceed but the real-data part is blocked.

**Definition of done:** behavior matches a versioned contract; all affected normal/error/edge cases pass focused tests; no raw personal data enters Git/logs/screenshots; docs and generated types reflect the change; a reviewer has accepted the deliverable; deployment/migration effects and rollback are stated. A release has additional gates in section 6.

## 4. Design, contracts and traceability

- Link each work package to a requirement (`F01`–`F11` or foundation requirement), a component, source category, risk, and acceptance test. Keep a small traceability table in the task or release report rather than a second large spreadsheet.
- API request/response schemas are validated in Python and emitted as OpenAPI; generate TypeScript definitions from that checked document. Contract fixtures cover null/unknown states, pagination, and error codes. Never maintain an unrelated hand-written frontend shape.
- Canonical schemas, source adapters, transformation rules, policy rules, and models are versioned independently. Old import batches keep their original versions. A schema migration does not retroactively assert new interpretation of old evidence.
- Migration files are reviewed line by line, including constraints/indexes, downgrade or restore plan and data conversion. [Alembic's documentation](https://alembic.sqlalchemy.org/en/latest/autogenerate.html) says autogeneration is not a complete migration design.
- For substantial decisions, write an ADR in `Docs/DECISIONS.md` or a linked dated decision file: context, options, chosen approach, evidence, rejected alternatives, consequences, validation and revisit trigger. Do not mark a proposal confirmed before Rohan chooses when it concerns personal data, cost or access.
- Exact versions and checksums belong in lockfiles and release manifests once installed. Re-evaluate patch versions and advisories before each release, not by changing the major architecture every week.

## 5. Verification strategy

| Layer | When | Minimum meaningful cases |
| --- | --- | --- |
| Unit | Each rule change | Time precision, identity collisions, role attribution, path containment, policy decisions and count equations |
| Adapter/contract | Each format/API change | Synthetic ordinary, malformed, missing, duplicate, unexpected field and version cases; no raw-content diagnostics |
| Persistence integration | Schema/import/retrieval work | Fresh migrate and rollback/restore, batch replay, conflict, transaction interruption, FK/unique constraint behavior, inbox disconnected |
| Security/privacy | Boundary or policy change | Unauthorized session, CSRF, unsafe archive/media path, overlarge input, exclusion/deletion across search/cache/jobs/backup restore |
| End to end | User journey completion | Import review → approved import → saved search → evidence; alias correction → scoped text search; backup → isolated restore |
| Performance/capacity | Before accepting real scale or release | Declared hardware/data size, peak memory, disk growth, throughput, p50/p95 latency, cancellation and no swapping assumption |
| Evidence quality | Before insight/AI release | Reference questions with expected evidence, unsupported questions, attribution, count denominators, citation support and human review |

Use synthetic fixtures in Git. Private approved real-sample checks, when authorized, stay outside Git and produce only redacted measurements in documentation. Run narrow checks during development; broaden at integration and release gates. Do not add a test merely because a line of code changed—test an invariant or a plausible failure. Report unrun checks. The first proposed reference set is 30 diverse questions; deterministic expected results must pass. Semantic top-10 recall of at least 90% for clearly answerable cases is a proposed threshold, not a measured result, and does not replace citation-support review.

The quality report for a phase contains: scope and versions; exact commands/environment; pass/fail and skipped checks; reconciliation equations; sample selection; measured resources; known defects; privacy/retention decision state; reviewer; go/no-go. Keep raw personal content out of that report.

## 6. Release gates

| Gate | Required proof | Stop condition |
| --- | --- | --- |
| G0: design | Selected architecture, field policy, local operating mode, threat/failure review | Owner-dependent retention/access/cloud decision being silently assumed |
| G1: reproducible runtime | Locked Python/Node dependencies; exact runtime versions; no secrets/data in repo; fresh synthetic startup | Local machine cannot run the selected stack or lockfiles are unreproducible |
| G2: preview integrity | All selected files accounted for; row ledgers balance; independent verifier and complete output generation | Unknown selected-file counts hidden, inconsistent set or raw data leaked |
| G3: durable import | Isolated migration and rollback/restore; idempotent reimport; field-level evidence checks; inbox-disconnect retrieval | Source-only evidence link, overwrite of correction, unreviewed conflict or nonresumable job |
| G4: privacy/recovery | Local session security, filters, correction/exclusion/deletion, backup and isolated restore, current deletion journal | Deleted/excluded content still queryable, unverified backup or missing journal |
| G5: useful pilot | Saved library, exact search, timeline, real UI states, measured latency and Rohan review | Only synthetic mockup, incorrect authorship/coverage or empty feature usefulness |
| G6: R1a | Second contrasting authorized source, cross-source contract, one defensible insight and accepted end-to-end report | One-source pilot presented as cross-source product |
| G7: optional AI/later release | Explicit permitted scope/cost, bounded evidence, citation review, provider retention check and local fallback | Any unapproved personal data leaving device or unsupported generated claim shown as fact |

Do not make “tests pass” the sole release criterion. A parser can pass its fixtures yet omit a real field; a backup can succeed yet be unrestorable; a valid citation ID can fail to support the sentence. Field-level inspection and restore/evidence review close those gaps. No automatic archive cleanup follows any gate.

## 7. Secure development and operations

Use [NIST SSDF](https://csrc.nist.gov/pubs/sp/800/218/final) as the process reference and a scoped checklist from [OWASP ASVS 5.0](https://asvs.owasp.org/) for the web/API boundary. For this project the minimum controls are: dependency and secret review; input/path/resource limits; same-origin auth and CSRF; parameterized queries; policy checks before and after long work; redacted errors/logs; backup key separation; migration/restore rehearsals; and explicit response to a discovered flaw. These standards guide tests but do not certify the product automatically.

Record a threat note for each new trust boundary: untrusted export → parser; browser → API; API/worker → vault; vault → backup; approved excerpts → optional provider. For each note list attacker/error source, data at risk, mitigation, failure behavior and test. An incident involving accidental private-data exposure stops further processing of that data, preserves redacted diagnostics, removes affected generated artifacts where safe, and prompts a scoped review of Git, logs, backups and external-provider state. Do not include personal text in an issue or work log.

## 8. Change and release management

Current agent collaboration is file/work-log based. Branch, commit, push, PR, deployment and publication remain separate actions requiring their applicable authorization. When a Git review workflow is established, use small changes, a concise review description, synthetic-only CI and explicit reviewer sign-off; no self-approved release of privacy-critical work.

An accepted release records Git revision, schema version, parser/policy versions, dependency locks, image digests, model/tokenizer revision, migration state, backup ID and reference-check result. Store personal data and secrets outside the artifact. Before upgrade, take and verify a backup, rehearse migration on a restored copy, then apply with an explicit rollback/restore decision. Security patches update lockfiles and run relevant checks; a library major change or database swap requires an ADR and compatibility test.

After a long pause: restore a known-good backup in isolation, verify deletion journal, check support/security status, migrate a copy, run core reference/privacy tests, then open local access. Provider functions remain disabled until separately rechecked. Do not promise a date for completion until the target machine, second source, and retention choices are known.

## 9. Governance of unresolved choices

Codex prepares a concrete option table and recommendation for each Rohan decision, including user effect, privacy/storage/cost consequence and reversible fallback. Rohan chooses once the proposal is reviewable; the answer is written to `Docs/DECISIONS.md` and linked from affected work. Until then use conservative synthetic defaults. OpenCode may continue independent tasks that do not depend on the unresolved choice.

At present the open personal choices are: retained message/comment/third-party text and copied media; purpose/timing of archive removal; laptop-only versus remote access; optional cloud AI and spending; and second source. Ordinary local runtime installation is authorized. These open choices do not stop synthetic development or independent product work.
