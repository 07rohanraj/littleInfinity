# Instagram synthetic fixture specification

**Queue item:** `Q-IG-002`  
**Date:** 2026-11-29  
**Deliverable:** This specification only. No fixture files, tests, application code, or `Data/` paths were created, opened, or changed.

All names, captions, URLs, shortcodes, and timestamps below are invented. Use `example.invalid` for non-Instagram URLs. Do not use real export content.

## 1. Purpose and fixture naming

The fixtures should exercise the read-only preview's selected categories without proving anything about a real account. They model shapes from `opencode/archive/INSTAGRAM_IMPORT_PLAN.md` and the hazards in `opencode/INSTAGRAM_IMPORT_REFERENCES.md`: numbered message parts, both timestamp units, strict text repair, creator attribution, split actions, absent/unreadable categories, and local/web-only/missing media.

Proposed future directories, named here only:

- `tests/fixtures/synthetic/instagram/preview_core/`
- `tests/fixtures/synthetic/instagram/preview_absent_likes/`
- `tests/fixtures/synthetic/instagram/preview_unreadable_likes/`
- `tests/fixtures/synthetic/instagram/preview_media_paths/`

Each root contains the standard `your_instagram_activity/` tree plus `personal_information/personal_information/personal_information.json`.

## 2. Core fixture: `preview_core`

### 2.1 Profile and owner ambiguity

`personal_information/personal_information/personal_information.json`:

```json
{
  "profile_user": [
    {
      "string_map_data": {
        "Name": {"value": "Fixture Owner"}
      }
    }
  ]
}
```

The profile name is a **candidate alias only**. Do not add a confirmed-owner flag. Message senders include an exact current-name match, a case/name variant, and a lookalike display name that must not be merged.

### 2.2 Split messages, both timestamp units, repair, duplicate, share

`your_instagram_activity/messages/inbox/thread_alpha/message_1.json`:

```json
{
  "messages": [
    {
      "sender_name": "Fixture Owner",
      "timestamp_ms": 1710000000123,
      "content": "Synthetic owner note with a long enough sentence for the thirty character check."
    },
    {
      "sender_name": "Other Person",
      "timestamp_ms": 1710000000000,
      "content": "Synthetic incoming context for attribution review."
    },
    {
      "sender_name": "Fixture Owner",
      "timestamp_ms": 1709999999000,
      "content": "price â\u0082¬10",
      "share": {"link": "https://example.invalid/shared-post"}
    }
  ]
}
```

`your_instagram_activity/messages/inbox/thread_alpha/message_2.json`:

```json
{
  "messages": [
    {
      "sender_name": "Fixture Owner",
      "timestamp": 1709000000,
      "content": "Synthetic seconds-only owner note that also clears the thirty character threshold."
    },
    {
      "sender_name": "Fixture Owner",
      "timestamp": 1709000000,
      "content": "Synthetic seconds-only owner note that also clears the thirty character threshold."
    },
    {
      "sender_name": "Fixture Owner Alias",
      "timestamp": 1708999990,
      "content": "Synthetic lookalike display name that must remain unconfirmed."
    },
    {
      "sender_name": "fixture owner",
      "timestamp": 1708999980,
      "content": "Synthetic lower-case owner alias that should casefold to the candidate."
    },
    {
      "sender_name": 123,
      "content": "Malformed sender synthetic record."
    }
  ]
}
```

Notes:

- The two identical seconds-only records are two source records. A later canonical importer must disambiguate them by occurrence; the preview must not collapse them.
- `"fixture owner"` casefolds to the current profile name; it is a candidate, not a confirmation.
- `"Fixture Owner Alias"` is not the same alias as `"Fixture Owner"`.
- The non-string sender and missing timestamp are intentional failure cases.
- `\u0082` must be represented as a JSON escape. Strict `latin1 -> utf-8` repair yields `€`; the original string stays in evidence.

### 2.3 Liked and saved overlap

`your_instagram_activity/likes/liked_posts.json`:

```json
[
  {
    "timestamp": 1709000100,
    "label_values": [
      {"label": "URL", "value": "https://www.instagram.com/p/AAAAAAAAAAA/"},
      {"label": "Caption", "value": "Synthetic creator caption Alpha."}
    ]
  },
  {
    "timestamp": 1709000200,
    "label_values": [
      {"label": "URL", "value": "https://instagram.com/reel/BBBBBBBBBBB/"}
    ]
  },
  {
    "timestamp": 1709000300,
    "label_values": [
      {"label": "URL", "value": "https://example.invalid/p/CCCCCCCCCCC/"}
    ]
  }
]
```

`your_instagram_activity/saved/saved_posts.json`:

```json
[
  {
    "timestamp": 1708000000,
    "label_values": [
      {"label": "URL", "value": "https://www.instagram.com/p/AAAAAAAAAAA/"},
      {"label": "Caption", "value": "Synthetic creator caption â\u0082¬ beta."},
      {"label": "Title", "value": "Synthetic title"},
      {
        "title": "Owner",
        "dict": [
          {
            "dict": [
              {"label": "Username", "value": "Creator Alpha"}
            ]
          }
        ]
      }
    ]
  },
  {
    "timestamp": 1708000100,
    "label_values": [
      {"label": "URL", "value": "https://instagram.com/reel/BBBBBBBBBBB/"},
      {"label": "Caption", "value": "Synthetic creator caption Bravo."},
      {
        "title": "Owner",
        "dict": [
          {
            "dict": [
              {"label": "Username", "value": "Creator Bravo"}
            ]
          }
        ]
      }
    ]
  },
  {
    "timestamp": 1708000200,
    "label_values": [
      {"label": "URL", "value": "not-a-url"}
    ]
  }
]
```

Expected overlap: post keys `p:AAAAAAAAAAA` and `reel:BBBBBBBBBBB`. Like and save actions remain separate events with their own timestamps. Captions are creator text, never owner statements.

### 2.4 Saved collections

`your_instagram_activity/saved/saved_collections.json`:

```json
[
  {
    "label_values": [
      {"label": "Name", "value": "Fixture Board"},
      {"label": "Type", "value": "saved_posts"},
      {"label": "Privacy", "value": "private"},
      {"label": "Update time", "timestamp_value": 1708000500},
      {
        "title": "Media",
        "dict": [
          {
            "dict": [
              {"label": "URL", "value": "https://www.instagram.com/p/AAAAAAAAAAA/"}
            ]
          },
          {
            "dict": [
              {"label": "URL", "value": "https://example.invalid/p/EEEEEEEEEEE/"}
            ]
          }
        ]
      }
    ]
  }
]
```

The collection update time is not a save date for individual posts. Each `Media.dict` entry has one URL. Of the two media references, one member matches a saved post; one URL is invalid and must not be fabricated into an entity.

### 2.5 Comments

`your_instagram_activity/comments/post_comments_1.json`:

```json
[
  {
    "string_map_data": {
      "Comment": {"value": "Synthetic owner comment with enough text for review."},
      "Time": {"timestamp": 1707000000}
    }
  },
  {
    "string_map_data": {
      "Comment": {"value": ""},
      "Time": {"timestamp": 1707000100}
    }
  },
  {
    "string_map_data": {
      "Comment": {"value": "Synthetic comment with an invalid time type."},
      "Time": {"timestamp": "1707000200"}
    }
  }
]
```

`your_instagram_activity/comments/reels_comments.json`:

```json
{
  "comments_reels_comments": [
    {
      "string_map_data": {
        "Comment": {"value": "Synthetic reel comment."},
        "Time": {"timestamp": 1707000200}
      }
    }
  ]
}
```

The preview does not infer an owner from comment text. Later owner-statement search needs explicit alias confirmation.

## 3. Expected core-fixture diagnostics and counts

The summary is redacted: no caption, sender name, profile name, URL, or message text in stdout. Private JSON outputs may contain creator text and URLs.

### 3.1 Summary status

- `status: "partial"` because several category statuses are `partial`.
- `diagnostics: []`: all selected files are readable list/object shapes. Invalid items, missing fields, invalid times, and invalid URLs are counted in category summaries rather than emitted as exceptions.
- `coverage_warning`: export records are not a complete account history.
- `parser_version: "instagram-preview-1"` (or the current constant).

### 3.2 Messages

| Field | Expected value |
| --- | --- |
| `json_parts_found`, `json_parts_read` | `2`, `2` |
| `threads_read` | `1` |
| `records` | `8` |
| `invalid_item` | `0` |
| `missing_sender` | `1` |
| `invalid_time` | `1` |
| `timestamp_ms_fields` | `3` |
| `timestamp_seconds_fallbacks` | `4` |
| `content_fields` | `8` |
| `repairable_content_fields` | `1` |
| `with_share` | `1` |
| `owner_match_basis` | `current_profile_name_candidate_only` |
| `candidate_owner_messages` | `5` |
| `candidate_owner_content` | `5` |
| `candidate_owner_text_without_share` | `4` |
| `candidate_owner_text_30_plus` | `4` |
| `window` | first `2024-02-27T02:13:00Z`; last `2024-03-09T16:00:00.123000Z` |
| `status` | `partial` |

No `Confirmed as you` state should be produced.

### 3.3 Actions

| Field | Liked | Saved |
| --- | --- | --- |
| `records` | `3` | `3` |
| `invalid_item` | `0` | `0` |
| `invalid_time` | `0` | `0` |
| `invalid_post_url` | `1` | `1` |
| `valid_post_url` | `2` | `2` |
| `nonempty_creator_caption` | `1` | `2` |
| `source_files_found`, `source_files_read` | `1`, `1` | `1`, `1` |
| `unique_posts` | `2` | `2` |
| `status` | `partial` | `partial` |

Liked window: first `2024-02-27T02:15:00Z`, last `2024-02-27T02:18:20Z`.  
Saved window: first `2024-02-15T12:26:40Z`, last `2024-02-15T12:30:00Z`.

### 3.4 Saved library, collections, overlap

- `saved_post_library.json`: `2` rows, sorted newest save first: `reel:BBBBBBBBBBB`, then `p:AAAAAAAAAAA`.
- The `p:AAAAAAAAAAA` row has `creator_caption.repaired: true`; `creator_title` is present only on that row; `creator_username` is `Creator Alpha`.
- The `p:AAAAAAAAAAA` row has one collection selector: `your_instagram_activity/saved/saved_collections.json#/0`. The collection row itself records the member-specific selector `your_instagram_activity/saved/saved_collections.json#/0/label_values/4/dict/0`.
- `saved_collections`: `records: 1`, `nonempty: 1`, `media_references: 2`, `valid_post_urls: 1`, `invalid_post_urls: 1`, `matching_saved_posts: 1`, `source_files_found: 1`, `source_files_read: 1`, `status: partial`, update-time window `2024-02-15T12:35:20Z`.
- `both_liked_saved.json` and `liked_and_saved_unique_posts`: `2` keys/posts, with separate liked and saved action arrays.

### 3.5 Comments

| Field | `post_comments` | `reel_comments` |
| --- | --- | --- |
| `records` | `3` | `1` |
| `invalid_item` | `0` | `0` |
| `missing_fields` | `0` | `0` |
| `nonempty_text` | `2` | `1` |
| `invalid_time` | `1` | `0` |
| `source_files_found`, `source_files_read` | `1`, `1` | `1`, `1` |
| `status` | `partial` | `available` |

Post-comment window: first `2024-02-03T22:40:00Z`, last `2024-02-03T22:41:40Z`. Reel-comment window: `2024-02-03T22:43:20Z`.

## 4. Variant: `preview_absent_likes`

Start from `preview_core`; omit `your_instagram_activity/likes/liked_posts.json`.

Expected changes:

- `actions.liked`: all counts `0`; `source_files_found: 0`; `source_files_read: 0`; `unique_posts: 0`; `window: null`; `status: absent`.
- No exception diagnostic is required for absence; the category status must carry it.
- `liked_and_saved_unique_posts: 0` and `both_liked_saved.json` is empty because no liked actions exist.
- Global `status: "partial"` because a category status is not `available`.
- All other categories retain core counts.

This fixture verifies that an absent category is not reported as zero activity.

## 5. Variant: `preview_unreadable_likes`

Start from `preview_core`; replace only `liked_posts.json` with:

```json
{"unexpected": "shape"}
```

Expected changes:

- Diagnostic: `{"category": "liked", "code": "unknown_shape"}`.
- `actions.liked`: all counts `0`; `source_files_found: 1`; `source_files_read: 0`; `unique_posts: 0`; `window: null`; `status: unreadable`.
- `liked_and_saved_unique_posts: 0`.
- Global `status: "partial"`.
- No caption, sender, or file content in the diagnostic.
- All other categories retain core counts.

This separates unreadable from absent and from valid-but-empty.

## 6. Variant: `preview_media_paths`

Add one file under the core tree:

`your_instagram_activity/messages/inbox/thread_alpha/message_3.json`:

```json
{
  "messages": [
    {
      "sender_name": "Fixture Owner",
      "timestamp_ms": 1710000001000,
      "content": "Synthetic message with local and remote media references.",
      "photos": [
        {"uri": "your_instagram_activity/media/photos/local_photo.jpg"}
      ],
      "videos": [
        {"uri": "https://example.invalid/video.mp4"}
      ],
      "files": [
        {"uri": "your_instagram_activity/media/files/missing_file.jpg"}
      ]
    }
  ]
}
```

Expected current aggregate-preview changes:

- `messages.json_parts_found` and `json_parts_read`: `3`.
- `messages.records`, `content_fields`, `candidate_owner_messages`, `candidate_owner_content`, `candidate_owner_text_without_share`, and `candidate_owner_text_30_plus`: each +1.
- `timestamp_ms_fields`: `4`; `timestamp_seconds_fallbacks` remains `4`.
- Last message window becomes `2024-03-09T16:00:01Z`.
- `messages.media_availability`: `local: 1`, `web_only: 1`, `missing: 1`, `unsafe: 0`.
- `messages.media_availability_policy`: `media-availability-1`; parser version is `instagram-preview-10-media-availability`.
- `candidate_counts.message_media_candidates`: `3`, one per media reference.
- The `message_3.json` outcome carries `media_availability: ["local", "web_only", "missing"]` and selectors `messages/0/photos/0`, `messages/0/videos/0`, and `messages/0/files/0`.

Current media availability contract:

- `http` and `https` references are `web_only`; an existing regular file under the export root is `local`; a missing local path is `missing`.
- Absolute paths, `..` traversal, UNC/network paths, unsupported schemes, non-string references, directories, symlink escapes, malformed URLs, and path-resolution failures are `unsafe`. One unsafe reference adds an `unsafe_media_ref` warning without retaining its URI.
- Outcomes, summary, report, and CLI stdout retain only field selectors and redacted counts; no URL, media URI, or media filename is emitted.
- No automatic fetch, file copy, retained hash, or media bytes are produced by the preview.
- A native Windows junction exercises an actual filesystem escape, while symbolic-link creation itself may require elevated privileges. Resolution and symlink-error branches also have deterministic patched coverage.
- Per-message media references are capped at `1,000`. Exceeding the cap fails closed with `media_ref_limit_reached` before prior output targets are replaced.

## 7. Cross-fixture invariants

1. Every count is a count of export records, not lifetime activity.
2. No fixture contains real personal data, real captions, real usernames, or real post URLs.
3. No fixture claims confirmed ownership; current-name matches remain candidates.
4. Creator captions and usernames are labelled creator/external evidence, never owner statements.
5. Like and save events stay distinct even when post keys match.
6. Invalid or absent data is reported as unknown/unreadable/absent, never silently converted to zero activity.
7. Diagnostics contain `category` and `code` only; `status` lives in category summaries. Diagnostics never contain message text, caption text, sender names, or absolute source paths.
8. Media paths are references only; no media bytes are required for these fixtures.

## 8. Read-only preview verifier

`backend/src/littleinfinity/ingestion/instagram_preview_verifier.py` independently recomputes the manifest, outcome, candidate, warning, and unavailable-file equations from a generated preview. `scripts/verify_instagram_preview.py` exposes it as a read-only CLI. Neither module imports a vault, fetches media, calls the network, writes files, or claims a durable import.

Generate synthetic output outside Git and verify it:

```powershell
python scripts/instagram_export_preview.py tests/fixtures/synthetic/instagram/preview_core --private-output-dir Data/tmp_ig_bundle023_check
python scripts/verify_instagram_preview.py Data/tmp_ig_bundle023_check
```

Expected verifier counts for these fixtures at parser `instagram-preview-10-media-availability`:

| Fixture | Files | Selected | Attempted | Eligible | Failed | Unavailable files |
| --- | --- | --- | --- | --- | --- | --- |
| `preview_core` | 8 | 8 | 22 | 19 | 3 | 0 |
| `preview_absent_likes` | 8 | 8 | 19 | 17 | 2 | 1 |
| `preview_media_paths` | 10 | 9 | 23 | 20 | 3 | 0 |
| `preview_unreadable_likes` | 8 | 8 | 19 | 17 | 2 | 1 |

A valid legacy flat preview contains `"status": "verified"` and `"artifact_kind": "read_only_preview"`. A valid bundle contains `"status": "verified"` and `"artifact_kind": "read_only_preview_bundle"` plus `generation`, `marker_version`, `parser_version`, and `counts`. Rejections exit `2` and print only `{"status": "rejected", "artifact_kind": "<kind>", "code": "<fixed_code>"}` on stderr with no source path or private value. Focused tests cover missing or altered outcomes, ledger and candidate mismatches, altered checksums, missing artifacts, unavailable-count zero disguises, and completion-marker rejection. `Data/tmp_ig_bundle023_check` is a disposable synthetic output and must not be committed.

## 9. Versioned preview bundle

`backend/src/littleinfinity/ingestion/instagram_preview_bundle.py` publishes previews without exposing an in-progress write:

```text
<private-output-dir>/
  .staging/                         # disposable, never a readable generation
  generations/
    preview-<utc-timestamp>-<hex>/
      preview.json
      manifest.json
      outcomes.jsonl
      reconciliation.json
      both_liked_saved.json
      saved_post_library.json
      saved_collections.json
      COMPLETE.json                 # marker written last
```

The marker has marker version `preview-bundle-complete-1`, artifact kind `read_only_preview_bundle`, writer policy `writer-2-versioned-bundle`, the generation id, parser version, and the size plus `sha256:<hex>` for every artifact. The writer renders into `.staging`, writes `COMPLETE.json` last, then atomically publishes the directory under `generations/`; a failure before publication leaves prior generations untouched. Reconciliation records the same marker version as `completion_marker` and the bundle writer policy.

The verifier auto-detects a directory containing `generations/`, selects the lexicographically latest generation, validates the marker and every listed size/checksum, then runs the existing preview verifier with the expected completion marker. A missing or altered marker/artifact is rejected with a fixed code such as `bundle_marker_missing`, `bundle_marker_invalid`, `bundle_artifact_missing`, or `bundle_checksum_mismatch`. Older generations are not deleted in this implementation. A bundle is still a read-only preview, not a durable import.
