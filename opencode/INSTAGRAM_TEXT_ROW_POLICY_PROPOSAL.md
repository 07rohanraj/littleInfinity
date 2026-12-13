# Instagram text-row policy proposal

**Queue item:** `Q-IG-012`  
**Date:** 2026-11-29  
**Status:** Proposal for Codex decisions; not an implementation, architecture change, or confirmation of identity/retention policy.  
**Boundary:** Static inspection of `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, the current adapter, the synthetic fixture roots, `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, and prior reconciliation proposals. No `Data/` path was accessed or enumerated. No code or fixture was edited. No parser, CLI, test, network, install, migration, or build was run.

## Purpose

This proposal extends the action-row outcome pattern to profile, message, post-comment, and reel-comment rows. It proposes selectors, dispositions, redacted outcome fields, and focused synthetic cases. It does **not** decide that a name match confirms Rohan, that any text should be retained in a vault, or that media should be copied. Those remain opencode/archive/Rohan decisions.

Current code parses profile name, messages, and comments only into aggregate counts and windows (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:462-552`, `:696-749`). The earlier fixture map records that these categories have no row-level outcome oracle (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:82`). The plan requires preview-only candidates, redacted diagnostics, separate payload roles, and no durable IDs (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:48-54`, `:64-70`, `:78`, `:92-96`).

## Shared outcome shape

Reuse the existing outcome envelope: `outcome`, `source_row_key`, `source_row_key_scope`, `category`, `ledger`, `relative_path`, `selector`, `terminal_disposition`, `reason_code`, `warnings`, `time_status`, `parser_version`, `policy_version`, and `source_sha256_ref` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:347-387`). Proposed text-only additions:

| Proposed field | Contract |
| --- | --- |
| `sender_status` | `candidate_owner`, `other`, `alias_variant`, or `unknown`; fixed code only, never the raw sender string. |
| `owner_alias_state` | `candidate_unconfirmed` or `not_applicable`; never `confirmed_owner` in this preview. |
| `payload_roles` | Fixed role names such as `authored_text`, `shared_content`, `boilerplate`, `media_ref`, or `empty_text`; field names only. |
| `text_transform` | Transform policy ID and `repaired` boolean; no raw text. |
| `candidate_records` | Preview-only `{kind, deterministic_source_key, candidate_event_type}` entries; no durable IDs or PostgreSQL claims. |
| `redacted_diagnostics` | `{code, field_names}` entries with selectors/field names only. |

Outcomes must not contain raw `content`, `sender_name`, profile name, comment text, share text, share URL, media URI, absolute path, or other source values (`opencode/INSTAGRAM_RECONCILIATION_PROPOSAL.md:212`). This matches the current privacy boundary, where outcomes carry only relative paths, selectors, fixed codes, and manifest checksum references (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:369-386`).

## Category proposals

### 1. Profile

- **Top-level selector:** `personal_information/personal_information/personal_information.json#/profile_user/0`. The adapter currently reads only that first object and its `string_map_data.Name.value` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:464-471`; fixture `tests/fixtures/synthetic/instagram/preview_core/personal_information/personal_information/personal_information.json:1-9`).
- **Eligible proposal:** an object row with a string `Name.value` produces one `owner_alias_candidate` preview candidate with `owner_alias_state: "candidate_unconfirmed"`. The name match never sets `confirmed_owner` (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:62`, `:70`).
- **Failed proposal:** a non-object `profile_user` member, non-dict `string_map_data`, missing `Name`, or non-string/empty name produces a failed attempted row with a fixed reason such as `missing_name` or `invalid_item`. A missing/wrong-root file produces a file-level unavailable outcome and null row counts, consistent with the plan (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:94`).
- **Synthetic cases:** the core fixture covers the eligible name case. A temporary root is needed for wrong shape, missing `profile_user`, missing `Name`, and a second profile row to decide whether extra rows are attempted, skipped, or ignored.
- **Open decision:** whether profile belongs in a row ledger at all or remains a file-level alias candidate. This proposal recommends a single-row ledger for `#/profile_user/0` because it makes the candidate traceable.

### 2. Messages

- **Top-level selector:** `<message part relative path>#/messages/{index}`, with the thread locator taken from the file's relative parent directory. The adapter discovers all `message_*.json` parts and iterates `messages[]` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:477-518`). Fixtures provide `message_1.json#/messages/0-2`, `message_2.json#/messages/0-4`, and `message_3.json#/messages/0` (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_1.json:2-19`, `message_2.json:2-27`; `tests/fixtures/synthetic/instagram/preview_media_paths/your_instagram_activity/messages/inbox/thread_alpha/message_3.json:2-17`).
- **Eligible proposal:** an object row remains eligible when it can be audited by selector, even if time or sender is uncertain. Valid `timestamp_ms` takes precedence over seconds `timestamp`; this matches current behavior (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:527-537`). Eligible rows emit a `message_sent` preview candidate only under Codex's future retention decision; the outcome can still record eligibility.
- **Failed proposal:** a non-object array element fails with `invalid_item`. A wrong-shape file root or unreadable file is file-level unavailable. Other field failures should be warnings, not silent skips, unless Codex approves a versioned skip policy.
- **Unknown sender:** a non-string or missing `sender_name` should produce `sender_status: "unknown"` and no owner claim rather than being silently dropped. The core fixture has a non-string sender with no timestamp at `message_2.json#/messages/4` (`tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/messages/inbox/thread_alpha/message_2.json:23-26`). Current code only increments `missing_sender`/`invalid_time` (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:522-535`).
- **Unknown time:** missing or invalid both time fields should remain eligible with `time_status: "unknown"`, `unknown_time` warning, preserved raw field name/value in private evidence if later approved, and no fabricated UTC event time. The same malformed row at `message_2.json#/messages/4` exercises this case. This follows the plan's rule that unknown time is explicit and never fabricated (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:65`, `:77`).
- **Share and payload roles:** a `share` must not make the whole message skipped or failed (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:92`). Proposed roles are `authored_text` for `content`, `shared_content` for share payload text/link metadata, and `boilerplate` for recognized generic notices. The fixture `message_1.json#/messages/2` has both repairable content and a `share` object (`message_1.json:13-18`); current code only counts `with_share` and excludes shared rows from one owner-text counter (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:538-550`).
- **Provisional owner identity:** compare repaired/casefolded `sender_name` to the repaired/casefolded profile name only as a candidate. `message_2.json#/messages/2` is a lookalike alias and must stay unconfirmed; `#/messages/3` is a lowercase casefold candidate (`message_2.json:13-22`). Current code already casefolds both sides for aggregate candidate counts (`:543-552`), but emits no alias state.
- **Duplicates:** `message_2.json#/messages/0` and `#/messages/1` are byte-identical seconds-time rows. Proposal: separate attempts with an occurrence disambiguator, per the plan's no-collapse rule (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:54`, `:70`). Any `intentionally_skipped` treatment needs a versioned dedup policy approved by Codex.
- **Media references:** `message_3.json#/messages/0` has local, web-only, and missing URIs under `photos`, `videos`, and `files` (`message_3.json:3-16`). Proposal: do not mix them into the message top-level ledger; define a separate message-media ledger or explicit `media_ref` payload roles only after Codex decides. The plan requires safe relative URIs, availability states, and no automatic fetch (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:79`).
- **Open decisions:** unknown sender eligibility, unknown-time eligibility, exact role names and boilerplate rules, duplicate-skip policy, and whether message media refs are in scope.

### 3. Post comments

- **Top-level selector:** `your_instagram_activity/comments/post_comments_1.json#/{index}`. The adapter treats this file as a root list (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:696-720`; fixture `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/post_comments_1.json:1-20`).
- **Eligible proposal:** an object row with a dict `string_map_data` and string `Comment.value` remains eligible. `#/0` is the normal authored-text case (`:2-7`). `#/1` has an empty string comment (`:8-13`); proposal: eligible with `empty_text` warning and no authored-text candidate unless Codex decides empty comments should be retained as evidence.
- **Failed proposal:** non-object rows fail with `invalid_item`; missing/non-dict `string_map_data` fails with `missing_fields`; non-string `Comment.value` fails with `invalid_comment_text`. A wrong-shape root or unreadable file is file-level unavailable.
- **Unknown time:** `Time.timestamp` should preserve its raw value and unit. `#/2` has a string timestamp (`post_comments_1.json:14-18`); proposal: eligible with `unknown_time` and no UTC time, not failed, because the comment text is still identifiable. Current code counts `invalid_time` without a row outcome (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:732-737`).
- **Media owner:** no fixture supplies a media owner URL. Do not invent one; record `media_owner_status: "absent"` only if Codex adds that field (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:47`).
- **Open decisions:** empty-comment candidate policy, invalid-time eligibility, and whether media-owner absence is a warning or simply not applicable.

### 4. Reel comments

- **Top-level selector:** `your_instagram_activity/comments/reels_comments.json#/comments_reels_comments/{index}`. The object-root list key is declared and read by the adapter (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:697-720`; fixture `tests/fixtures/synthetic/instagram/preview_core/your_instagram_activity/comments/reels_comments.json:1-10`).
- **Eligible/failed proposal:** mirror post comments with the object-root selector retained. `#/comments_reels_comments/0` is the normal eligible authored-text case (`reels_comments.json:2-9`).
- **Unknown time/sender:** mirror post comments; sender is not present in the fixture, so owner attribution should be `not_applicable` until a source field is identified. Do not infer a reel owner from the file name.
- **Open decisions:** whether reel comments need a distinct event type or the same `comment_posted` preview kind with a source-category label.

## Concrete synthetic case matrix

| Proposed case | Selector | Fixture evidence | Proposed disposition / notes |
| --- | --- | --- | --- |
| Profile name valid | `personal_information/.../personal_information.json#/profile_user/0` | profile fixture `:1-9` | Eligible owner alias candidate, unconfirmed. |
| Message with ms time, owner text | `message_1.json#/messages/0` | `message_1.json:3-7` | Eligible; `sender_status: candidate_owner`; `authored_text`. |
| Message from other sender | `message_1.json#/messages/1` | `message_1.json:8-12` | Eligible; `sender_status: other`; excluded from owner claims. |
| Share-bearing + repairable text | `message_1.json#/messages/2` | `message_1.json:13-18` | Eligible; `authored_text` + `shared_content`; repair transform version required. |
| Duplicate seconds-time rows | `message_2.json#/messages/0-1` | `message_2.json:3-12` | Separate attempts unless a versioned skip policy is approved. |
| Lookalike and lowercase aliases | `message_2.json#/messages/2-3` | `message_2.json:13-22` | Unconfirmed alias vs casefold candidate; no confirmation. |
| Non-string sender, no time | `message_2.json#/messages/4` | `message_2.json:23-26` | Unknown sender/time proposal; no owner claim, no fabricated UTC. |
| Local/web/missing media refs | `message_3.json#/messages/0` | `message_3.json:3-16` | Separate media decision required; no automatic fetch. |
| Valid post comment | `post_comments_1.json#/0` | `post_comments_1.json:2-7` | Eligible authored text. |
| Empty post comment | `post_comments_1.json#/1` | `post_comments_1.json:8-13` | Eligible with `empty_text` warning proposal. |
| Invalid comment time type | `post_comments_1.json#/2` | `post_comments_1.json:14-18` | Unknown-time proposal; no UTC time. |
| Valid reel comment | `reels_comments.json#/comments_reels_comments/0` | `reels_comments.json:2-9` | Eligible; object-root selector preserved. |

## Gaps required for focused tests

1. **No expected row oracle exists** for these four categories; fixtures have aggregate expectations only (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:82`). A future work order should define expected selectors, dispositions, warnings, and roles.
2. **No non-object rows exist** in message, comment, or profile arrays, leaving `invalid_item` branches unexercised (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:84`; adapter `:519-521`, `:722-724`).
3. **No file-level variants** exist for profile, messages, post comments, or reel comments: absent, wrong root, invalid JSON, oversize, non-regular, and path escape are not covered (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:91`).
4. **No intentional-skip policy or fixture** exists; the duplicate message rows need a decision before any `intentionally_skipped` outcome (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:85`).
5. **Payload roles are not separated** today; `share` presence is only counted, and repaired text is not emitted (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:90`, `:66`; adapter `:538-550`).
6. **Message media refs have no ledger or outcome**, despite the local/web/missing fixture (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:89`).
7. **Alias confirmation state is absent**. Current matching is candidate-only, and the fixture includes a lookalike that must not become confirmed (`opencode/INSTAGRAM_DATA_FLOW_AUDIT.md:113`; `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:62`, `:70`).
8. **Text-repair provenance is incomplete**. Current `_text_field` has no transform version, while the plan requires a versioned transform (`opencode/INSTAGRAM_DATA_FLOW_AUDIT.md:111`; `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:76`).

## Decisions requested from Codex

1. Approve or replace the profile single-row ledger proposal.
2. Decide whether unknown sender and unknown time remain eligible with warnings or become failed rows.
3. Approve role names and a boilerplate rule for share-bearing messages.
4. Decide duplicate-row policy: separate attempts by default or a versioned `intentionally_skipped` rule.
5. Decide empty-comment and invalid-comment-time dispositions.
6. Decide whether message media references enter a separate ledger in this preview or remain out of scope.
7. Approve the proposed redacted outcome fields and policy-version identifiers.
8. Confirm that all owner-identity outputs remain `candidate_unconfirmed` until a separate explicit review.
