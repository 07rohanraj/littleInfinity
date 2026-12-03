# Instagram row-ledger fixture map

**Queue item:** `Q-IG-010`  
**Date:** 2026-11-29  
**Status:** Fixture mapping for Codex review; not a parsing-policy change.  
**Boundary:** Read-only inspection of `tests/fixtures/synthetic/instagram/`, the current preview adapter, and `opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md`. No `Data/` access, fixture/code edit, test, or parser run was performed.

## 1. Selector conventions

- The proposed source-row key is `relative_path#json-pointer` with an occurrence suffix for repeated payloads (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:188`). This map lists the JSON pointer part; prefix it with the relative fixture file path.
- Top-level ledger rows are elements of each selected category's source array. Nested ledger rows are saved-collection media references only; the two ledgers must never share a denominator (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:17-18`, `:218-220`).
- “Valid row” below means structurally usable by the current adapter, not a proposed `eligible` outcome. The adapter emits aggregate counters and statuses, not per-row dispositions or candidate records (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:346-359`, `:420-427`, `:489-495`, `:539-551`, `:631-673`).
- The current selected paths are defined at `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:29-45`. Profile is selected but the adapter consumes only `profile_user[0]` for a candidate owner name (`:325-335`).

## 2. Top-level category map

| Category | Fixture path pattern | JSON array | Row selector pattern | Adapter evidence |
| --- | --- | --- | --- | --- |
| `profile` | `personal_information/personal_information/personal_information.json` | `profile_user` | `#/profile_user/0` | `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:36`, `:325-331` |
| `messages` | `your_instagram_activity/messages/**/message_*.json` | `messages` | `#/messages/{index}` | Adapter discovers parts at `:30`, `:337`; reads the array at `:371`; iterates rows at `:378-410` |
| `liked_posts` | `your_instagram_activity/likes/liked_posts.json` | Root JSON array | `#/{index}` | Selected at `:31`; root list validated at `:434-437`; rows enumerated at `:437-459`; emitted `source_selector` at `:458` |
| `saved_posts` | `your_instagram_activity/saved/saved_posts.json` | Root JSON array | `#/{index}` | Selected at `:32`; root list validated at `:434-437`; rows enumerated at `:437-469`; emitted `source_selector` at `:468` |
| `saved_collections` | `your_instagram_activity/saved/saved_collections.json` | Root JSON array | `#/{index}` | Selected at `:33`; root list validated at `:560-563`; row selector built at `:569` |
| `post_comments` | `your_instagram_activity/comments/post_comments_1.json` | Root JSON array | `#/{index}` | Selected at `:34`; rows are the root object at `:485-502`; iterated at `:508-525` |
| `reel_comments` | `your_instagram_activity/comments/reels_comments.json` | `comments_reels_comments` | `#/comments_reels_comments/{index}` | Selected at `:35`; list key declared at `:487`; extracted at `:502`; iterated at `:508-525` |

The proposal's category list matches these seven selected categories (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:48`). The adapter only writes `source_selector` for valid liked/saved rows, saved-library rows, collection rows, and collection members (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:458`, `:468`, `:569`, `:610-613`); messages, comments, reel comments, and profile rows have no emitted row selector today.

## 3. Nested saved-collection media map

- The general nested source row is `#/{collection_index}/label_values/{field_index}/dict/{media_index}`. The adapter selects any `label_values` field whose `title` is `Media` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:584-586`), requires its `dict` to be a list (`:587-591`), enumerates each media entry (`:592-593`), and records that exact selector (`:610-613`).
- In every synthetic collection fixture, the `Media` field is index `4`, with two media entries:
  - `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json#/0/label_values/4/dict/0` is a valid Instagram post URL that matches a saved post (`:11-15`).
  - `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json#/0/label_values/4/dict/1` has a non-Instagram URL and is counted as an invalid post URL (`:16-20`; adapter logic at `:596-608`).
- The enclosing collection row is `#/0`; it has `Name`, `Type`, `Privacy`, `Update time`, and the `Media` field at indices `0-4` (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json:2-24`). The URL field within a nested row would be `#/0/label_values/4/dict/{media_index}/dict/0/value`, but the proposed nested source-row selector stops at the media entry (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:206`).
- This is the one fixture shape that can motivate a parent-eligible/nested-failed distinction required by the reviewer check (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:252`), but the adapter currently emits only aggregate counts, not per-row outcomes (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:539-551`, `:656-668`).

## 4. Existing fixture-case coverage

### 4.1 Structurally valid rows

- Profile: one row at `#/profile_user/0` in all four roots; the synthetic name is a candidate alias only, as specified at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:24-40` and parsed at `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:325-335`.
- Messages: `message_1.json#/messages/0-2` are valid rows with millisecond timestamps; `message_2.json#/messages/0-3` are valid rows with second timestamps, including two byte-identical rows at `#/messages/0` and `#/messages/1` (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_1.json:2-19`, `message_2.json:2-22`). The duplicate rows need occurrence-aware keys, as the proposal requires (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:188`).
- Liked posts and saved posts: rows `#/0` and `#/1` have valid Instagram URLs in the core, media-path, and unreadable-likes roots (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/likes/liked_posts.json:2-14`, `saved/saved_posts.json:2-36`).
- Saved collections: one structurally valid row at `#/0`, with one nested valid media reference at `#/0/label_values/4/dict/0` (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json:2-15`).
- Post comments: `#/0` and `#/1` have valid times; `#/1` has an empty comment value, which the adapter counts as no `nonempty_text` but not as a failed row (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/post_comments_1.json:2-12`; adapter `:517-524`).
- Reel comments: one valid row at `#/comments_reels_comments/0` (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/reels_comments.json:2-9`).

### 4.2 Malformed or field-invalid rows

| Case | Selector | Evidence | Current adapter treatment |
| --- | --- | --- | --- |
| Message with non-string sender and missing timestamp | `message_2.json#/messages/4` | `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_2.json:23-26` | `missing_sender` and `invalid_time`; no per-row outcome (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:382-395`) |
| Invalid liked-post URL | `liked_posts.json#/2` | `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/likes/liked_posts.json:15-20` | `invalid_post_url`; no emitted failed row (`:447-451`, `:458`) |
| Invalid saved-post URL | `saved_posts.json#/2` | `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_posts.json:37-42` | `invalid_post_url`; no emitted failed row (`:447-451`, `:468`) |
| Invalid comment time type | `post_comments_1.json#/2` | `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/post_comments_1.json:14-18` | `invalid_time`; no emitted failed row (`:520-524`) |
| Invalid nested collection URL | `saved_collections.json#/0/label_values/4/dict/1` | `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json:16-20` | `invalid_post_urls`; nested member is omitted (`:602-608`, `:610-613`) |
| Wrong-shape liked-post file, misleadingly named “unreadable” | `liked_posts.json` root object | `tests/fixtures/synthetic/instagram/preview_unreadable_likes/your_instagram_activity/likes/liked_posts.json:1` | Parsed successfully as an object, then `unknown_shape`; summary status becomes `unreadable` (`:429-436`, `:476-481`) |

No fixture contains a non-object item in any top-level array, although the adapter has `invalid_item` branches for messages, likes/saves, comments, and collection rows (`:379-381`, `:439-441`, `:510-512`, `:565-568`).

### 4.3 Share-bearing messages

- `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_1.json#/messages/2` has `content` plus a `share` object (`:13-18`). The same row appears in the absent-likes, unreadable-likes, and media-path roots.
- The adapter counts `"share" in item` as `with_share` without skipping the row (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:398-410`). The proposal requires share-bearing messages to remain eligible with separated payload roles (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:196`, `:242`, `:251`).
- The repairable `price â\u0082¬10` content is on the same row (`:16`; adapter repair at `:261-265`), but no repaired-text candidate is emitted.

### 4.4 Absent files

- `tests/fixtures/synthetic/instagram/preview_absent_likes/your_instagram_activity/` has only `comments/`, `messages/`, and `saved/`; `liked_posts.json` is intentionally omitted as specified at `opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:341-353`.
- The inventory adds an `expected_selected_missing` entry for that path (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:161-169`), and the action summary reports `source_files_found: 0`, `source_files_read: 0`, and `status: absent` (`:470-481`).
- This does **not** exercise a true filesystem-unreadable selected file. `preview_unreadable_likes` is a readable wrong-shape JSON file. The proposal requires unavailable files to have `null` row counts and a file-level outcome rather than zero (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:23`, `:179`, `:224`, `:250`).

### 4.5 Excluded media

- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/media/photos/local_photo.jpg` is discovered but excluded because it is not a selected fixed path or `message_*.json` under `messages/` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:48-57`). Excluded files are not hashed (`:140-143`).
- `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/messages/inbox/thread_alpha/message_3.json#/messages/0` references local, web-only, and missing media URIs at `photos`, `videos`, and `files` (`:7-15`). The fixture specification states that current aggregate preview ignores them (`opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:401-414`).
- The message loop only counts `content`, repair, owner-name candidates, and `share` presence (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:398-410`); no media-reference candidate or availability outcome exists.

## 5. Concrete row-ledger coverage gaps

1. **No row-level oracle exists.** The fixture specification records aggregate expectations only (`opencode/INSTAGRAM_SYNTHETIC_FIXTURE_SPEC.md:266-339`), while the proposal requires one outcome per attempted row, separate ledger totals, and invariant checks (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:177-199`, `:214-227`). There is no expected selector/disposition table to compare against.
2. **No emitted outcomes or manifest ledger fields.** The current manifest is inventory-only (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:179-187`) and the summary contains aggregate counters (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:631-673`). `outcomes.jsonl`, `reconciliation.json`, and `COMPLETE.json` are proposed but absent (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:30-36`).
3. **No `invalid_item` fixtures.** Every top-level array element in all four roots is an object, leaving adapter branches at `backend/src/littleinfinity/ingestion/adapters/instagram_json.py:379-381`, `:439-441`, `:510-512`, and `:565-568` unexercised.
4. **No intentional-skip fixture or versioned skip policy.** The two duplicated message rows (`message_2.json#/messages/0` and `#/messages/1`) are not deduplicated by the adapter; no fixture produces the proposed `intentionally_skipped` disposition or a reason code such as duplicate-shard replay suppression (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:21`, `:207`, `:242`).
5. **No true unavailable selected file.** There is no permission failure, malformed JSON, oversize file, non-regular file, symlink/path escape, or valid-but-empty selected array. The absent-likes root produces an inventory `absent` entry and zero action counts, which is not the proposed `null` row-count treatment (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:23`, `:224`, `:250`; adapter `:161-169`, `:476-481`). The “unreadable” root is only wrong-shape JSON (`:429-436`).
6. **Thin nested-ledger coverage.** There is exactly one collection row and two media references in each non-absent root: one valid/matching and one invalid URL (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/saved/saved_collections.json:2-24`). There is no nested intentional skip, unavailable member, duplicate occurrence, second `Media` field, empty collection, or second collection row with a parent-level failure. This is insufficient to test all nested dispositions or the parent/nested separation requirement (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:18`, `:252`).
7. **Malformed collection-parent branches are absent.** No fixture exercises missing `label_values`, missing `Name`, invalid `Update time`, non-list `Media.dict`, or non-object collection rows, although the adapter has dedicated branches for each (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:563-590`).
8. **Message media references cannot be reconciled.** `message_3.json` supplies local, web-only, and missing references (`tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/messages/inbox/thread_alpha/message_3.json:7-15`), but the adapter ignores `photos`, `videos`, and `files` (`:398-410`). There are no `media_ref` candidates or media-role outcomes (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:58`, `:197`).
9. **Payload roles are not separated.** The share-bearing message is present, but the adapter only increments `with_share` (`:409-410`); no authored/shared/boilerplate role metadata is emitted, so the proposal's share-role check cannot be verified from current outputs (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:196`, `:251`).
10. **Category-level file gaps are limited.** Only `liked_posts.json` has absent and wrong-shape variants. Profile, messages, saved posts, saved collections, post comments, and reel comments have no absent, unreadable, oversize, non-regular, or path-escape variant. A meaningful cross-category file-level ledger check therefore cannot be performed from the existing roots alone.

## 6. Handoff note

This document is a static fixture map only. It does not change parsing policy, fixture bytes, expected output contracts, or architecture decisions. Codex should use it to decide whether to add expected row-ledger outcomes and missing fixture cases before implementing the top-level and nested reconciliation slices.
