# Scaffold Runtime Plan

Date: 2026-11-29  
Status: `S2A-001` deliverable; `S2B-001` tool acquisition was attempted and is recorded in section 7. No tool was installed, no application code was created, and the architecture baseline is unchanged.

## 1. Local runtime inventory

All version/path checks were read-only. No credentials, `Data/`, or personal directory contents were inspected.

| Tool | Observed on this Windows machine | Interpretation |
| --- | --- | --- |
| Python | `python --version` and `python3 --version` → `Python 3.12.10`. `python` resolves to `C:\Users\rohan.raj.AXCEND\AppData\Local\Programs\Python\Python312\python.exe`; `py -0` reports only ` -V:3.12 *        Python 3.12 (64-bit)`. `py -3.13 --version` returns `No suitable Python runtime found`. Registry metadata advertises Python `3.13.7` and launcher `3.13.7150.0`, but that is not a usable interpreter here. `C:\Program Files\Python313\python.exe` and `C:\Program Files\Python312\python.exe` do not exist. | Python 3.12.10 is available. Python 3.13 is registered but unusable through PATH or `py`; do not claim it is installed/usable merely from registry metadata. |
| Node / npm | `node --version` → `v22.16.0`; `npm --version` → `10.9.2`; both resolve under `C:\Program Files\nodejs\`. No Node 24 was found by PATH, launcher, or checked standard-location probes. | Node 22.16.0/npm 10.9.2 are available. Node 24 is absent from PATH and was not identified as usable. |
| `uv` | `uv --version` → unavailable; resolution probe → `NOT_FOUND_ON_PATH`. No version could be obtained. | `uv` is absent from PATH. This does not prove absence from unsearched user-local locations, but no usable `uv` was established. |
| Docker | `docker --version` → `Docker version 29.7.2, build a7dcaa6`; `docker compose version` → `Docker Compose version v5.5.0`; CLI resolves to `C:\Program Files\Docker\Docker\resources\bin\docker.exe`. Docker Desktop is installed. Daemon check fails: `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.` | CLI and Compose plugin are present; daemon is not reachable. Not a blocker for S2b because containers are deferred. |
| PostgreSQL / `psql` | `psql`, `postgres`, and `pg_ctl` are `NOT_FOUND_ON_PATH`. Full-path checks: `C:\Program Files\PostgreSQL\17\bin\psql.exe` → `psql (PostgreSQL) 17.2`; matching `postgres.exe` and `pg_ctl.exe` also report `17.2`. `C:\Program Files\PostgreSQL\18\bin\psql.exe` and `postgres.exe` do not exist; PostgreSQL 16 paths do not exist. | PostgreSQL 17.2 is installed but off PATH. PostgreSQL 18 is not installed at the checked standard location. Not a blocker for S2b because database work is deferred. |

## 2. Recommended development runtime path

Use an **isolated, baseline-matching toolchain**, not the current PATH defaults. Keep all runtime installs outside Git and avoid global PATH changes.

- Install/obtain `uv` **0.13.10** from the official installer, with owner approval. Use `uv python install 3.13.18` and a committed `backend/.python-version` containing `3.13.18`.
- Install Node.js **24.22.3 LTS** for Windows x64 from the official release artifact, with owner approval; it carries npm **11.19.1**. Keep `apps/web/.nvmrc` at `24.22.3` and add matching `engines` in `package.json`.
- Generate and commit `backend/uv.lock` with `uv` 0.13.10 and `apps/web/package-lock.json` with npm 11.19.1. Subsequent installs use `uv sync --frozen`, `uv run --frozen`, and `npm ci`.
- Do **not** use Python 3.12.10 or Node 22.16.0/npm 10.9.2 to create committed lockfiles. Those versions are technically compatible with the selected packages, but using them would silently downgrade the delegated baseline and create a Windows-only scaffold claim.
- The temporary fallback is to do **no scaffold work** until the owner authorizes the isolated tools. A throwaway smoke rehearsal with existing versions may be discussed separately, but it must not produce release lockfiles, CI configuration, or a claim that the baseline runs locally.

Reason and reproducibility implications:

- Python 3.13.18 is the current 3.13 security release; python.org provides source only because 3.13 is in security-fixes-only status, and 3.13.17 was the last python.org binary installer. `uv` 0.13.10 and `python-build-standalone` release `20261124` supply managed CPython 3.13.18, including Windows builds. This preserves the Python 3.13 baseline without building CPython from source.
- Node 24.22.3 is an official LTS security release and satisfies Vite 8's Node engine constraint (`^20.19.0 || >=22.12.0`). Using Node 22.16.0 would satisfy Vite's engine but would not match `Docs/ARCHITECTURE_AND_STACK.md:37`.
- `uv.lock` is universal/cross-platform and should be committed; `.venv` should not be committed. `package-lock.json` plus `npm ci` gives the frontend equivalent frozen-install behavior. No floating `latest` tags belong in the scaffold.
- Linux release work remains outside S2b. Later deployment files must pin image digests and use the same lockfiles; Docker is not needed for the first health shell.
- If the baseline must change, Codex/owner approval is required before editing `Docs/ARCHITECTURE_AND_STACK.md`: Python-related entries would move from 3.13 to an explicit Python 3.12.10 fallback at lines 28 and 37; Node/npm entries would move from Node 24 LTS to 22.16.0/npm 10.9.2 at lines 26 and 37; PostgreSQL would change from 18 to 17.2 at line 30 only if database work is introduced. `Docs/APPROVAL_PROPOSAL.md` P03 would also need an amendment. No such change is proposed here.

## 3. Exact minimal dependencies and lockfile method

### Backend

`backend/pyproject.toml`:

- `requires-python = ">=3.13.18,<3.14"`
- Direct runtime dependencies:
  - `fastapi==0.165.0`
  - `pydantic==2.14.4`
  - `uvicorn==0.55.0`
- Exact build backend: `hatchling==1.33.0`; it is a build requirement, not a runtime dependency.
- No `fastapi[standard]`: it adds CLI/cloud, telemetry, HTTP client, templating, multipart, settings, and reload extras that this health shell does not need. Use base `uvicorn`; reload is not required for the first focused check.
- No SQLAlchemy, psycopg, Alembic, pgvector, embeddings, provider SDK, worker, pytest, or Ruff in S2b. Add them in the slice that needs them.

Lock method:

- Generate `backend/uv.lock` with `uv 0.13.10`.
- Keep `.venv/`, `__pycache__/`, and `.env` out of Git.
- Install/run with `uv sync --frozen` and `uv run --frozen ...`.
- Use `uv lock --check` as the drift check.

Compatibility evidence: FastAPI 0.165.0 requires Python `>=3.11` and declares Pydantic `>=2.9.0`; Uvicorn 0.55.0 requires Python `>=3.11`. Pydantic 2.14.4 is the current checked release.

### Frontend

`apps/web/package.json` direct dependencies:

- `react==19.3.1`
- `react-dom==19.3.1`

Dev dependencies:

- `@types/react==19.3.3`
- `@types/react-dom==19.3.0`
- `@vitejs/plugin-react==6.3.0`
- `openapi-typescript==7.13.0`
- `typescript==5.9.3`
- `vite==8.4.0`

Compatibility evidence and exclusions:

- React DOM 19.3.1 peers on React `^19.3.1`; `@types/react-dom` 19.3.0 peers on `@types/react` `^19.3.0`; `@vitejs/plugin-react` 6.3.0 peers on Vite `^8.0.0`.
- Vite 8.4.0 and `@vitejs/plugin-react` 6.3.0 both declare Node `^20.19.0 || >=22.12.0`; Node 24.22.3 satisfies both.
- TypeScript **5.9.3** is selected instead of the newer 7.0.2 line because `openapi-typescript` 7.13.0 declares peer `typescript: "^5.x"`, and the generated-type workflow is part of the delegated architecture. TypeScript 5.9.3 metadata declares Node `>=14.17`; the React type packages declare TypeScript `5.6`.
- No React Router, TanStack Query, Vitest, Playwright, CSS framework, or component library in S2b. They belong to later route/data/test slices.

Lock method:

- Exact versions in `package.json`, no `^` or `~`.
- Generate and commit `apps/web/package-lock.json`.
- Install with `npm ci`; ignore `node_modules/` and `dist/`.
- Add scripts: `dev`, `build`, `typecheck` (`tsc --noEmit`), and `generate:api` (`openapi-typescript ../../contracts/openapi.json -o src/api/generated/openapi.d.ts`).

## 4. Bounded S2b scaffold work order proposal

### Exact files

Backend/contracts:

- `backend/pyproject.toml`
- `backend/.python-version`
- `backend/uv.lock` (generated, committed)
- `backend/.env.example` (placeholders only)
- `backend/src/littleinfinity/api/__init__.py`
- `backend/src/littleinfinity/api/main.py`
- `backend/src/littleinfinity/api/health.py`
- `scripts/export_openapi.py`
- `contracts/openapi.json` (generated, committed)
- `tests/unit/test_health_api.py` (stdlib `unittest`; no HTTP test dependency)

Frontend:

- `apps/web/package.json`
- `apps/web/package-lock.json` (generated, committed)
- `apps/web/.nvmrc`
- `apps/web/index.html`
- `apps/web/tsconfig.json`
- `apps/web/vite.config.ts`
- `apps/web/src/main.tsx`
- `apps/web/src/App.tsx`
- `apps/web/src/App.module.css`
- `apps/web/src/api/health.ts`
- `apps/web/src/api/generated/openapi.d.ts` (generated, committed)

Repository/docs:

- `.gitignore` — add `.venv/`, `__pycache__/`, `.env`, `node_modules/`, `dist/`, `.pytest_cache/`.
- `Docs/README.md` — add isolated-runtime prerequisites and local commands; state that the shell is synthetic-only and not product readiness.

No other architecture modules, database migrations, worker files, provider adapters, deploy manifests, or empty placeholder directories.

### Health/status flow

- API route: `GET /api/v1/health`.
- Pydantic response model with explicit `Literal` values; example success body:
  ```json
  {
    "service": "littleinfinity-api",
    "version": "0.1.0",
    "status": "ok",
    "data_mode": "synthetic_only",
    "components": {
      "database": "not_configured",
      "worker": "not_configured",
      "model": "not_configured",
      "provider": "disabled"
    }
  }
  ```
- No database, worker, model, provider call, private path, credential, or source data is touched. The response reports "not configured" or "disabled" rather than implying healthy capabilities.
- `backend/.env.example` contains only placeholders for inbox, vault, and backup paths plus `PROVIDER=disabled`; no `.env` is committed.
- FastAPI's `app.openapi()` is exported to `contracts/openapi.json`, then `openapi-typescript` generates `apps/web/src/api/generated/openapi.d.ts`. The client uses that generated type instead of a hand-maintained schema.
- Vite dev server binds to `127.0.0.1:5173` and proxies `/api` to `http://127.0.0.1:8000`; no CORS or browser persistence is introduced.
- The shell fetches health once, shows `API connected` plus component states on success, and `API unreachable` with a retry control on network failure. It must not present DB/model/provider as ready.

### Local run commands (for S2b only, after authorization)

From the repository root, with isolated Python 3.13.18 and Node 24.22.3 active:

```powershell
cd backend
uv python install 3.13.18
uv python pin 3.13.18
uv lock
uv sync --frozen
uv run --frozen uvicorn littleinfinity.api.main:app --host 127.0.0.1 --port 8000
```

In a second shell:

```powershell
cd apps/web
npm ci
npm run dev -- --host 127.0.0.1 --port 5173
```

Regenerate contracts/types after an API schema change:

```powershell
cd backend
uv run --frozen python ../scripts/export_openapi.py
cd ../apps/web
npm run generate:api
```

### Focused checks (for S2b only)

```powershell
cd backend
uv lock --check
uv run --frozen python -m unittest discover -s ../tests/unit -p "test_health_api.py" -v
```

With the API running:

```powershell
uv run --frozen python -c "import json,urllib.request; d=json.load(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health')); assert d['status']=='ok'; assert d['data_mode']=='synthetic_only'; assert d['components']['provider']=='disabled'"
```

Frontend:

```powershell
cd apps/web
npm ci
npm run generate:api
npm run typecheck
npm run build
```

Manual UI check: open `http://127.0.0.1:5173`, confirm the connected state and that database, worker, model, and provider are shown as not configured or disabled.

These commands are proposals only; none were run in S2A-001.

## 5. Blockers and reversible default

- **Owner authorization is required before S2b** to obtain `uv` 0.13.10, managed CPython 3.13.18, and Node 24.22.3/npm 11.19.1. These can be user-local and removable; no elevated system install is required for the recommended path, but `AGENTS.md` forbids installing tools without explicit permission.
- Reversible default: if authorization is withheld, make no installs and do not start the scaffold. Keep the architecture and lockfiles untouched. Delete-only cleanup of user-local tool directories, `.venv/`, and `node_modules/` remains possible if authorization is later granted and withdrawn.
- MD11 remains unresolved. The S2b proposal follows `Docs/R1A_IMPLEMENTATION_BRIEF.md` and defers PostgreSQL, migrations, and the worker; health reports `database: not_configured` and `worker: not_configured`. If Codex reverses MD11, this proposal must be reworked before implementation.
- Docker daemon unavailability is not an S2b blocker; containers are deferred. It will block deployment verification later.
- PostgreSQL 18 absence is not an S2b blocker because no database is introduced. It will block a Codex-approved database slice.
- No source-code change can make the current Python 3.12.10/Node 22.16.0 path claim the delegated Python 3.13/Node 24 baseline without an explicit architecture amendment.

## 6. Sources checked on 2026-11-29

- Python 3.13.18 security release and installer status: https://www.python.org/downloads/release/python-31318/
- `uv` installation: https://docs.astral.sh/uv/getting-started/installation/
- `uv` lockfile behavior: https://docs.astral.sh/uv/concepts/projects/layout/ and https://docs.astral.sh/uv/concepts/projects/sync/
- `uv` 0.13.10 release: https://github.com/astral-sh/uv/releases/ and https://pypi.org/project/uv/0.13.10/
- Managed Python builds, including CPython 3.13.18: https://github.com/astral-sh/python-build-standalone/releases
- Node 24.22.3 LTS security release and artifacts: https://nodejs.org/en/blog/release/v24.22.3
- Node release lines: https://nodejs.org/en/about/previous-releases
- Node 24 archive/npm version: https://nodejs.org/en/download/archive/v24
- Vite 8 Node requirement: https://vite.dev/blog/announcing-vite8 and https://vite.dev/guide/
- FastAPI 0.165.0 metadata: https://pypi.org/project/fastapi/0.165.0/
- Uvicorn 0.55.0 metadata: https://pypi.org/project/uvicorn/0.55.0/
- Pydantic 2.14.4: https://pypi.org/project/pydantic/2.14.4/
- Hatchling 1.33.0: https://pypi.org/project/hatchling/
- React 19.3.1 metadata: https://registry.npmjs.org/react/19.3.1
- React DOM 19.3.1 metadata: https://registry.npmjs.org/react-dom/19.3.1
- TypeScript 5.9.3 metadata: https://registry.npmjs.org/typescript/5.9.3
- TypeScript 7.0 announcement and transition notes: https://devblogs.microsoft.com/typescript/announcing-typescript-7-0/
- Vite 8.4.0 metadata: https://registry.npmjs.org/vite/8.4.0
- React plugin 6.3.0 metadata: https://registry.npmjs.org/@vitejs%2Fplugin-react/6.3.0
- React type metadata: https://registry.npmjs.org/@types/react/19.3.3 and https://registry.npmjs.org/@types/react-dom/19.3.0
- `openapi-typescript` 7.13.0 metadata: https://registry.npmjs.org/openapi-typescript/7.13.0
- npm lockfile and `npm ci`: https://docs.npmjs.com/cli/v11/configuring-npm/package-lock-json and https://docs.npmjs.com/cli/v11/commands/npm-ci
