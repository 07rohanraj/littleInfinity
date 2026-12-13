# Bounded owner authentication follow-up

OpenCode can execute this independently after reading the current checkpoint. Root owns common ingestion, evidence contracts, migrations and current retrieval/privacy work. This is a small focused security/reliability task, not an approval gate for other useful work.

The real browser/API/PostgreSQL gate now passes. Host/origin validation is committed in `5167c8d`; preserve it. Current owner authentication still allows concurrent expensive Argon2 work and uses an unbounded process-local session dictionary. Concurrent session issuance/pruning also lacks an explicit shared guard. Keep the agreed single-owner loopback architecture and existing session/CSRF API; no Redis, remote auth service or database migration is needed for this slice.

Suggested implementation:

1. Bound concurrent passphrase verification to one active attempt in the single API process. Reject excess work promptly with429/no-store and a bounded Retry-After; do not queue unbounded memory-heavy Argon2 requests.
2. Limit attempts over a monotonic rolling interval, including invalid credentials. Use a small documented default suitable for one owner; a reasonable initial bound is five attempts per minute. Do not trust X-Forwarded-For to create unlimited buckets. Scope limiter state to the application instance and use a lock for concurrent access. A process restart may reset this development limiter; do not claim distributed enforcement.
3. Protect session issue/validation/expiry/logout/pruning with one short-held lock. Never hold it while running Argon2 or I/O. Bound live session entries (for example64), prune expired entries before insertion and define deterministic oldest-session eviction or a safe refusal. Existing browser cookie/CSRF semantics remain unchanged.
4. Do not log request credentials, session/CSRF tokens, full headers or exception payloads. Return static errors; preserve no-store on failures. Avoid sleeps or a new scheduler/background service.

Acceptance:

- Deterministic injected-clock tests prove interval expiry, retry timing and failed/successful attempt accounting without real waiting.
- A coordinated two-thread test proves no more than one expensive verifier runs and no unbounded wait queue forms; exceptions always release its slot.
- Concurrent session mutation/pruning cannot raise dictionary-size errors, accidentally validate an expired/evicted session or exceed the bound. CSRF comparison remains constant-time.
- Existing unit API/auth/job tests and new origin checks pass. Run the isolated `python -m scripts.run_real_web_gate` to prove real browser sign-in/logout still works. Use the explicit disposable loopback PostgreSQL URL and destructive-test opt-in; the runner creates its own DB.
- Record exact defaults, process-local/restart limitations and verification in project docs/your handoff. No personal vault, data exports or external provider calls.

If a larger authentication redesign is needed, record evidence and keep this correction focused rather than expanding remote access or changing confirmed owner behavior.
