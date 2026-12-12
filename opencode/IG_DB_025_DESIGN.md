# IG-DB-025: synthetic contrasting case and vault schema scaffold (draft)

Date: 2026-12-04  
Status: OpenCode draft for review; not a final schema/migration set. No real data, no secrets.

## 1) Synthetic contrasting source (checked against the common envelope)

Chosen synthetic source: **`synthetic_notes_doc_v1`** (document/measurement-like export).  
Rationale: contrasts with Instagram (events + collections) by providing an authored document observation with optional structured measurement metadata and an explicit time window, while still fitting the shared envelope.

### Contrasting record (synthetic)
- Source/account envelope: `source_account` (provider=`synthetic_notes`, external_account_key=`notes-demo`, display_name optional/redacted)
- Import context: `import_batch` + `source_file` (filename hash/selector only; no personal paths)
- Source record: `source_record` (source_record_key, source_kind=`document_observation`)
- Evidence: `source_evidence` (selector + checksum + transform_version; raw text stored only if policy allows; here treated as allowed synthetic snippet)
- Actor/identity: `actor` + optional `actor_alias_review` (provisional until reviewed)
- Time: `occurred_at` may be unknown/absent; use `recorded_at` or a `time_window_start/end` observation pattern (represented as `supported_observation` with unit/window fields in this scaffold)
- Privacy/policy: policy flags carried via review/policy tables (scaffold placeholders)
- Not forced into: `message_sent` event type and not an Instagram collection. It maps to a source-neutral `supported_observation` (and optionally a `source_record` + evidence) row set in this scaffold.

This demonstrates the shared envelope works for a non-Instagram source without pretending to be an Instagram event/collection.

## 2) Planned table set (first migration scaffold)

Core (source-neutral, reviewed intent):
- `source_accounts`
- `actors` (opaque person/account identity records)
- `actor_aliases` (reviewable alias candidates/history)
- `import_batches`
- `source_files`
- `source_records`
- `source_evidences`
- `event_entities` (typed links from events to entities; scaffold naming aligned to brief)
- `supported_observations` (measurements/snapshots with time window/unit, distinct from events)
- `collection_snapshots`
- `collection_members`
- `media_references`
- `review_corrections` (generic review/correction state)
- `privacy_states` / policy revision hooks (scaffold; may be expanded in PRIV-001)

Notes:
- All IDs opaque UUIDs (app-generated) unless noted; FKs and named uniqueness required.
- Store `parser_version`, `policy_version` where relevant.
- Unknown dates explicit (nullable timestamps + precision/status columns pattern or separate table) — scaffold uses nullable datetimes and a `time_precision` text/check in key tables where practical.
- Source selectors/checksums stored separately from cross-export durable identity keys.

## 3) Gaps / follow-ups
- Real SQLAlchemy engine/session wiring deferred (Alembic env scaffold raises online).
- Exact column types (JSONB/JSON, timezone handling) to be finalized with migrations tasking; this draft favors explicit columns over JSON blobs for core fields.
- No Alembic migration generated/applied yet; migration file will be added as a reviewed scaffold only.
