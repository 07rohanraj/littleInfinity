# Deploy (skeleton)

This folder contains an initial Compose skeleton for local/learning use. It is **not** validated or production-ready.

Planned services (per `Docs/ARCHITECTURE_AND_STACK.md`): API, worker, PostgreSQL (three-service model). Do **not** publish database ports publicly; prefer loopback/local-only access. Secrets must come from environment/secret stores, never committed to Git.

Current status: minimal placeholder only. Add real Dockerfiles, healthchecks, volumes, env handling, and migrations workflow in a later task.
