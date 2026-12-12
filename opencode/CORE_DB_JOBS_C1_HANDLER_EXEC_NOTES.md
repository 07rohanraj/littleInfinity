# CORE-DB-JOBS-C1 handler execution + checkpoint notes (doc-only)

**No fake completion.** `done` only after committed handler effects (see `CORE_DB_JOBS_C1_WORKER_DESIGN.md`, `CORE_DB_JOBS_C1_WORKER_LOOP_SKELETON.md`).

## Responsibilities split
- **Worker loop**: claim job (transactional), load handler via `jobs.registry.get_handler(job.job_type)`, enforce timeouts/policies at process level if added later, decide terminal transitions based on handler outcome + DB commits.
- **Handler** (`JobHandler` in `jobs.registry`): performs the unit of work for that `job_type`. May open its own transactions/checkpoints. Must be idempotent where feasible; must not assume exclusive ownership beyond the claimed lease (at-least-once risk after crashes).

## Recommended flow (conceptual)
1. After claim commit, worker has `job.id`, `job_type`, `checkpoint_json` (if any).
2. Resolve handler; if `None`, worker commits a terminal failure (`last_error_code="unknown_job_type"`, redacted detail) — **not** `done`.
3. Handler reads `checkpoint_json` and resumes. Handler writes checkpoints by committing DB changes (or dedicated checkpoint table/JSON column updates) at safe boundaries.
4. On successful completion, handler ensures all required durable effects are committed **before** returning control in a way the worker treats as success. Then worker commits `status='done'` (and clears lease fields as designed).
5. On transient error, handler raises a typed/retryable exception (or returns a retry signal) — worker commits retry state (`pending`/retry delay policy later) with redacted error.
6. On permanent error, worker commits `status='failed'` with redacted error.

## Checkpoints
- Use `Job.checkpoint_json` for small resume state (JSON-serializable, no secrets/personal content in cleartext beyond what is already stored; prefer IDs/offsets/cursors).
- Update checkpoints in committed transactions. Avoid large blobs in the jobs row if they grow; future design may move to separate table — out of scope here.

## Cancellation
- Worker sets/observes `cancel_requested_at` (via API/service). Handlers should check a cancellation flag passed in (future API) at step boundaries and exit cleanly, allowing worker to commit `cancelled` after defined cleanup rules.

## Logging
- Log only redacted codes/ids (job id, job type, error code). Do not log full payloads or personal data.

## Out of scope
- Concrete handler implementations, distributed tracing details, external queue integration.
