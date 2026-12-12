"""INTAKE-001 skeleton design note (working).

Purpose
- Generic export intake for authenticated local app: accept upload (ZIP first) or read-only folder selection, stage to private bounded area, produce structural manifest, detect adapter, never auto-import.

Planned modules (no implementation yet)
- backend/src/littleinfinity/ingestion/intake/: upload/folder reader abstraction, archive safety checks, manifest builder, adapter registry hook (no source-specific parsing).
- API: /api/v1/imports endpoints (upload/start, status, preview handoff) gated by session+CSRF.

Proposed API contract (sketch, not implemented)
- POST /api/v1/imports/upload (session + CSRF, no-store): multipart upload (ZIP) or future folder selection flow; returns import batch id/status ref. Reject if unauthenticated or CSRF invalid.
- GET /api/v1/imports/status?batch_id=... (session, no-store): redacted status (queued/staging/scanning/detected/failed/cancelled) and safe counts only; no file paths/content fragments.
- Future: cancel/status pagination, redacted manifest summary (only after review).

Safety checks (must-haves before extraction)
- Size limits (total/uncompressed), entry count limits, path traversal rejection (no ../, absolute paths, drive letters), symlink/hardlink policy (reject or record safely), duplicate/normalized path collisions, disallowed extensions policy, timeouts/bounded work, isolate temp outside repo/git.
- Never write outside staging root; never follow links outside root after normalization.

Adapter boundary
- Intake yields structural manifest (files, sizes, optional hashes later, hints) only. Adapter registry maps hints -> adapter; adapters parse/validate and emit normalized records via existing domain contracts. No Instagram-specific logic in intake.

Non-goals (now)
- No real ZIP extraction, no file writes outside temp/staging design, no Instagram-specific logic here, no automatic import, no upload processing beyond stubs until JOBS-001/worker design is ready.

Boundaries
- No personal Data inspected/copied to Git. Synthetic tests only later.
- No external network calls for personal content.
"""
