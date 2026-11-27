# Research, Cost, and Long-Term Feasibility

Research date: 2026-11-27  
Status: Evidence-informed recommendation awaiting approval. No real-data benchmark or installation test has been performed.

## Research method

Read the project's current specification and charter, official project documentation, model cards, pricing and lifecycle documentation, and GitHub repository metadata. The comparisons below are our assessment of fit, not claims from a vendor that littleInfinity is already supported.

A repository's pushed_at timestamp is a limited activity signal. It does not prove a release is reliable, supported indefinitely, or abandoned. The dates below were retrieved from GitHub's repository API; all four repositories were unarchived.

## Related projects

| Project | Verified scope and useful idea | Fit assessment / recommendation | License metadata; last push observed (UTC) |
| --- | --- | --- | --- |
| [Timelinize](https://github.com/timelinize/timelinize) | Local personal archives organized on a unified timeline; portable stored data and source importers | Closest archive/timeline reference. Learn from its importer boundaries and retained evidence. Its data-preparation docs warn that originals should be kept while development is unstable; adopting it does not solve our removable-import promise automatically | AGPL-3.0; 2026-05-22 |
| [HPI](https://github.com/karlicoss/HPI) | Python modules expose personal data through usable types, hiding parsing details | Strong reference for adapters, normalization, and source-specific error handling. Evaluate individual reusable parsers where formats match; it is not our full product UI or insight/review system | MIT; 2026-11-26 |
| [Khoj](https://github.com/khoj-ai/khoj) | Self-hostable personal AI with document search and local/online model support | Useful interaction and retrieval reference. Its documented scope does not establish our event semantics, import reconciliation, or source-removal guarantees. Do not fork its full application as the starting architecture | AGPL-3.0; 2026-08-02 |
| [Mem0](https://github.com/mem0ai/mem0) | Personalization and memory infrastructure with library, self-hosted, and hosted modes | Useful memory extraction/update ideas. We need exact historical evidence and observable deletions; do not make extracted memories our sole source of truth or add this framework by default | Apache-2.0; 2026-11-25 |

Additional primary references: [Timelinize data preparation](https://timelinize.com/docs/data-preparation), [Timelinize imports](https://timelinize.com/docs/importing-data), [Mem0 open-source configuration](https://github.com/mem0ai/mem0/blob/main/docs/open-source/overview.mdx).

**Build/reuse recommendation:** implement a small application around established libraries. Reuse an individual parser only after format, license, and regression-test checks. No code from these projects has been copied. Keep our canonical records, permissions, evidence, and evaluations independent of any memory framework.

## Architecture evidence and judgments

- [PostgreSQL version policy](https://www.postgresql.org/support/versioning/) lists PostgreSQL 18 as supported through 2030-11-14. Select it over a newly released major to reduce early compatibility churn.
- [pgvector](https://github.com/pgvector/pgvector) documents exact and approximate vector search, combining it with PostgreSQL full-text search, and PostgreSQL 18 image tags. Select one database for both record and retrieval storage.
- [SQLite guidance](https://www.sqlite.org/whentouse.html) supports its strong local-application role. It remains a credible alternative; our PostgreSQL choice is based on combined query needs and worker/API concurrency, not a claim that SQLite cannot store a personal archive.
- [FastAPI background-task guidance](https://fastapi.tiangolo.com/tutorial/background-tasks/) distinguishes simple post-response work from heavy background computation. Long imports need a separate, durable worker rather than untracked in-process tasks.
- [PostgreSQL SELECT](https://www.postgresql.org/docs/18/sql-select.html) describes SKIP LOCKED for queue-like tables. We still have to implement leases, retries, and idempotency.
- [React's Vite guidance](https://react.dev/learn/build-a-react-app-from-scratch) makes the responsibilities of a standalone frontend explicit. For our local app, the simpler deployment is worth handling routing and server-state fetching directly.
- [SQLAlchemy 2.1](https://docs.sqlalchemy.org/en/21/), [Alembic](https://alembic.sqlalchemy.org/en/latest/), and [Pydantic](https://docs.pydantic.dev/latest/) are the proposed persistence, migration, and validation tools.

These sources establish available capabilities. They do not benchmark our complete stack on the owner's machine.

## Local model selection

Use [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) as the initial embedding candidate. Its model card specifies 384-dimensional embeddings and a 512-token limit, with multilingual coverage and an MIT license. Its documented language coverage does not prove good Hindi/English code-switching retrieval in our corpus.

[Sentence Transformers](https://www.sbert.net/docs/installation.html) supports local inference; its [efficiency guidance](https://www.sbert.net/docs/sentence_transformer/usage/efficiency.html) describes PyTorch, ONNX, and OpenVINO backends. Begin with the simpler CPU backend and evaluate optimization only if measurement warrants it. Persist model/tokenizer revisions and chunking configuration. A model change requires a new embedding set; do not mix vectors from incompatible models.

The initial recommendation is about ease of deployment and portability, not a claim to be the best currently available embedding model. A small reference-query evaluation decides whether it is adequate.

## Generation choice and deprecation finding

[OpenAI's deprecation page](https://developers.openai.com/api/docs/deprecations) currently schedules GPT-5 mini for shutdown on 2026-12-11 and GPT-4.1 mini on 2027-01-14. Those familiar inexpensive choices are unsuitable as our new baseline.

Recommend optional [gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna) through the Responses API, initially with reasoning effort none and bounded outputs for grounded Q&A. Its use still depends on the reference-answer evaluation. [gpt-6.1-terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) is a possible explicitly selected quality comparison, not an automatic fallback.

All generation goes through our small provider interface. Store source knowledge locally. If a model disappears, search remains available; a replacement is evaluated and configured without reimporting the complete archive.

## Cost model

No paid hosting, managed database, or embedding API is required for the recommended local baseline. Electricity, disk capacity, backup media, and maintenance time still have costs. We have not measured import runtime or purchased anything.

Official standard text-token rates retrieved on the research date:

| Model | Input per million tokens | Output per million tokens | Role |
| --- | ---: | ---: | --- |
| gpt-6-luna | $0.10 | $0.50 | Optional baseline |
| gpt-6.1-terra | $1.00 | $5.00 | Optional comparison only |

Rates come from the linked model pages. Scenario arithmetic below assumes uncached input and billed output, with no tools, cache-write charges, long-context multipliers, regional premiums, taxes, retries, or other provider fees. Reasoning tokens count in billed output when used. These are workload scenarios, not observed bills.

**Cost = input_tokens / 1,000,000 × input_rate + billed_output_tokens / 1,000,000 × output_rate.**

| Illustrative workload | Calculation using Luna | Estimated text-token cost |
| --- | --- | ---: |
| One ordinary answer: 8,000 input + 1,000 output | 0.008 × 0.10 + 0.001 × 0.50 | $0.0013 |
| 600 ordinary answers/month | 600 × $0.0013 | $0.78 |
| 600 larger answers: 20,000 input + 2,000 output each | 600 × (0.02 × 0.10 + 0.002 × 0.50) | $1.80 |
| Optional import enrichment: 10 million input + 1 million output | 10 × 0.10 + 1 × 0.50 | $1.50 |
| 600 ordinary answers using Terra | 600 × (0.008 × 1.00 + 0.001 × 5.00) | $7.80 |

The fourth row is a sensitivity example, not a plan to process the archive with an LLM. Baseline parsing and embeddings are local. Generate insights on demand or in explicitly previewed batches; don't send every event for an interpretation.

Propose a $5/month app-controlled usage limit when cloud processing is enabled, with an 80% warning. The app reserves a conservative request budget before dispatch, includes allowed retry costs, persists usage, and stops if cost information is unknown or the limit would be exceeded. No background bulk job or model escalation silently bypasses the cap.

This controls requests sent by this application. It cannot guarantee the provider's total invoice when other clients use the key, provider pricing changes, or charges are reported late. Check provider usage and keep the default provider disabled until configured.

## Storage and hardware

A 384-dimensional float32 vector has 1,536 bytes of numeric payload. At 100,000 chunks that is about 153.6 MB; at 1,000,000 chunks it is about 1.536 GB. Database rows, indexes, text, backups, and media add to this. Event count and chunk count are not interchangeable.

Assume an 8 GB RAM Linux laptop for the initial profile, pending actual machine checks. Favor CPU inference, one heavy worker, streaming, and small batches. Reserve space for incoming compressed files, bounded extraction, retained records/media, database growth, and one complete backup before allowing a large import. Do not use “2 GB archive parts” as a total-size estimate.

The test must report observed peak memory, free-space consumption, records/second, retrieval latency, and any swapping. If resource targets fail, first reduce concurrency/batch sizes or disable optional indexing. A larger machine or database redesign is a later evidence-based choice, not an upfront purchase recommendation.

## Longevity and restart strategy

| Component | Current evidence | Planned protection |
| --- | --- | --- |
| Python 3.13 | [Python lifecycle](https://devguide.python.org/versions/) lists security support to October 2029 | Isolated environment; retain lockfile; plan an upgrade before support ends |
| Node 24 | [Node schedule](https://github.com/nodejs/Release/blob/main/schedule.json) lists support to 2028-04-30 | Build dependency only in release mode; update before end of support |
| PostgreSQL 18 | Supported to 2030-11-14 | Apply minor fixes; test major migration using a restored copy |
| Frontend/backend libraries | No permanent compatibility guarantee | Exact release locks, a known-good image, synthetic regression suite |
| Local embedding model | Downloadable versioned artifact | Keep model/tokenizer files and checksums; preserve source text for reindexing |
| Hosted generation | Models can retire | Provider interface, dated pricing config, regression questions, local search fallback |
| Export formats | No immutable schema promise | Versioned source adapters and real sample fixtures kept private |
| Personal data | Cannot be recovered from missing evidence | Verified encrypted backups plus portable versioned exports |

Do not expect a year-old online stack to remain secure without updates. The practical promise is recoverability, clear upgrade steps, and no permanent dependency on a particular cloud model.

## Feasibility verdict

**Recommended to proceed with the scoped foundation after approval.** Historical import, search, timeline, and descriptive discovery have a concrete implementation path using existing components. The larger interpretation features are plausible but must earn reliability through evidence and evaluation. A faithful digital replica is not a deliverable we can guarantee.

Unknowns that genuinely need samples or execution: actual export schemas/volume, complete dependency compatibility, memory/latency, multilingual retrieval quality, assertion accuracy, and real monthly usage. Nothing in the proposal presents those checks as already passed.

## Additional implementation references

- [Vite](https://vite.dev/guide/)
- [React Router](https://reactrouter.com/start/declarative/installation)
- [TanStack Query](https://tanstack.com/query/latest/docs/framework/react/overview)
- [Cytoscape.js repository](https://github.com/cytoscape/cytoscape.js) — used because its separate documentation site was unavailable through the research tool
- [uv lock/sync behavior](https://docs.astral.sh/uv/concepts/projects/sync/)
- [Docker Compose](https://docs.docker.com/compose/intro/features-uses/)
- [PostgreSQL logical backup](https://www.postgresql.org/docs/18/app-pgdump.html)
- [restic encrypted repository format](https://restic.readthedocs.io/en/stable/100_references.html)
- [restic snapshot removal and pruning](https://restic.readthedocs.io/en/stable/060_forget.html)
- [OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data)

Source availability, pricing, and support dates are point-in-time observations. Recheck affected references when enabling a provider, installing the stack, or making a release.
