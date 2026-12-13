# Data discovery: first five actions

Date: 2026-12-02
Status: Prepared for validation of the non-Instagram source families listed below. The authorized Instagram export was inspected separately for `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`; no other personal export was inspected for this document.

This work follows the six immediate actions in the original specification. The first five are addressed below. Existing proposals in [Data and retention](DATA_AND_RETENTION.md) remain proposals; this document does not approve a stack, ingest personal records, or authorize archive deletion.

## 1. Catalog authorized exports

Workspace check for the source families below: no ChatGPT, Google Takeout, Notion, photo, WhatsApp, or Android usage export was identified for this planning pass. Accordingly, their actual file counts, bytes, checksums, formats, date coverage, and completeness are **unknown**. An absent file is not evidence that a source contains no history.

Use one row per export batch and account alias. Keep the inventory and original archives in the private data area outside Git; a redacted summary may be copied here. Do not place real filenames, account identifiers, or record text in issues or commits.

| Batch alias | Source / account alias | Received date and parts | File formats / count / bytes | Checksums | Earliest / latest source time and precision | Category permission | Status and gaps |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Pending | ChatGPT | Unknown | Unknown | Unknown | Unknown | Pending | Not available for inspection |
| Pending | Google Search / YouTube | Unknown | Unknown | Unknown | Unknown | Pending | Not available for inspection |
| Pending | Photos metadata | Unknown | Unknown | Unknown | Unknown | Pending | Not available for inspection |
| Pending | Notion / notes or selected communication | Unknown | Unknown | Unknown | Unknown | Pending | Not available for inspection |
| Pending | Android usage snapshot | Unknown | Unknown | Unknown | Unknown | Pending | Mentioned in specification, location unavailable |

For each batch, record archive integrity and missing multipart segments, discovered files by format, unreadable files, parser version, and record totals. Record export time separately from historical coverage. Obtain category permission before opening record content; manifest-only inspection can precede content approval. Never commit the completed private inventory.

## 2. Identify actual formats and coverage

The format list below is a detection checklist, **not** a claim about delivered files. Inspect names, signatures, encoding, archive structure, and representative top-level keys or headers. Reject unsafe archive paths and excessive expansion before extraction. For each detected stream, measure the minimum/maximum supported source time, unknown-date count, timezone evidence, and gaps by month. Note whether a time is an occurrence, edit, upload, snapshot, or export time.

| Source | Candidate formats to detect | Coverage questions |
| --- | --- | --- |
| ChatGPT | Conversation JSON / HTML | Branches, roles, edits, message times, deleted or missing messages? |
| Google Search / YouTube | Takeout JSON / HTML / CSV | Search vs watch vs list snapshot; service-specific date ranges; overlapping exports? |
| Photos | Image/video metadata and JSON sidecars | Capture vs upload time, timezone, sidecar match, missing media? |
| Notion / notes | Markdown, CSV, HTML | Original creation/edit times vs export filesystem times; hierarchy? |
| WhatsApp, if selected | Text export and optional media | Speaker attribution, locale/date ambiguity, messages without stable IDs? |
| Android usage | Text snapshot | Measurement window, units, overlapping intervals, device/version? |

No coverage chart or parser compatibility claim should be published until these checks use the actual exports.

## 3. Select small, redacted adapter samples

Select five contrasting families: ChatGPT messages; Google Search events; YouTube watch and list records; photo metadata plus a sidecar; and Notion pages or an approved communication export. Add Android usage as a sixth interval/snapshot case. Keep samples in the private data area. For each family, include ordinary, missing-field, unknown-time, and duplicate/overlap cases where they exist. Preserve the original structure and source IDs while replacing names, URLs, message text, and account details with consistent placeholders in any shareable fixture. Redaction must preserve timestamp syntax, role distinctions, identifiers' equality relationships, and branching or hierarchy, or the fixture cannot test those behaviors.

Record a private sample manifest: source batch, selector, reason selected, category permission, redaction method, expected input item count, and a checksum of the original. A reviewer manually labels expected records and source pointers before an adapter run. Synthetic examples may test internal rules now; they cannot establish compatibility with a real export.

## 4. Draft field mappings and canonical schema checks

The proposed common units are `event`, `entity`, `observation`, `assertion`, `relationship`, and `evidence`, consistent with [Data and retention](DATA_AND_RETENTION.md#canonical-units). Every normalized item needs a schema version, source/account alias, import batch, stable or provisional identity, source selector, privacy policy, and provenance. Time fields retain original value, semantic role, precision, timezone status, and parsed UTC only when justified. Unknown is allowed. An evidence pointer must resolve to approved retained material before the inbox is removable.

| Input concept | Proposed output | Required source fields / checks | Must remain unknown when absent |
| --- | --- | --- | --- |
| ChatGPT user message | Message event; conversation entity; optional attributed assertion | Conversation/message ID or collision-safe fingerprint; role; branch; original timestamp/text; evidence selector | Belief, intent, exact time, deleted branches |
| ChatGPT assistant message | Message event with assistant role | Same provenance and branch checks | User belief or action |
| Google search | Search event; query/URL entity as supported | Activity type, query or URL, occurrence time if supplied, source key | Motivation, duration, missing timezone |
| YouTube watch | Watch event; video entity | Video ID/canonical URL, account, event time, source selector | Watch duration, endorsement |
| YouTube subscription/list | State observation/snapshot | List membership and snapshot/export time semantics | Exact subscription/action date |
| Photo and sidecar | Media entity; capture event only if supported | Media identity, matching corroboration, EXIF/sidecar time and conflict record | Capture time from filesystem creation date; GPS unless approved |
| Notion page/row | Document entity; edit event only if source supports it | Source ID/path, hierarchy, source timestamps, content evidence | Life event from export modification time |
| WhatsApp message, if selected | Message event; conversation entity | Speaker, original date string, locale/offset evidence, message selector | Precise UTC or self-authorship without support |
| Android usage | Windowed observation | App alias, start/end, measure/unit, device and snapshot provenance | Exact screen content or disjointness of overlapping windows |

Draft schema tests to run against manually annotated private samples:

1. Required identity, provenance, privacy, and evidence fields are present; selectors resolve to the approved retained copy.
2. Missing and date-only times remain unknown/date-only; offset and UTC conversions round-trip; import time never fills occurrence time.
3. Actor/role and modality survive normalization; assistant text, quotations, questions, and hypotheticals do not become user beliefs.
4. Source-specific metadata is validated by adapter version; malformed items are quarantined with a diagnostic and counted.
5. Reimport gives stable identities and identical normalized content, while changed source content becomes a traceable revision.
6. Excluded categories produce no searchable chunk, relationship, insight, or external-AI payload.

These are test cases awaiting fixtures and adapters, not passing tests.

## 5. Validate granularity and reconciliation

The candidate granularity is one event per independently supported action or interval; one entity per resolved content/person/topic identity; one assertion per meaningful attributed proposition; one observation per aggregate or state snapshot. Retrieval chunks are not life events. A repeated watch is a second event linked to the same video entity. A browser visit and a YouTube watch remain separate unless stronger evidence proves identity. Names or similar text alone never merge people or events.

For each sample file, manually count enumerated items and classify each as newly imported, matched/updated, intentionally skipped, or failed. The invariant is:

`enumerated = newly imported + matched/updated + intentionally skipped + failed`

Also report files that could not be enumerated, unknown dates, duplicate candidates, unresolved identity suggestions, and partial archive parts. The result is incomplete if any unreadable file or unreviewed failure is hidden by the equality above. Overlapping exports must not inflate event counts; distinct repeated activity must remain distinct. A second import must reconcile to existing records while retaining both source evidence pointers where appropriate.

Validation matrix for the first real sample run:

| Case | Expected outcome |
| --- | --- |
| Same archive imported twice | No additional events; matched count and evidence remain consistent |
| Two watches of one video at distinct times | Two events, one video entity |
| Same message in overlapping exports | One event if stable source identity agrees; evidence from both batches |
| Two people with same display name | Separate entities pending stronger identity evidence |
| Subscription snapshot | Membership observation, no invented subscription date |
| Undated photo | Media entity in unknown-date bucket; no fabricated capture event |
| Overlapping Android windows | Separate observations or reviewed aggregation; never blindly sum durations |
| Malformed record or unsafe archive entry | Visible failure/quarantine, incomplete batch status |

**Current result:** granularity and reconciliation rules are specified, but cannot be empirically validated without approved exports and an adapter implementation. The first real sample run should record expected and actual counts, individual mismatches, corrections to the mapping, and a go/no-go decision for each adapter. This is the remaining gate for actions 1–5.
