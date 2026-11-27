# Architecture, Stack, and Interfaces

Date: 2026-11-27  
Status: Recommended baseline awaiting approval; compatibility and performance tests have not run.

## Application shape

Use one modular Python application with two entry points: an API process and a durable worker process. Both share domain rules, adapters, schemas, and database access. A React client supplies the UI. PostgreSQL holds canonical data, evidence, relationships, job state, and retrieval indexes.

```mermaid
flowchart TD
    UI["React interface"] --> API["Python API"]
    API --> DB["PostgreSQL and pgvector"]
    IN["Import inbox"] --> W["Python worker"]
    W --> DB
    W --> M["Private media and model files"]
    API --> G["Optional generation provider"]
```

The UI talks only to the API. The provider receives only explicitly permitted evidence selected by the API. The worker reads inbox data and copies approved evidence into the vault. There is no permanent dependency on inbox paths.

## Recommended stack

| Layer | Choice | Rationale |
| --- | --- | --- |
| Web UI | React 19, TypeScript, Vite 8, CSS modules | Local interactive application; static build served by the API |
| Routing / server state | React Router and TanStack Query | Explicit routes and controlled loading, retry, and invalidation behavior |
| Backend | Python 3.13, FastAPI, Uvicorn | One language for APIs, data processing, and local embedding integration |
| Contracts | Pydantic and generated OpenAPI/JSON Schema | Validate adapter and API boundaries; generate TypeScript types |
| Database | PostgreSQL 18 | Transactions, JSONB extensions, SQL aggregates, and typed relationships |
| Meaning-based retrieval | pgvector 0.8.7 baseline | Shares the same persistence and permissions boundary as evidence |
| Persistence / migration | SQLAlchemy 2.1, psycopg 3, Alembic | Explicit transactional code and versioned schema upgrades |
| Local embeddings | intfloat/multilingual-e5-small through Sentence Transformers, CPU inference | Multilingual candidate with manageable vector size; evaluate Hindi/English/mixed-language quality |
| Generation | OpenAI Responses adapter, gpt-6-luna, optional | A replaceable, currently available economical model; disabled until configured and permitted |
| Jobs | PostgreSQL job table and one Python worker | Lease, checkpoint, cancellation, and retries with one infrastructure store |
| Release runtime | Docker Engine + Compose on Linux | API, worker, and database services described together |
| Development | uv + uv.lock; Node 24 LTS + npm lockfile | Isolated Python environment and reproducible frontend installs |
| Quality | pytest, Ruff, TypeScript checks, Vitest, and Playwright for critical flows | Test behavior and contracts, not implementation trivia |
| Backup | PostgreSQL logical dump plus selected files, encrypted with restic | Recovery independent of a live database volume |
| R2 graph display | Cytoscape.js behind a view adapter | Bounded graph presentation; graph data remains ordinary relational records |

Version families reflect the researched baseline. Freeze exact compatible patches, package hashes, image digests, model revision, and tokenizer revision in the scaffold. No floating latest tags in a released setup. The source references and lifecycle checks are in [research](RESEARCH_AND_FEASIBILITY.md).

React's documentation notes the additional routing/data-fetching responsibilities of a Vite application. We accept them for this local app; no server-rendered public website is required.

## Why these alternatives were not selected

| Alternative | Benefit | Reason to defer |
| --- | --- | --- |
| SQLite | Simple local deployment; WAL supports concurrent readers and a writer | PostgreSQL remains preferred for the selected integrated relational/text/vector path; an API and one worker alone do not rule out SQLite. Revisit only if operating requirements or measured overhead justify a change |
| Node API plus Python service | Uses existing Node experience | Duplicates backend contracts, runtime management, and error handling; Python covers the data-heavy core directly |
| Separate graph database | Rich graph traversal | Current neighborhood exploration fits typed SQL edges; introduce it only for measured unsupported query needs |
| Dedicated vector server | Independent vector scaling | Adds another sensitive store to migrate, back up, filter, and delete |
| Redis/Celery at launch | Established distributed job tooling | One worker and a durable database queue meet the initial need; re-evaluate when multiple independent workers or scheduling requirements justify it |
| Mandatory local generative model | Full offline narrative generation | Quality and response time on the assumed modest hardware are unverified; offline retrieval must work regardless |
| Fine-tuned personal model | Potential style/task adaptation | Does not replace exact, updateable evidence; adds training and deletion complexity |
| Large agent orchestration framework | Many prebuilt integrations | A bounded retrieval/generation pipeline needs explicit calls and auditability first |

These are engineering judgments for this project, not claims that the alternatives are generally unsuitable.

## Data and query flow

Parsing, dates, identity rules, numerical aggregation, and reconciliation use deterministic code. AI is reserved for tasks that need language interpretation.

1. Apply source/date/author/privacy constraints.
2. Query lexical candidates and request a local query embedding.
3. Retrieve semantic candidates within the same allowed scope.
4. Combine rankings using reciprocal rank fusion, deduplicate chunks, and retain source context.
5. Obtain numerical results through validated SQL query functions.
6. If generation is enabled, send bounded approved evidence and metrics; require structured claim/evidence references.
7. Validate citation IDs, permissions, and time scope; render direct evidence separately from interpretation.

Do not execute SQL or arbitrary tools proposed by a model. Unsupported questions receive an evidence limitation. No general autonomous agent is needed.

## Separate corpus analysis from evidence retrieval

A top-k retrieval result is a relevance sample, not a census of a life. Questions about totals, long-term trends, or changing interests use a declared analysis scope and deterministic aggregation over eligible records. Where topic classification or extraction is partial, expose analyzed/eligible counts, source coverage, exclusions, and the method version. Retrieved examples illustrate a result; they do not by themselves establish its completeness or statistical meaning.

Keep source-origin evidence, owner corrections, generated claims, and quoted/copied material distinguishable. Store dependencies from each derived object to its inputs. Never promote generated output or repeated copies into independent corroboration. New evidence or a policy change invalidates affected outputs; preserve corrections and review history.

## Embedding and search defaults

The selected E5 model uses 384-dimensional vectors and a 512-token input limit. Begin with chunks of at most 450 model tokens including practical prefix allowance, approximately 50-token overlap when splitting long text, and sentence/message-aware boundaries. Preserve original character offsets. Use the model's query/passage prefixes and normalize embeddings.

Short independent actions remain separate records. Long documents may have multiple retrieval chunks, but those chunks do not become additional events. Repeated watches can share the content embedding while preserving separate occurrences.

Start with exact vector queries for correctness. Add a measured HNSW index when actual latency warrants it; test recall under source/date/privacy filters before switching. Keep keyword search operational when the model is missing or indexing is incomplete. Use an English lexical configuration for confidently English text and a simple configuration otherwise; multilingual embeddings supplement rather than guarantee mixed-language quality.

One worker owns the resident embedding model. It prioritizes short query-embedding tasks between bounded import/enrichment batches. If it is busy or unavailable, return lexical results with a visible semantic-search status instead of blocking indefinitely. Start with one heavy task, small batches, and limited CPU threads.

## Job reliability

Store job type, state, scope, policy revision, idempotency key, checkpoint, lease expiration, heartbeat, attempt count, and redacted error code. Claim work transactionally, commit the lease before processing, and renew it while running.

Retry only retryable failures with backoff. Checkpoints advance with persisted effects; expired leases can be reclaimed. At-least-once execution is expected, so every write is idempotent. Cancellation is cooperative between bounded units. Deletion invalidates pending jobs.

PostgreSQL documents SKIP LOCKED for queue-like access. This is an implementation basis, not a claim that a job system is provided automatically by the database.

## Repository plan

| Path | Responsibility |
| --- | --- |
| Docs/ | Decisions, architecture, research, user/operational guidance |
| apps/web/ | React UI, routes, components, styles, generated API types |
| backend/src/littleinfinity/api/ | Routes, auth, validation, response boundaries |
| backend/src/littleinfinity/domain/ | Canonical types, identity, time, attribution, and policy rules |
| backend/src/littleinfinity/ingestion/adapters/ | Source detection and parsing |
| backend/src/littleinfinity/ingestion/pipeline/ | Validation, reconciliation, and checkpoints |
| backend/src/littleinfinity/storage/ | Database mappings, repositories, evidence, and file references |
| backend/src/littleinfinity/retrieval/ | Lexical/vector queries and ranking |
| backend/src/littleinfinity/intelligence/ | Provider adapter, extraction, insights, and evaluations |
| backend/src/littleinfinity/jobs/ | Durable worker and job handlers |
| backend/src/littleinfinity/privacy/ | Exclusion, deletion, and provenance dependencies |
| backend/migrations/ | Alembic migrations |
| contracts/ | Generated schemas and versioned examples |
| tests/fixtures/synthetic/ | Synthetic exports and expected outputs only |
| tests/integration/ and tests/e2e/ | Shared persistence and critical user-flow checks |
| deploy/ | Dockerfiles, Compose, release manifests |
| scripts/ | Setup, diagnosis, backup, restore, and integrity checks |
| .github/workflows/ | Synthetic-only CI; no personal data or production credentials |

Do not create placeholders for every advanced feature before its phase. Keep one backend package and separate modules rather than independent microservices.

## External contracts

| Interface | Contract |
| --- | --- |
| Adapter | detect → preview → stream source records + diagnostics; no UI/provider dependency |
| Canonical schema | Versioned discriminated types with source IDs, time precision, evidence IDs, and privacy metadata |
| Retrieval | Query + filters + permission revision → ranked evidence, coverage, and retrieval status |
| Generation | Question + permitted evidence + computed metrics + budget → claims with references, usage, and provider metadata |
| Import API | /api/v1/imports; preview before run; progress, cancellation, retry, and reconciliation |
| Evidence API | /api/v1/records and /api/v1/evidence; retained material served under current policy |
| Exploration API | /api/v1/search, /timeline, /insights, and /chat; cursor pagination and bounded results |
| Control API | /api/v1/sources, /settings, /deletions, /backups; explicit affected-scope previews |

App configuration contains placeholders only. Secrets stay outside Git. Use one local owner login, an Argon2id-hashed passphrase, same-origin session cookies and CSRF protection, loopback binding, and no database port published by default. Configure TanStack Query for in-memory state only and clear it on logout or permission changes. Do not persist personal responses in browser localStorage or diagnostics; sensitive responses use no-store caching.

## Deployment and resource gate

Release mode builds the frontend once and serves its static assets from the API. Node is a development/build dependency, not another permanent backend service. Compose runs three services: API, worker, PostgreSQL.

The 8 GB CPU-first profile is an assumption to test. Initial targets are roughly 1 GB for database, 2 GB for the worker, and 512 MB for the API, leaving headroom for the browser/OS. These are tuning targets, not observed consumption or guaranteed bounds. Start with conservative memory settings, one heavy job, and monitoring. If the complete workload swaps persistently or is unusable, reduce batches/concurrency before proposing a larger machine or a revised storage design.
