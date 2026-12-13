# Data, Provenance, and Retention Design

Date: 2026-11-27  
Status: Architecture baseline for synthetic development; real-data retention choices remain open. All example values are synthetic.

## Storage boundary

Application code, Docs, and synthetic fixtures belong in the Git repository. Personal data lives outside its working tree.

| Configurable location | Purpose | Lifetime |
| --- | --- | --- |
| LI_INBOX_DIR | User-supplied archive parts and exports, read-only during ingestion | Removable after import and retention checks |
| LI_VAULT_DIR/db | PostgreSQL data, including approved evidence text and canonical records | Durable personal knowledge |
| LI_VAULT_DIR/media | Copies of explicitly selected media, addressed by content hash | Retained until deleted |
| LI_VAULT_DIR/tmp | Private bounded ZIP-upload, extraction/quarantine, and backup staging; excluded from recovery snapshots | Cleaned after jobs or bounded abandonment; never durable evidence |
| LI_VAULT_DIR/models | Pinned local embedding model and tokenizer files | Replaceable, normally not personal data |
| LI_VAULT_DIR/logs | Redacted diagnostic codes, opaque IDs, timings, and counts | Proposed 14 days; no raw text or personal filenames |
| LI_BACKUP_DIR | Encrypted restic repository containing consistent dumps, selected media, configuration manifests, and deletion records | Newest three verified recovery snapshots; scoped deletion has separate expiry/pruning |
| External secrets location | App/database credentials, backup recovery secret, and any provider key | Owner-controlled; never committed |

These are logical paths to select during setup, preferably on an encrypted filesystem. They are not directories created by this documentation change. The app must reject an inbox/vault/backup path inside the repository, including symlink resolutions.

The vault is not “data-free”: structured records and source text are personal information regardless of file extension or storage engine. Clearing all of it removes the application's personal knowledge. An encrypted disk protects data when locked; an unlocked application still needs access controls.

## Clarified requirements: durable knowledge and new sources

The owner clarified that removing or moving original imports must not make previously acquired knowledge disappear or require reimporting the old data. Application code, temporary input files, and durable private knowledge must have separate lifecycles. The owner also requires new kinds of data to integrate without routinely redesigning the whole application.

These requirements are confirmed; the proposed database and implementation choices remain subject to baseline approval.

### Knowledge accumulates independently of imports

After successful persistence and verification, queries read the vault, not the original import folder. New imports add records and evidence, link to existing entities, and refresh affected interpretations. They do not reset the store. Reimporting overlapping records must remain idempotent.

Stable record IDs, portable versioned exports, and database migrations preserve continuity when the code changes. A UI/backend reinstall must not initialize over an existing vault. Reset, inbox cleanup, index rebuild, and full personal-data erasure must be distinct operations with clearly different effects.

Retained evidence and normalized records are the durable foundation. Semantic indexes and model-produced interpretations are versioned derivatives. Rebuilding a semantic index may require computation, but it must not require original exports when the necessary text is already retained. Upgrading the application should reuse a compatible existing index. A model change requiring reindexing builds a separate version and switches only after validation.

### Fit new source types into shared knowledge

Add a source adapter that recognizes the new format and maps its records into the common types: events, entities, observations, assertions, and relationships, each with attribution, time precision, privacy, and evidence. Preserve source-specific fields in validated, versioned extensions.

There are two ways to supply an export: select an existing read-only local folder or upload a supported export through the authenticated local web app. ZIP is the first accepted upload container; it is a transport format, not an Instagram feature. Shared intake validates and stages the upload, identifies the source from its structure, and dispatches to one source-specific adapter. Instagram, Google, Notion, and future adapters each own their own format mappings; they do not get separate databases or import pipelines. A new adapter is added only after a sample verifies its real layout. If detection is ambiguous or unsupported, show the reason and wait for review instead of guessing from the filename. Staging an upload is not a durable import; selected evidence moves to the vault only after preview and the owner's scope choice.

For example, an added reading-highlights source can create a book entity, attributed highlighted passages, and only supported reading/highlight events. Those records can link to topics already present from notes and searches without rebuilding the old history. An import must not invent reading dates if the export provides none.

Some genuinely new concepts will need an additive schema migration or a new view. Extensibility means containing that change and preserving existing knowledge, not claiming that arbitrary new formats can be understood automatically. Unknown formats go to discovery/review, not silent reinterpretation.

Recompute affected indexes, relationships, and insights incrementally. Preserve evidence, user corrections, and rejected interpretations; a new source should not silently overwrite them or reactivate excluded/deleted material.

### What can be exported or reconstructed

The vault can export its retained records, evidence, relationships, and review history in a documented portable format. That is a knowledge export; it is not necessarily a byte-for-byte recreation of the original Google/ChatGPT/Notion archive. Discarded fields, original file formatting, or media bytes not retained cannot be reconstructed reliably.

### Added acceptance cases

- Move or disconnect the import folder: retained search results, evidence, and knowledge remain available.
- Add a new source adapter and sample: new records link to existing knowledge without resetting old data.
- Reinstall the application against the same vault: record IDs, corrections, and review states survive.
- Rebuild derived indexes using only the vault: supported retrieval returns without requesting old source exports.
- Apply an additive schema migration and restore/export round trip: retained records and their provenance remain intact.

## Expected source adapters

Actual layouts are unverified. These are adapter targets, not assertions that every export will contain every field.

| Priority | Source | Formats to detect | Canonical representation | Critical handling |
| --- | --- | --- | --- | --- |
| Current | Instagram | Inspected JSON export layout, with versioned detection for ZIP members or unpacked folder | Separate like/save/comment/message events, post entities, collection snapshots and attributed evidence | Creator content is not Rohan-authored; unknown times and unverified aliases remain explicit; a different export layout needs review |
| 1 | ChatGPT | Export archive; structured conversation files where present, otherwise inspect HTML | Conversation entities; message records/events; separately derived assertions | Preserve speaker roles, message IDs, branches/edits, and missing times; assistant text is context, not user belief |
| 2 | Notion / notes | Markdown + CSV preferred; HTML supported after sample inspection | Documents, database rows, hierarchy, explicit statements | Do not turn export/file modification time into a life event; CSV rows are not automatically actions |
| 3 | Google Search / YouTube | Takeout manifests and service-specific JSON/HTML/CSV where present | Search/watch events; video and URL entities; list snapshots | Separate watch events, subscriptions, likes, and searches; infer neither watch duration nor endorsement from an event alone |
| 4 | Android usage | Authorized dumpsys text snapshot | Aggregate observations and intervals with declared windows | Version-specific parsing; overlapping windows must not be summed; no claim of app content visibility |
| 5 | Photos | Media metadata, EXIF, optional JSON sidecars | Media entities; capture events only with supported time | Metadata first, GPS excluded until approved; never pair sidecars by basename alone |
| Later | Browser and selected communications | Inspected export types | Visits/messages with source attribution | Additional category permission and privacy review before import |

Public export documentation confirms the availability of export mechanisms, not a stable schema for this user's files:
- [Google export help](https://support.google.com/accounts/answer/3024190?hl=en)
- [Notion export formats](https://www.notion.com/help/export-your-content)
- [ChatGPT export help](https://help.openai.com/en/articles/7260999-exporting-your-chatgpt-history-and-data)

## Canonical units

Preserve the earlier Event / Entity / Assertion concept, with explicit support for source observations and measurements so snapshots are not misrepresented as discrete actions.

| Unit | Responsibility |
| --- | --- |
| Source/account | Provider, private account alias, allowed categories and uses |
| Import batch / file manifest | Export identity, archive parts, checksums, parser version, status, reconciliation |
| Source record / evidence | Approved source text/fields, attribution, original selector and checksum, retained evidence copy |
| Event | A supported occurrence, with time precision and actor |
| Entity | Conversation, document, video, person, topic, project, place, or media identity |
| Observation / measurement | Aggregate or snapshot with a time window, units, and source; explicitly distinct from inferred assertion |
| Assertion | Attributed statement or proposed inference, modality, evidence, validity dates, and review state |
| Relationship | Typed link, support, method, confidence description, and reversible resolution history |
| Retrieval chunk / embedding | Search artifact linked to retained evidence, model revision, chunker revision, and privacy policy |
| Insight / metric | Computed observation or interpretation with evidence, coverage, algorithm/model version, and review history |

The v1 schema should support these concepts through versioned types and related tables. Add advanced feature tables when needed; avoid one giant unvalidated JSON object or prematurely creating every future table.

## Core record envelope

The following is a proposed contract, not a real source fixture:

```json
{
  "schema_version": 1,
  "record_id": "rec_synthetic_001",
  "record_kind": "event",
  "event_type": "message_sent",
  "source_id": "src_demo_chat",
  "source_record_id": "message_demo_42",
  "import_batch_id": "batch_demo_1",
  "actor_id": "self",
  "author_role": "user",
  "occurred_at": "2026-01-10T10:00:00Z",
  "original_time": "2026-01-10T15:30:00+05:30",
  "time_precision": "second",
  "timezone_status": "explicit_offset",
  "recorded_at": null,
  "imported_at": "2026-11-27T03:00:00Z",
  "language": "en",
  "title": "Synthetic note about learning",
  "content": "I want to learn watercolor painting.",
  "evidence_ids": ["ev_demo_42"],
  "privacy": {
    "local_search": true,
    "local_analysis": true,
    "external_ai": false
  },
  "metadata": {
    "conversation_id": "conv_demo_1",
    "branch_id": "branch_demo_a"
  }
}
```

Null and unknown are valid where the source lacks information. Date-only records need a local date and precision without fabricated midnight UTC. Unknown offsets remain unresolved. Store event time, record time, import time, and inference time separately. Source-specific metadata uses adapter-specific validation.

### S0 technical choice — v1 contract prototype (2026-11-29)

Status: implementation choice for the S0 synthetic prototype only. It is **not** approval of the full product baseline, a confirmed product decision, or permission to process real data.

The prototype uses one `TemporalValue` object per semantic time field (`occurred_at`, `recorded_at`, `imported_at`) instead of the flat `occurred_at` / `original_time` / `time_precision` / `timezone_status` fields in the proposal above. Each object carries `value`, `precision` (`day`, `second`, `unknown`), `timezone_status` (`date_only`, `unknown`, `explicit_offset`, `absent`), and the exact `original` input. A null value is valid only with precision `unknown` and status `absent`. An explicit offset may be normalized in `value`, but the original input is retained. `occurred_at` and `recorded_at` may be unknown/absent when the source lacks that information. `imported_at` must be a known timestamp with an explicit offset because the importer controls it.

S0 accepts `record_kind` `event`, `event_type` `message_sent`, and author roles `user`, `assistant`, and `other` only. Unknown JSON fields are rejected with an error naming the field rather than silently dropped. Source-specific fields must use the explicit `source_extension` object with namespaced keys; no generic plugin system is added. An assistant-authored record must not use the owner actor `self`.

The v1 evidence-link invariant for a source-origin event is that every referenced evidence item must match the event's `source_id` and `source_record_id`. Bundle validation rejects mismatches with an error naming the record, evidence ID, field, expected value, and actual value. A legitimate cross-record reference needs an explicit separate relationship; this prototype does not weaken the invariant to infer one.

These choices narrow the proposed envelope for the prototype. Broader event types, media evidence, and schema evolution were extended by the v2 prototype below; durable persistence and real-data use remain separate decisions.

### S0 technical choice — v2 contract extension (2026-12-03)

Status: synthetic contract prototype authorized by `IG-CONTRACT-024`. This is not approval of a durable schema or permission to process real data. `schema_version: 1` remains readable with its original `message_sent`-only meaning; `schema_version: 2` adds discriminated event, collection-snapshot, and collection-membership records.

- v2 event types are `message_sent`, `comment_posted`, `post_liked`, and `post_saved`. Like and save remain distinct events even when they reference the same post.
- v2 record kinds are `event`, `collection_snapshot`, and `collection_membership`. A collection snapshot may carry the export's update time; membership has no fabricated member-add date.
- Events preserve `source_time` (`value`, `unit`, `field`) alongside `occurred_at`, including second, millisecond, ISO-8601, date, and unknown units. `TimePrecision` adds `millisecond`; unknown action times remain explicit.
- Events add `text_role` (`owner_candidate`, `owner_confirmed`, `other_message`, `shared_content`, `creator_caption`, `source_metadata`, `empty`), an optional `occurrence_index` for genuine repeats, namespaced `source_extension`, and typed media metadata (`media_type`, availability, selector, retained state).
- Comments may have a null `post` when no verified post reference exists (never synthesized). Likes and saves require a typed `post` reference. Messages reject a post reference; like/save/comment events follow their role/post rules as defined in the contract. Collection membership uses the same typed post reference when present.
- v2 records still require non-empty evidence IDs, and every evidence item must match the record's `source_id` and `source_record_id`. v1 JSON with v2 fields, v2 JSON with v1-only record versions, and unknown schema versions are rejected rather than reinterpreted.

### S0 technical choice — v3 document/row extension (2026-12-13)

Status: synthetic contract prototype only. It does not approve durable persistence, real-data import, or a Notion/phone mapping.

- `schema_version: 3` adds `document` and `table_row_observation` record kinds. v1 and v2 parsing is unchanged; v3-only kinds are rejected inside older bundles, and unknown versions remain rejected.
- A `document` records `original_text` and normalized `content` with a media type, title, language, attribution, privacy, and evidence. Retained source bytes are validated against the normalized text; a mismatch is rejected rather than silently repaired. Heading/folder text is not a semantic parent by itself.
- A `table_row_observation` preserves ordered headers and cells, an explicit row number, selector, optional validated page ID, and typed measurements. A table title alone does not establish page identity. Measurements carry a typed metric, finite numeric value, explicit unit, and optional observed window; no unit conversion or date inference occurs. Known window bounds must not run backwards: date-only bounds compare as dates and offset timestamps compare as instants, not strings. Mixed date/instant or offset/naive bounds are rejected rather than guessed, and unknown bounds remain unordered. Oversized integers are bounded validation errors.
- Neither kind invents a message occurrence, speaker, or missing timestamp. Unknown time stays explicit. A source task row can preserve task/status/due text as cells without inferring completion or a date. Persistence, SQL tables, CSV typed import, and measurement aggregation remain unimplemented.

## Identity, overlap, and attribution rules

Use provider IDs scoped to source and account where available. Otherwise use a versioned fingerprint of meaningful identity fields with collision checks; ambiguous matches remain separate or reviewable. An occurrence index may distinguish genuinely separate identical-looking records. Text similarity alone is never an event-deduplication rule.

One content entity may have many real events and multiple evidence references. Reimporting a file or overlapping export must not inflate counts. Edited content gets an explicit revision; new exports do not silently overwrite historical evidence.

Message text, quoted content, assistant replies, and other speakers have distinct attribution. Assertions distinguish statement, question, quotation, hypothetical, and model inference. Self-description and user corrections outrank an unreviewed model interpretation.

Missing periods do not become zeros. Each measure carries the observed window, source coverage, denominator, units, and relevant exclusions.

## Import contract and reconciliation

Discovery is local and does not call an AI model. Adapters expose detection, preview, streaming record extraction, and diagnostics. The pipeline then validates, applies exclusions, normalizes, deduplicates, persists evidence, and schedules indexing.

Track both file-level discovery and record-level reconciliation. For each enumerated input item:

**enumerated = newly imported + matched/updated existing + intentionally skipped + failed.**

Also record files that could not be enumerated; a record-count equality cannot hide an entirely unreadable file. Cancelled or incomplete archives remain partial. Each batch must preserve enough state to retry without duplicate effects.

Approved evidence is copied into the durable store; never leave runtime citations pointing solely at an inbox file. Excluded fields, secrets, and disallowed categories are removed before persistence/indexing. Unparsed failures remain visible and block claims that the complete archive is safe to discard.

Extraction enforces path containment, file-count/size limits, available-space checks, and safe parsing. Imported content is data: no embedded scripts, commands, or instructions are executed.

## Choosing what survives inbox removal

Recommended default: retain approved record text and relevant source fields, not merely summaries. Keep source IDs, attribution, time precision, provenance, parser version, and sufficient exact content to support quotations and future reindexing. Retain original media bytes only when explicitly selected.

Summaries and vectors are derived search/analysis aids, not the sole surviving evidence. A new embedding model can be evaluated and indexed from retained text. A future feature needing a discarded field or an unretained image requires another source copy; the app must state this limit.

Inbox cleanup is offered only for verified batches, after:
1. Counts and failed/unreadable items have been reviewed, and field-level comparisons confirm representative retained text, attribution, timestamps, and relevant metadata. A restorable backup alone cannot detect a parser that omitted useful fields.
2. Evidence links work with the inbox disconnected.
3. Selected media checksums and availability have been checked.
4. A backup has been created and a restore check has passed.
5. The owner sees what information is retained and what will become unrecoverable.

The importer never automatically deletes source files. This proposal does not authorize deletion now.

## Exclusion, correction, and erasure

- **Hide:** affects presentation; does not claim to remove the underlying data.
- **Exclude:** prevents retrieval and analysis in the selected scope; invalidates relevant cached answers/insights and blocks future enrichment.
- **Correct:** changes interpretation or canonical metadata with an audit trail, preserving original evidence unless it is deleted.
- **Delete:** makes scoped data unavailable immediately, cancels related work, then removes source evidence, chunks, vectors, copied media where no remaining record references them, assertions, cached answers, and dependent insights.
- **Erase vault:** deletes the complete personal store; identify backups and recovery material separately.

Policy checks apply before retrieval, during relationship expansion, before generation, and again before returning results if permissions changed while a request was running. New jobs carry the policy revision and cannot resurrect deleted content.

Keep a minimal deletion journal using opaque IDs/keys, not deleted text, to suppress accidental reimport and replay deletions after restore. Back up the latest journal independently of older snapshots. Restoring without a current journal enters quarantine and requires review before search is enabled.

Normal recovery retention keeps the newest three verified snapshots until a replacement is verified; age alone must not remove the last known-good copy. Deleted personal content requires a separate scoped cleanup: identify affected snapshots, create a clean replacement where feasible, then expire and prune the affected copies. The proposed 30-day deletion-cleanup target applies while the app and media are available; report delays explicitly. If clean recovery and erasure conflict, surface the choice. An explicit full-erasure request may intentionally delete every recovery snapshot. See the [design review](DESIGN_REVIEW.md) for the rationale.

Application-level deletion is not a guarantee of forensic erasure from SSDs or all third-party systems. Cloud requests cannot be recalled by deleting local rows.

## External AI boundary

Default is disabled. Enabling a provider requires an explicit user action, a key stored outside Git, a budget, and allowed source/category scopes. Preview the relevant excerpts for a request and allow the owner to keep the request local. No entire-archive upload, hosted vector store, remote tool execution, or automatic provider fallback.

Use foreground Responses requests with application-state storage disabled where supported. This does not imply zero retention: [OpenAI's data controls](https://developers.openai.com/api/docs/guides/your-data) describe separate abuse-monitoring and other retention rules. Recheck those terms before real data use.

## Validation that waits for real samples

Actual format detection, branch semantics, photo-sidecar matching, timestamp reliability, usage-statistics windows, and retained-field coverage must be validated on small approved samples. The proposed boundaries and contracts are ready to implement; claiming complete compatibility now would be premature.
