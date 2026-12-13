# Instagram local text-evidence retention brief

**Queue item:** `Q-IG-013`
**Date:** 2026-11-29
**Status:** Documents-only input for opencode/archive/Rohan decisions; not a retention authorization, importer change, or archive-cleanup approval.
**Boundary:** Static review of `opencode/archive/INSTAGRAM_IMPORT_PLAN.md`, `opencode/INSTAGRAM_DATA_FLOW_AUDIT.md`, `opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md`, `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md`, the current adapter, and the domain/time contracts. No `Data/` path was accessed or enumerated. No code, fixture, or `opencode/archive/` file was edited. No parser, test, formatter, network, install, migration, or build was run.

## Purpose and authority

This brief maps profile, message, share, and comment fields to the **minimum local evidence** needed for five future capabilities: exact search, attribution, date display, correction, and later reimport. It is a bridge between the read-only preview and a future vault import; it does not decide that retention is approved, that a name match is confirmed, or that any source archive may be removed.

The plan is explicit that text-row decisions cover redacted outcomes only and do not authorize durable retention, identity confirmation, external AI use, or media copying (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:98-107`). The current domain contract is v1, permits only `message_sent`, and states that comments, likes, saves, media, and observations require a versioned extension before implementation (`backend/src/littleinfinity/domain/records.py:21-23`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:117`). The data-flow audit already found that text rows are not preserved in current private outputs; action-row outcomes added later do not cover messages, comments, or profile (`opencode/INSTAGRAM_DATA_FLOW_AUDIT.md:95-98`, `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:125`).

## Minimum evidence common to every text-bearing row

Every retained text-bearing row needs enough evidence to answer: what source row was it, what text/role was retained, who/what it is attributed to, when it occurred or that the time is unknown, and how it can be rebuilt or corrected on reimport.

| Evidence component | Minimum local content | Contract / source basis |
| --- | --- | --- |
| Source locator | Relative source path, category, exact JSON pointer, and thread/file context where applicable. No absolute path as the only locator. | Plan requires relative path and selector provenance (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:42`, `:48-49`); current `Evidence` has `source_selector` (`backend/src/littleinfinity/domain/records.py:153-160`). |
| File provenance | Manifest/checksum reference, parser version, and policy/transform version. | `SourceProvenance` requires parser, parser version, and optional checksum (`backend/src/littleinfinity/domain/records.py:77-112`); plan requires hashes and versioned transforms (`:42`, `:76`). |
| Stable source key | Versioned key algorithm plus deterministic source key and occurrence disambiguator for exact repeats. Preview keys must remain preview-only. | Plan requires fingerprint algorithm version and occurrence numbering (`:54`, `:70`); text proposal forbids durable IDs in outcomes (`opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md:16-25`). |
| Text preservation | Original text string, normalized display/search string, `repaired` boolean, and transform version. Preserve the original; do not use a lossy global replacement. | Plan (`:76`); audit gap (`opencode/INSTAGRAM_DATA_FLOW_AUDIT.md:111`). Current `Evidence.retained_text` is one string, so original/normalized/version details need a versioned extension or namespaced `source_extension` decision (`backend/src/littleinfinity/domain/records.py:157-160`, `:63-74`). |
| Role and attribution | Fixed text-role code, sender/alias status code, and confirmation state. Raw names/values stay private evidence, never redacted outcomes. | Plan role list (`:64`), text-row decisions (`:102-106`), proposal status codes (`opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md:18-25`, `:42-65`). |
| Time | Raw source value, source field name/unit, normalized UTC value when valid, or explicit unknown; no fabricated date. | Plan (`:65`, `:77`); `TemporalValue` stores `value`, `precision`, `timezone_status`, and `original` (`backend/src/littleinfinity/domain/time.py:33-39`, `:75-83`). Millisecond precision is not yet in the v1 enum (`backend/src/littleinfinity/domain/time.py:20-24`). |
| Privacy | Per-record local search/analysis and external AI flags, with third-party and creator text excluded from owner claims. | `Privacy` fields (`backend/src/littleinfinity/domain/records.py:115-149`); plan category/role boundaries (`:23`, `:31-33`, `:72`, `:85`). |
| Review/correction | Link from event to evidence, review state, and a conflict-preserving correction path. Existing v1 enforces same source/record origin for linked evidence. | `EventRecord.evidence_ids` and bundle invariant (`backend/src/littleinfinity/domain/records.py:221-240`, `:462-484`); plan reimport conflict rule (`:54`, `:93`). |

## Field mapping by category

### 1. Profile

| Source field | Minimum retained evidence | Purpose | Privacy / role boundary |
| --- | --- | --- | --- |
| `profile_user[*].string_map_data.Name.value` | Selector for each visited profile row; original name; repaired/casefolded candidate; alias state `unconfirmed`; source file checksum/provenance; parser/policy versions. | Attribution candidate only; correction of alias mapping; reimport alias comparison. | Private alias metadata, not user-authored prose; no external AI; never `confirmed_owner` from name equality alone (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:62`, `:70`, `:104`). |
| Missing/non-string/unvisited profile row | Selector, fixed reason code, and no invented alias value. | Correction/reimport completeness. | Redacted diagnostics only; no raw value needed when absent or invalid. |

Current code reads only the first profile row and keeps only a casefolded in-memory candidate (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:463-475`), while the text decision visits every `profile_user[]` element (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:102`). The proposal maps the synthetic valid row to `#/profile_user/0` (`opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md:31-37`).

### 2. Message

| Source field | Minimum retained evidence | Purpose | Privacy / role boundary |
| --- | --- | --- | --- |
| `messages[i].content` | Raw string, normalized/repaired string, transform version, selector, role code `message_content_unreviewed`, occurrence number for repeats. | Exact search, dated excerpt, correction, reimport. | Owner-candidate only after explicit alias/account review; third-party text excluded from owner-claim extraction and external AI (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:23`, `:31-33`, `:92`, `:104-105`). |
| `sender_name` | Raw sender string, repaired/casefolded comparison form, fixed status: `current_name_match_candidate`, `nonmatching_unresolved`, or `unknown`. | Attribution and correction; reimport alias reconciliation. | Private; status is not confirmation; all sender states remain unconfirmed (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:104`; proposal `:44`, `:47`). |
| `timestamp_ms` / `timestamp` | Raw value, source field name, unit, normalized UTC when valid, explicit unknown when invalid/missing. | Date display and exact dated search. | Unknown time is kept separate, never inferred from file mtime (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:77`, `:95`). |
| Thread/file context | Relative message-part path, parent thread locator, array index, file checksum reference, parser/policy versions. | Stable source key, reimport, correction. | No absolute inbox path as sole evidence (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:42`, `:70`). |
| `photos` / `videos` / `files` | Separate `media_ref` signal with safe relative URI and later availability state. | Reimport and future media-availability slice. | No automatic fetch; media bytes are not evidence until selected, copied, and verified (`:9`, `:52`, `:68`, `:79`, `:105`). |

Current message parsing counts sender/time/content/share but writes no row output (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:477-552`); the audit lists the resulting text/time/selector/occurrence loss (`opencode/INSTAGRAM_DATA_FLOW_AUDIT.md:45-48`, `:97`). The synthetic matrix covers ms rows, seconds duplicates, aliases, malformed sender/time, and media refs (`opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md:70-83`; `opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:42-47`, `:53`, `:64-66`, `:77-78`).

### 3. Share payload

| Source field | Minimum retained evidence | Purpose | Privacy / role boundary |
| --- | --- | --- | --- |
| Message `share` presence | Same eligible message row plus a distinct source-level role `shared_content`; role code only in outcomes. | Keeps the message eligible while separating payload types. | Do not treat shared text as Rohan's authored prose from field presence alone (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:92`, `:105`). |
| `share.share_text` | Raw and normalized/repaired text with transform version, selector within the message, and provenance. | Exact search of quoted/shared content; correction; reimport. | Private and separate from `message_content_unreviewed`; excluded from owner-claim extraction and external AI by default (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:32`, `:78`, `:105`). |
| Share URL/link metadata | Original URL/metadata in private evidence with safe rendering; no fetch. | Attribution to shared target and later entity linking. | No automatic fetch; no raw URL in redacted outcomes (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:78`, `:107`). |
| Generic shared notices | Only retained under a versioned, reviewed boilerplate rule; no boilerplate label from field presence alone. | Prevents false authored-prose classification. | Decision deferred to Codex (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:105`). |

The current adapter only counts `with_share` and excludes shared rows from one owner-text counter (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:549-550`). The share-bearing synthetic row has repairable `content` plus `share` (`opencode/INSTAGRAM_ROW_LEDGER_FIXTURE_MAP.md:64-66`), and the text proposal requires content/share/media roles to remain separate (`opencode/INSTAGRAM_TEXT_ROW_POLICY_PROPOSAL.md:46`).

### 4. Post and reel comments

| Source field | Minimum retained evidence | Purpose | Privacy / role boundary |
| --- | --- | --- | --- |
| `string_map_data.Comment.value` | Raw and normalized/repaired comment text, transform version, selector, role `message_content_unreviewed` until reviewed, and `empty_text` marker when applicable. | Exact search, dated excerpt, correction, reimport. | Comment text is private; account-category candidate only, not confirmed speaker identity (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:104-106`). Empty text is eligible but not authored prose (`:106`). |
| `string_map_data.Time.timestamp` | Raw value, field name, seconds unit, normalized UTC when valid, explicit unknown when invalid. | Date display and exact dated search. | Do not invent a comment time or use file mtime (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:77`, `:106`). |
| Root/array selector | `post_comments_1.json#/{index}` or `reels_comments.json#/comments_reels_comments/{index}`. | Stable source key and reimport. | Post and reel selectors remain distinct even if both later share a `comment_posted` candidate type (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:106`; proposal `:52-66`). |
| Media target | Only source-provided media owner/target evidence; otherwise mark absent and invent nothing. | Correction and entity linking if available. | No URL from file name or row position (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:49`, `:107`). |

Current comment parsing produces only counts/windows/status and treats empty text as non-text (`backend/src/littleinfinity/ingestion/adapters/instagram_json.py:696-749`); the plan now allows empty text as an eligible row with a warning (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:106`). The audit identifies comment text, selectors, raw times, ordering, and invalid-row detail as lost if the archive is removed (`opencode/INSTAGRAM_DATA_FLOW_AUDIT.md:81-93`).

## Separation of text roles

| Role | Local treatment | Excluded from |
| --- | --- | --- |
| Owner-confirmed text | Only after explicit alias/account review; exact search and dated excerpts may use it then. | Preview outcomes and candidates must never assert this state (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:19`, `:31`, `:62`, `:70`, `:104`). |
| Owner-candidate text | Retain raw/normalized text with candidate status and selector; allow only policy-approved local preview/search after opencode/archive/Rohan decision. | Owner-claim summaries, confirmed-authored labels, external AI. Whether candidate text is locally searchable before confirmation remains open. |
| Third-party message/comment text | Retain privately with third-party attribution for context only. | Owner-claim extraction and external AI (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:23`, `:32`, `:85`, `:107`). |
| Creator content | Saved/liked captions and usernames remain quoted external evidence for saved-library search and attribution. | Rohan statements, owner-interest claims, external AI by default (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:17`, `:23`, `:33`, `:50`, `:72`, `:85`). |
| Shared content | Separate source-level role with original URL/text evidence. | Confirmed authored prose; automatic fetch and boilerplate inference without a reviewed rule (`:78`, `:92`, `:105`). |
| Profile aliases | Private alias candidate metadata. | User prose, durable provider identity, and external AI (`:62`, `:70`, `:104`). |

The current `Privacy` contract has only `local_search`, `local_analysis`, and `external_ai` booleans (`backend/src/littleinfinity/domain/records.py:115-149`). That is enough to express category flags, but not candidate-vs-confirmed review state; the plan says such review state is required (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:64-65`). How to represent both is an open contract decision.

## Purpose-by-purpose retention tests

A future retention design should be judged by these questions; this brief does not answer them by changing code.

1. **Exact search:** can an authorized local query return the original/normalized text with role, source selector, checksum reference, and date/unknown-date status without rereading the archive? The plan requires exact filtered search by role/date/source before semantic retrieval (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:72`, `:85`).
2. **Attribution:** can the UI show sender/comment author state, alias confirmation state, and third-party/creator separation without implying confirmation? (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:23`, `:54`, `:62`, `:104-106`).
3. **Date display:** can it display configured-timezone dates while preserving raw source value/unit and unknown time? Millisecond precision remains a contract gap (`backend/src/littleinfinity/domain/time.py:20-24`; `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:77`, `:117`).
4. **Correction:** can a reviewed alias, text repair, or role correction be attributed to a versioned policy without overwriting original evidence? The v1 bundle requires evidence links and source-origin consistency (`backend/src/littleinfinity/domain/records.py:462-484`), but no correction model was reviewed here.
5. **Later reimport:** can a partially overlapping export preserve stable source keys, occurrence disambiguators, selectors, prior review/correction state, and conflict flags? (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:54`, `:70`, `:93`).

## Concrete gaps and unresolved decisions for opencode/archive/Rohan

1. **Retention authorization:** decide whether any durable text vault write is approved; this brief only maps minimum evidence (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:100`, `:113-115`).
2. **Schema extension:** v1 supports only `message_sent` and one `Evidence.retained_text`; decide versioned event/evidence types for comments, share payloads, profile aliases, and media refs (`backend/src/littleinfinity/domain/records.py:21-23`, `:153-160`; `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:117`).
3. **Millisecond time model:** decide how `TemporalValue` should represent and display millisecond precision while preserving raw values (`backend/src/littleinfinity/domain/time.py:20-24`; `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:77`, `:117`).
4. **Role-to-privacy mapping:** decide exact `local_search`, `local_analysis`, and `external_ai` flags for owner-candidate, third-party, shared, and creator text; cloud generation remains disabled unless explicitly enabled (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:29`, `:31-33`, `:107`).
5. **Candidate search gate:** decide whether owner-candidate text is searchable before alias confirmation or only after review (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:19`, `:31`, `:104`).
6. **Boilerplate rule:** approve or reject a versioned, reviewed boilerplate classifier for shared notices (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:105`).
7. **Media evidence boundary:** decide whether message media refs are metadata only, copied bytes, or both; no automatic fetch or archive cleanup is authorized (`:9`, `:52`, `:68`, `:79`, `:115`).
8. **Correction/reimport conflicts:** decide conflict UI and precedence rules for changed text, sender aliases, role changes, and repeated payloads (`:54`, `:70`, `:93`).
9. **Archive cleanup:** keep blocked until exact search, attribution, backup/restore, and quality gates pass (`:113-115`).

## Handoff note

This brief does not change the architecture, authorize retention, or claim that current private outputs are a durable bundle. It identifies the field-level evidence needed if opencode/archive/Rohan later authorize a versioned contract extension and vault import. No `Data/` source was inspected, and no runtime behavior was verified.
