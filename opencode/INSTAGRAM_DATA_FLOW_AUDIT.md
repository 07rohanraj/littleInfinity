# Instagram data-flow audit

**Queue item:** `Q-IG-009`  
**Date:** 2026-11-29  
**Status:** Review deliverable for Codex; no new architecture decision.  
**Basis:** `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`, `scripts/instagram_export_preview.py`, `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`, synthetic fixture specification, and the current v1 domain record contract.

## Scope and method

- This is a static review only. No `Data/` path was opened or enumerated, no parser command was run, no tests were run, and no application code was changed.
- “Lost if the archive were removed today” assumes an operator kept the current private output directory. If that directory was also removed, every source field would be lost with the archive.
- The current adapter describes itself as read-only preview output, not canonical records or a vault (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:1-6`).
- The CLI writes `preview.json`, `manifest.json`, `both_liked_saved.json`, `saved_post_library.json`, and `saved_collections.json` when a private output directory is supplied; stdout receives only the redacted summary (`scripts/instagram_export_preview.py:46-63`).
- `preview.json` is aggregate status/counts plus an inventory count block; it is not a row-level export (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:631-673`).
- `manifest.json` has `phase: inventory_only` and file-level entries only: relative path, size, category, discovery/selection, inventory status, checksum status, source hash, parser/policy versions, and code diagnostics (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:68-83`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:179-187`).
- The plan requires `detect -> inventory -> preview -> stream`, private manifests, selected-file hashes and outcomes, and no absolute path as the only evidence locator (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:42`). The current slice implements inventory, aggregate preview, and selected private lists, but not outcomes or durable import.

## Current output surface

| Output | Contents | Location |
| --- | --- | --- |
| `preview.json` / stdout summary | Parser version, scope, status, coverage warning, inventory counts, per-category counts/windows/status, overlap count, redacted diagnostics | `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:631-673`, `scripts/instagram_export_preview.py:53-63` |
| `manifest.json` | File-level inventory with relative path, size, category, selection, status, checksum status, SHA-256, versions, and diagnostics | `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:68-83`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:90-187` |
| `both_liked_saved.json` | Only post keys present in both liked and saved sets; each side has URL, raw timestamp, and source selector | `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:626-630` |
| `saved_post_library.json` | Valid saved rows with post key, URL, raw save time, text fields, source selector, and collection selectors | `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:460-469`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:623-624` |
| `saved_collections.json` | Collection selector, name/type/source privacy, update time, and valid post members | `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:610-622` |

There is no `outcomes.jsonl`, `reconciliation.json`, or `COMPLETE.json`; the proposal defines those as part of the later full-preview output set (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:28-38`).

## Category map

### 1. Profile

| Item | Finding |
| --- | --- |
| Source fields | `profile_user[0].string_map_data.Name.value` is the only profile value read (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:325-331`). The synthetic shape is documented at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:26-40`. |
| Current use and private output | The name is repaired and casefolded into an in-memory `owner_name` candidate. It is not written to any private file. The summary records only whether the match basis was available (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:323-335`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:642`). Profile inventory path/hash may be in `manifest.json`. |
| Intended durable fields | A local account with provider and confirmed/historical aliases; a name match is not durable confirmation (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:60-63`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:70`). Evidence carries source identity, selector, provenance, retained text, and namespace extensions (`backend/src/littleinfinity/domain/records.py:153-160`). |
| Lost if archive removed | The original profile name string, its repaired form, the source selector, and the raw profile JSON would be lost. Only the derived casefolded comparison, availability status, and file-level hash/path remain. No alias validity interval or confirmation state exists. |

### 2. Messages

| Item | Finding |
| --- | --- |
| Source fields | Every `message_*.json` under the activity messages tree is selected (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:30`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:48-57`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:337`). Parsed fields are `messages[]`, `sender_name`, `timestamp_ms` with `timestamp` fallback, `content`, and presence of `share` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:364-412`). Thread identity is the file's relative parent directory (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:376`). Synthetic sources cover split parts, both timestamp units, repair, duplicates, alias variants, malformed senders, shares, and media URIs (`opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:42-108`, `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:374-414`). |
| Current use and private output | Only aggregate counts, UTC window, parts found/read, thread count, owner-match basis, status, and redacted codes are produced (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:346-412`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:637-654`). No message text, sender, timestamp, selector, share payload, or media reference is written to a private row file; the CLI's private payload list has no message file (`scripts/instagram_export_preview.py:53-59`). |
| Intended durable fields | Message events, a conversation entity, retained text/share reference, actor and author role, raw timestamp and unit, UTC time, source record link, privacy/review state, stable source key, selector, and payload fingerprint (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:44-49`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:60-70`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:74-79`). Share-bearing messages stay eligible while authored, shared, and boilerplate roles stay separate (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:92`; `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:31-32`). |
| Lost if archive removed | All message content (raw and repaired), sender strings, per-message raw timestamps and units, exact thread/file selectors, share objects and shared text, item ordering, repeated-payload occurrence position, failure details, and `photos`/`videos`/`files` URIs would be lost. Only aggregate counts, window, status, and file hashes remain. |

### 3. Liked posts

| Item | Finding |
| --- | --- |
| Source fields | Array rows with `timestamp` and `label_values` entries labeled `URL` and `Caption`; the post key is derived from an Instagram URL (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:419-458`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:229-237`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:279-291`). |
| Current use and private output | Summary has counts, window, and status (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:470-482`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:655`). `both_liked_saved.json` contains only keys found in both liked and saved sets, with URL, raw timestamp, and selector (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:626-630`). Valid liked posts without a saved match are not written; liked captions are counted but not retained (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:452-459`). |
| Intended durable fields | A distinct `post_liked` event, post entity keyed by shortcode/canonical URL, raw action timestamp, original URL, and creator caption as quoted external evidence (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:17-23`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:45-50`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:64-70`). Rows need source identity, selector, checksum reference, normalized text, and preview-only candidate status (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:40-59`). |
| Lost if archive removed | Non-overlapping valid liked URLs, timestamps, and selectors would be lost. All liked captions, invalid-row values and selectors, and the full `label_values` structure would be lost. Only aggregate counts and overlapping action entries survive. |

### 4. Saved posts

| Item | Finding |
| --- | --- |
| Source fields | Array rows with `timestamp`, `label_values` entries labeled `URL`, `Caption`, and `Title`, plus nested `Owner.Username` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:240-258`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:447-469`). The synthetic shape is at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:138-184`. |
| Current use and private output | Valid rows are written to `saved_post_library.json` with `post_key`, `url`, `saved_at_seconds`, text objects for caption/title/username, source selector, and collection selectors (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:460-469`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:623-624`). Text objects preserve original, normalized, and a `repaired` boolean (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:261-265`). Summary counts and overlap also exist. |
| Intended durable fields | A distinct `post_saved` event, post entity, raw action timestamp, original URL, creator caption/hashtags and username as external evidence, evidence provenance, and versioned text transforms (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:17-23`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:45-50`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:63-70`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:74-79`). |
| Lost if archive removed | Valid selected fields survive in the private library, but not as validated canonical evidence: no evidence IDs, stable source keys, import batch, source account, author/text role, transform version, or privacy/review state is present (`backend/src/littleinfinity/domain/records.py:153-160`, `backend/src/littleinfinity/domain/records.py:221-240`). Invalid rows, their selectors, and unselected `label_values` fields are lost. |

### 5. Saved collections

| Item | Finding |
| --- | --- |
| Source fields | Array rows with `label_values` fields `Name`, `Type`, `Privacy`, `Update time` as `timestamp_value`, and nested `Media.dict` entries containing `URL` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:268-276`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:539-613`). The synthetic shape is at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:188-220`. |
| Current use and private output | `saved_collections.json` stores selector, name text object, type, source privacy label, update seconds, and valid members with post key plus member selector (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:610-622`). Saved posts gain collection parent selectors (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:623-624`). Summary records parent and media-reference counts together in one counter object (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:539-551`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:656-669`). |
| Intended durable fields | Collection snapshot plus membership relationships; name/type/source privacy label/update time and nested URL selector; stable identity scoped to account and import; no fabricated membership time; separate nested ledger (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:51`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:66-67`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:91-94`). Source privacy is metadata, not app permission (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:38`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:51`). |
| Lost if archive removed | Valid collection fields and valid member selectors survive in the private file. Invalid nested member URLs/selectors are counted but not written (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:596-605`). The full `label_values` structure, raw invalid update-time value, missing/invalid name details, and evidence for stable cross-export collection identity are lost. |

### 6. Post comments

| Item | Finding |
| --- | --- |
| Source fields | List-root rows with `string_map_data.Comment.value` and `string_map_data.Time.timestamp` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:484-537`; synthetic source at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:222-247`). |
| Current use and private output | Summary records count, invalid/missing/nonempty counts, UTC window, source file presence/read, and status (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:489-537`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:670`). No comment row file exists in the CLI payloads (`scripts/instagram_export_preview.py:53-59`). |
| Intended durable fields | `comment_posted` event with retained authored text, file/array selector, comment timestamp, media owner where available, payload fingerprint, actor/author role, and no invented media URL (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:47`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:64-70`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:78`). |
| Lost if archive removed | Comment text (raw/repaired), row selectors, raw timestamps and units, media owner if present in a source, row ordering, and invalid-row details would be lost. Only counts, window, file presence, status, and file hashes remain. |

### 7. Reel comments

| Item | Finding |
| --- | --- |
| Source fields | Object-root file with `comments_reels_comments[]`; each row uses the same `string_map_data.Comment.value` and `Time.timestamp` fields (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:484-487`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:502-525`; synthetic source at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:249-264`). |
| Current use and private output | Identical summary-only treatment to post comments (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:526-537`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:670`). No private row output is written. |
| Intended durable fields | Same `comment_posted` event and evidence requirements as post comments, with the object-root selector preserved separately (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:47`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:64-70`). |
| Lost if archive removed | Reel-comment text, selectors, raw timestamps, row ordering, and invalid-row details would be lost. Only aggregate counts, window, status, and manifest file metadata remain. |

## Concrete gaps

1. **No row-level message, comment, or profile output.** The CLI writes no such private file (`scripts/instagram_export_preview.py:53-59`), while the adapter computes only counts and windows for messages and comments (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:364-412`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:484-537`). Archive removal would destroy the only copies of retained text, senders, raw times, and selectors.

2. **No liked-only private output.** Valid liked rows are held in memory and only the liked/saved intersection is serialized (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:414-459`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:626-630`). Non-overlap like actions become unrecoverable after archive removal.

3. **No per-row outcomes or reconciliation files.** The proposal requires `outcomes.jsonl`, `reconciliation.json`, and separate top-level/nested ledgers (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:28-38`, `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:177-227`); the CLI writes neither (`scripts/instagram_export_preview.py:53-59`). The current manifest is explicitly `inventory_only` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:179-187`).

4. **Parent and nested collection counts are not separate ledgers.** `collection_counts` increments parent `records` and nested `media_references`/URL outcomes in the same object (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:539-551`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:563-614`), contrary to the required separate denominators (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:91`; `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:17-18`).

5. **Unavailable selected files do not set unknown row counts to `null`.** The plan and proposal require unknown counts rather than zero for unreadable or unavailable selected files (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:94`; `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:23`, `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:224`). Current parse failures set `obj = None` but summary counts remain initialized at `0` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:429-437`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:470-482`).

6. **Share payload roles are counted, not retained or separated.** Only `with_share` and a shared-text exclusion from one owner-candidate count are computed (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:403-410`). The plan requires the whole message to remain eligible while authored text, shared text, and boilerplate are separate roles (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:92`).

7. **Message media references are represented as redacted availability, not retained media evidence.** The media fixture provides local, web-only, and missing URIs (`opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:378-414`). `IG-MEDIA-021` now classifies each reference as `local`, `web_only`, `missing`, or `unsafe` and emits counts plus field selectors only; it does not fetch, copy, hash, or emit the URI (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py`). Optional retained hashes and durable media evidence remain separate later decisions (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:52`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:79`).

8. **Text transform provenance is incomplete.** `_text_field` records original, normalized, and a repaired boolean but no transform version (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:203-210`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:261-265`). The plan requires a versioned transform and preservation of the original (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:76`).

9. **Owner identity remains only a current-name candidate.** Matching casefolds repaired sender names against the current profile name (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:323-335`, `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:403-408`), but no alias state or confirmation is emitted. The plan forbids treating name equality as confirmation (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:54`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:62`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:70`).

10. **Private outputs are not a validated durable bundle.** The v1 contract permits only `message_sent`, requires evidence with matching source identity, and requires import/record provenance fields (`backend/src/littleinfinity/domain/records.py:21-23`, `backend/src/littleinfinity/domain/records.py:153-160`, `backend/src/littleinfinity/domain/records.py:221-240`, `backend/src/littleinfinity/domain/records.py:462-484`); the plan says Codex must extend the contract before mapping comments, likes, saves, and media (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:104`). Current private files are planning artifacts, not canonical records.

11. **No versioned completion marker or transaction-wide replacement.** `_write_private` writes each file through a temporary file and `os.replace` (`scripts/instagram_export_preview.py:18-34`), but no single `COMPLETE.json` is written last. The proposal requires exactly one verified marker (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:30-38`), and the plan says every output set needs one (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:94`).

12. **Plan output description is stale.** The plan says the CLI writes four private files (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:5`); the current code writes five because `manifest.json` was added (`scripts/instagram_export_preview.py:53-59`). This is documentation drift for Codex to resolve; this audit does not edit `opencode/archive/`.

## Conclusion

The selected-category flow currently preserves file-level provenance and a useful subset of valid saved-post, collection, and overlap values. It does not preserve enough source rows to remove an archive today without losing message/comment text, most liked actions, raw per-row selectors and timestamps, share/media detail, invalid-row evidence, or the reconciliation data needed for a clean import decision. These are implementation gaps relative to the cited plan and proposal, not proposed changes to the delegated architecture.
