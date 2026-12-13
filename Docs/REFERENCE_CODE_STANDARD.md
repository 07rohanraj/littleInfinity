# Reference code standard and reuse plan

**Selected:** 3 December 2026. **Owner:** OpenCode engineering workspace. **Scope:** Code structure and development practice for littleInfinity. Read with the [architecture](ARCHITECTURE_AND_STACK.md), [master plan](PROJECT_MASTER_PLAN.md), and [SDLC playbook](SDLC_PLAYBOOK.md). This selects references; it does not claim a template has been installed or copied into this repository.

## 1. Reference projects and the decision

| Reference | Why it fits | What we use | Boundary |
| --- | --- | --- | --- |
| [FastAPI Full Stack Template](https://github.com/fastapi/full-stack-fastapi-template), primary engineering reference | It demonstrates FastAPI, React/TypeScript/Vite, PostgreSQL, generated frontend API client, Pytest, Playwright, and Docker Compose in one maintained repository. Its [README](https://github.com/fastapi/full-stack-fastapi-template#technology-stack-and-features) and [development guide](https://github.com/fastapi/full-stack-fastapi-template/blob/master/development.md) describe the full-stack workflow. | API router and settings organization, OpenAPI-to-TypeScript generation, reproducible backend/frontend setup, migration/testing/Compose patterns, and small reviewable configuration files. | Its current [backend manifest](https://github.com/fastapi/full-stack-fastapi-template/blob/master/backend/pyproject.toml) requires Python 3.14 and SQLModel; its [frontend manifest](https://github.com/fastapi/full-stack-fastapi-template/blob/master/frontend/package.json) uses Bun/Biome/Tailwind and TanStack Router. Our baseline is Python 3.13, SQLAlchemy/Pydantic, npm, CSS modules and React Router. Adapt conventions; do not replace the approved stack accidentally. |
| [HPI](https://github.com/karlicoss/HPI), importer design reference | It unifies personal data through Python modules and documents [source/module boundaries](https://github.com/karlicoss/HPI/blob/master/doc/MODULE_DESIGN.org). | Keep each source parser isolated, allow a simple source to start in one file and split by category when warranted, and keep the shared interface small. | HPI is a Python personal-data library, not our web app, durable evidence vault, import review, privacy or recovery implementation. Do not import its private configuration conventions or assume its parsers match our exports. |
| [Timelinize](https://github.com/timelinize/timelinize), product behavior reference | It is a local personal timeline with source imports and advises [not modifying input files](https://timelinize.com/docs/importing-data). | Compare import preview, source preservation, and timeline usability during product review. | It uses a different implementation stack and carries an [AGPL-3.0 license](https://github.com/timelinize/timelinize/blob/main/LICENSE). No source-code copying without a separate license/design review. |

**Decision:** Use the FastAPI template as the main *engineering pattern*, HPI as the adapter-boundary pattern, and Timelinize as a product reference. Keep littleInfinity's existing directory ownership and canonical evidence rules. There is no automatic upstream sync. At `PLAT-001`, record the exact upstream revision inspected and the files/patterns adapted; mutable `master` links in this document are research links, not a reproducible dependency pin.

## 2. Structure to follow

The template's separation of backend, frontend, database migration, checks, and deployment maps onto our established paths:

| littleInfinity path | Convention to use |
| --- | --- |
| `backend/src/littleinfinity/api/` | Small versioned route modules; request/response schemas at the API boundary; no export parsing or SQL inside handlers. |
| `backend/src/littleinfinity/domain/` | Framework-independent canonical types and pure identity/time/attribution rules. This is our required extension beyond the generic template. |
| `backend/src/littleinfinity/ingestion/intake/` and `adapters/` | Shared upload/folder reader and registry; one versioned source adapter per verified source format; no source-specific endpoint or database. |
| `backend/src/littleinfinity/ingestion/pipeline/`, `storage/`, `jobs/`, `privacy/` | Explicit import transaction, repository, worker and policy boundaries; migrations in `backend/migrations/`. |
| `apps/web/` | Route-oriented React/TypeScript UI with reusable components, generated API types, explicit loading/empty/error states and CSS modules. |
| `contracts/` and `tests/` | Versioned API/canonical examples and synthetic-only unit, integration and critical journey checks. |
| `deploy/` and `scripts/` | Three-service local Compose release, setup/diagnosis and restore tooling; no public proxy or mail service by default. |

Create files when a work item needs them. Avoid `utils.py`, `helpers.ts`, or a generic `services/` dumping ground; put a rule next to the concept it owns. A source adapter may be one module at first. Split it into a source package only when its verified categories or size justify the split. The shared pipeline accepts typed candidates, never direct calls into `instagram_json.py` from the API or UI.

## 3. Coding rules we adopt

- **Python:** Python 3.13 baseline, `uv` with committed lockfile after scaffold validation, explicit types on public functions and adapter contracts, Pydantic at external boundaries, SQLAlchemy/Alembic for persistence, Ruff format/lint with a small declared rule set adapted from the template's [configuration](https://github.com/fastapi/full-stack-fastapi-template/blob/master/backend/pyproject.toml). Prefer clear domain names, small pure transforms and bounded iterators. Do not copy template SQLModel models into a parallel model layer.
- **TypeScript/React:** strict TypeScript, function components, route-level screens, scoped CSS modules, in-memory server state, and an API client generated from reviewed OpenAPI. Do not hand-maintain competing backend/frontend record shapes. Use one package manager and lockfile; the selected baseline is npm even though the current reference template uses Bun.
- **Data and migrations:** one PostgreSQL schema with source and policy provenance, named constraints, parameterized queries, reviewed Alembic revisions, transaction boundaries and idempotent writes. No schema updates hidden in app startup, and no raw source JSON as the only canonical representation.
- **Security and privacy:** no production passwords or personal data in tracked `.env`; only `.env.example` placeholders. Keep uploads, database files, logs, backups and models outside Git. Do not adopt the template's public SaaS defaults (email flows, first superuser accounts, long-lived JWT browser auth, telemetry, Adminer, public reverse proxy or FastAPI Cloud) for a one-owner loopback product. Use the local session and policy design in our master plan.
- **Verification:** Pytest for domain/adapter and persistence behavior, Vitest for meaningful UI logic, Playwright for critical user journeys, and synthetic-only CI. Run the smallest relevant checks during a task and the broader gate at integration/release. A test must exercise an invariant or plausible failure, including privacy and recovery where applicable.
- **Review:** each work item identifies changed contract, fixture, migration, failure behavior and user-visible state. Record exact commands and results. Keep generated files, local databases, secrets and personal exports out of commits. Read `AGENTS.md` and the relevant current `Docs/` contract before expanding scope.

The official template's [MIT license](https://github.com/fastapi/full-stack-fastapi-template/blob/master/LICENSE) and HPI's [MIT license](https://github.com/karlicoss/HPI/blob/master/LICENSE) permit reuse subject to their notices. For any **actual copied source or substantial configuration**, first record upstream repository/revision/path, local changes and license in a third-party notice, then retain the required copyright/license text in the delivered artifact. Merely learning a structure or workflow does not mean the upstream project has been copied. Review transitive dependency licenses separately when adding packages.

## 4. How OpenCode uses the reference at scaffold time

1. Choose a bounded scaffold slice when useful; preserve the existing Instagram preview and domain work while adding the app foundation.
2. At `PLAT-001`, inspect a fixed upstream revision of the FastAPI template and log the relevant file paths and versions. Compare each candidate file with this document and the selected stack before adapting it.
3. Create the minimal `backend/`, `apps/web/`, migration and local Compose skeleton within our map. Copy only a file that genuinely saves work and passes the license step above; otherwise implement the small compatible equivalent.
4. Pin compatible package/image versions for the target machine. The reference's current Python 3.14/SQLModel/Bun combination is not evidence that our Python 3.13/SQLAlchemy/npm stack has been tested together.
5. Prove one synthetic route, generated client call, migration, API/worker connection, and loopback empty state. Later work orders add the private import pipeline and real screens.

Revisit the reference when a concrete upstream improvement solves a current problem. Adapt deliberately and record evidence for material changes; the reference template does not control OpenCode's task selection.
