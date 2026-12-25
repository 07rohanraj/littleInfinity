# Local deployment skeleton

This is a loopback-only Compose skeleton for local development. It is **not** a
release or production deployment.

Set `POSTGRES_PASSWORD` and `LI_OWNER_PASSPHRASE_HASH` in the invoking environment
(or an untracked env file). Do not commit either value. The database has no
published port; the API is mapped only to `127.0.0.1:8000`.

The API image builds the Vite client and serves it through `LI_WEB_DIST`. A
one-shot `migrate` service applies Alembic before the API/worker start. Job
creation and document/health handlers remain disabled by default.

Validate the configuration without starting containers:

```powershell
$env:POSTGRES_PASSWORD = "synthetic-only"
$env:LI_OWNER_PASSPHRASE_HASH = "synthetic-only"
docker compose -f deploy/docker-compose.yml config
```

A real release still needs image build/start verification, encrypted backup,
restore, migration rehearsal, resource checks and owner acceptance.
