# Export value and ingestion plan

**Prepared:** 10 December 2026. **Scope of inspection:** Rohan asked the previous agent to inspect `Data/` to plan useful information from each export. I used directory/file metadata, ZIP central-directory listings, aggregate counts and selected JSON schema keys. I did not copy personal text, photos, messages, page titles, addresses or filenames into this document, run an import, or authorize OpenCode to access raw exports. The source files remain untouched. `Data/instagram_analysis` is prior private analysis output, not an independent source.

This plan extends the [source-neutral architecture](PROJECT_MASTER_PLAN.md), [data and retention rules](DATA_AND_RETENTION.md), [feature handoff](FEATURE_ARCHITECTURE_HANDOFF.md) and [whole-project roadmap](PROJECT_COMPLETION_ROADMAP.md). Source priorities here are recommendations to validate with Rohan's useful questions. A source-specific real import still needs retained-field choices, bounded preview, reconciliation, privacy controls and a verified backup/restore.

## 1. What is present

| Export area | Structural evidence seen | Main opportunity | Main caution |
| --- | --- | --- | --- |
| ChatGPT | 1,050 files, about 455 MiB; 28 conversation JSON shards containing 2,716 conversations and 42,402 message nodes; 1,008 `.dat` assets plus manifest/library metadata. | Search Rohan's own questions, projects, decisions and follow-ups with exact conversation context and dates. | Assistant output, generated recaps and internal/thought content are not Rohan-authored facts. Conversation branches and asset links require explicit handling. |
| Notion | 4,667 Markdown files and 136 CSV files, about 2.25 MiB total; CSVs contain about 4,356 rows across 142 distinct property names. | Durable notes, project pages, structured tasks/statuses/tags and links between pages. | Markdown pages and CSV rows may represent the same Notion item; filename/title alone is not a stable identity. Many pages are short. |
| Instagram | 437 files, about 176 MiB; messages dominate file count, while likes and messages dominate JSON volume. Existing source mapping covers saved posts, collections, likes, comments and message parts. | Saved library, creator/caption search, like/save overlap and attributed conversation evidence. | Third-party text and creator captions are distinct from Rohan's words. Missing dates and media references remain explicit. |
| Google Takeout | 14 ZIP archives total about 80.44 GiB, plus an unpacked Photos/Chat subset about 9.91 GiB. ZIP directory listings show many services; YouTube media and Photos dominate bytes. | Keep, Tasks, Calendar, selected Drive documents, mail, activity and media metadata can add contrasting evidence. | Do not count ZIP and unpacked files as unique content without checksum comparison. Large media, health, location, contacts and financial records need separate scope and storage decisions. |

The 14 ZIP archives were inspected through their central directories only; they were **not extracted**. Their directory entries include about 64.92 GiB of YouTube/YouTube Music content, 11.81 GiB of Google Photos, 2.28 GiB of Drive and 1.39 GiB of Mail. These are uncompressed entry sizes, not a forecast of retained vault size. The existing unpacked Photos files may overlap the ZIP entries. The current Google Chat export has a single `user_info.json`-shaped file; it does not establish that chat messages are available. The one Gemini file is HTML; its useful fields remain unverified.

## 2. The useful questions to build for

Start with questions that can be answered from retained, attributable evidence, then measure whether the answer is worth the cost of keeping that source:

1. **Find a specific record:** “Where did I write about this project or idea?” Search exact text across Notion notes, Rohan-authored ChatGPT prompts, approved Instagram comments/messages, Keep and selected Drive documents. Show the source, date precision and original excerpt.
2. **Recover context:** “What was I working on around this time?” Join dated notes, tasks, calendar entries and source activity on a timeline without treating missing exports as inactivity.
3. **Review decisions and goals:** “What did I intend, choose or later change?” Extract candidates only from attributed Rohan-authored text; separate a statement at the time from an assistant suggestion and later reflection. Every candidate opens its original evidence.
4. **Revisit saved material:** Browse Instagram saved/liked posts and later approved YouTube/Chrome saved items. Keep a save/like/watch distinction; shared content is not proof of endorsement or a personal belief.
5. **See recurring interests:** Count topics in a declared eligible corpus with coverage, denominator and exclusions; distinguish Rohan's authored discussion from creator/assistant material. A top search hit is an example, not a population count.
6. **Find files and moments:** Search selected Drive/Notion/Photos/Recorder metadata by date, label and source. Original image/video/audio bytes are optional; metadata-only results must say when the original is unavailable after inbox removal.

These are candidate journeys, not claims that the current app can answer them. Use a small owner-reviewed reference set to decide which source adapter earns priority.

## 3. Source-neutral contract for every adapter

Each adapter should supply `detect → inventory → bounded preview → stream canonical candidates` through the common folder/ZIP reader. The shared pipeline owns approval, field policy, stable IDs, persistence, reconciliation and privacy; a source adapter owns only its export format. A ZIP part is a container, not a source. Do not make an Instagram- or Google-only database or upload endpoint.

For every selected input unit, retain source family/account, export/container ID, relative selector, byte size and digest, adapter/canonical/policy versions, coverage window and outcome counts. Approval must bind to the bytes later consumed; if a folder file or ZIP entry changes, stop that unit for a new preview. Record `enumerated = imported + matched/updated + intentionally skipped + failed`; unreadable files have unknown row counts, never zero. Keep original evidence text and relevant source fields in PostgreSQL so exact quotations, corrections and future reindexing survive inbox removal. Keep separate `event`, `document`, `observation`, `entity`, `relationship` and `derived interpretation` roles; do not force notes, photos or health measurements into a message/post shape.

Every item needs source ID, stable source key or reviewable collision, immutable retained evidence revision, author/actor role, original time and precision, privacy category, and dependency links for derivatives. Missing speaker, timezone or date stays unknown. An assistant response, a copied quote, a creator caption and a message from another person never become Rohan-authored evidence by name matching. A user rejection of a generated interpretation invalidates dependent conclusions without rewriting source evidence.

**Storage recommendation:** PostgreSQL is the authoritative store for approved original text, structured records, provenance, corrections and policy. Keep one source-text representation plus versioned normalized/indexed derivatives; avoid full-text copies per feature. Selected binary media, if approved, belongs in private content-addressed file storage with database references and coordinated encrypted backup. Do not put the roughly 80 GiB of Google media into PostgreSQL or a vector index by default. Measure text, media, index, staging, backup and restore space separately before any large real import. A vector entry is an aid to search, never the only retained evidence.

## 4. Adapter plans by export

### A. ChatGPT: conversations and linked assets

**Observed structure:** `conversations-000.json` through `conversations-027.json` hold lists of conversation objects. A conversation has ID, create/update time, title and a node `mapping`; nodes carry parent links and optional messages with author, content type/parts, time and metadata. The aggregate roles observed are `user` and `assistant`; content types include ordinary text, multimodal text, reasoning recaps and thoughts. The export also has a manifest, library-file metadata and `.dat` assets.

**Retain first:** conversation/message IDs, node/parent and current branch, source timestamps with precision, Rohan-authored prompt text, assistant response text as separately attributed generated output, original source selector and attachment references/status. Use the manifest to reconcile all 28 shards; preserve alternate branches without counting all branches as one linear conversation. Keep a conversation title as navigation metadata, not proof of its topic. Keep hidden/deleted/archived flags as source state, with current vault policy taking precedence.

**Exclude or defer:** internal thought/reasoning content from personal knowledge, unrelated account settings/ads and `.dat` bytes until a specific attachment type and benefit are approved. Do not claim a model answer is an independent corroborating source. Do not send conversations to an external model by default.

**Useful first feature:** exact cross-conversation search over Rohan's prompts, with an option to include separately labeled assistant replies. Then candidate goals/decisions with evidence and correction. **Proof:** branching conversation, repeated message, null message node, multimodal reference, missing time and changed shard test; importing twice preserves IDs and keeps owner/assistant attribution distinct.

### B. Notion: pages and databases

**Observed structure:** nested Markdown pages plus CSV database exports. Most Markdown files are small; 136 CSVs contain about 4,356 rows and a mix of title, date, status, tags and relation-like properties. These counts are file/row counts, not unique Notion-page counts.

**Retain first:** page body Markdown, source page/database identity where encoded by export, hierarchy/parent, stable path as a fallback selector, database row properties with typed values, original date precision, tags/status and links. Preserve original Markdown and a searchable rendered-text derivative. Keep database property names and rows under source-specific extension or typed fields only when their meaning is clear. A Markdown page and CSV row for one item should link to one source entity after verified identity, not become two independent notes.

**Exclude or defer:** embedded files/images not needed for the first questions, empty/navigation-only pages and speculative extraction from short pages. Do not infer ownership of shared text or task completion from a page title alone.

**Useful first feature:** cross-page exact search and project/task review by status, tag and date, with evidence opening the original page. **Proof:** duplicate page/CSV representation, moved/renamed page, repeated title, nested relation, missing date and multi-valued property tests; a reimport keeps corrections.

### C. Instagram: activity and conversations

Use the [Instagram import plan](../opencode/archive/INSTAGRAM_IMPORT_PLAN.md) as the detailed source mapping. Prioritize saved posts, collections, likes and comments for a first useful library; messages may be retained only under Rohan's field/third-party choices. Keep like and save as distinct events, collection membership as a snapshot relationship, creator captions as creator content, and message sender as provisional until reviewed. Handle all split message parts, unknown event times, missing media and source-row reconciliation. Optional media bytes are a separate choice; safe relative references and availability can be retained without copying media.

**Useful first feature:** caption/creator/collection saved-post search and like/save overlap; later scoped exact message/comment search. **Proof:** repeat import, duplicate-looking action, no post target for comment, uncertain sender, missing timestamp, disconnected inbox, correction and deletion cases.

### D. Google Takeout: one service adapter at a time

Google Takeout is a container family, not one homogeneous source. The first useful low-storage sequence is **Keep → Tasks → Calendar → selected Drive text/PDF → selected Mail**, then activity/media metadata only where a reference question justifies it. Google Photos and YouTube can contribute metadata without retaining their large binaries. Each service has a separate format/permission profile and bounded preview, but uses the common canonical pipeline and vault.

| Service found | Candidate useful information | First treatment and gate |
| --- | --- | --- |
| **Keep** (24 JSON and 24 HTML plus one text file) | Notes, creation/edit times, pinned/archive/trash state and possible checklists/labels. | High priority. JSON is the structured source; do not double-count paired HTML. Preserve note text and state after field approval. |
| **Tasks** (one JSON file) | Task lists, titles, due/completion status, recurrence and update time. | High priority. Keep stated versus completed distinct; test nested tasks and recurrence before claiming a timeline. |
| **Calendar** (ICS plus JSON) | Dated events, recurrence, timezones, meeting context. | High priority metadata. Parse ICS with recurrence/timezone semantics; attendees are third-party data and require a field choice. |
| **Drive** (1,256 entries, about 2.28 GiB; mostly images/video/PDF/text) | Selected documents, file dates, types and links. | High value after type inventory. Start with text/PDF metadata and approved extracted text. Keep binaries optional; do not execute active documents or assume every file is owner-authored. |
| **Mail** (one MBOX about 1.39 GiB plus JSON) | Searchable sent/received correspondence and decision context. | High potential, high privacy. Stream MBOX; preview header counts, dates, thread/sender coverage first. Store bodies only for selected mailboxes/categories; other people's words remain separate. |
| **NotebookLM** (105 files, about 472 MiB; JSON/HTML/audio) | Notebook titles, source references, notes and generated study outputs. | Medium-high. Map notebook/source/AI-output roles; deduplicate source documents already in Drive. Audio bytes optional. |
| **Recorder** (59 audio, 20 text files; about 450 MiB) | Existing transcripts and dated recordings. | Medium. Start with approved text transcripts and audio reference; new transcription requires a separate cost/privacy/accuracy choice. |
| **YouTube and YouTube Music** (147 entries, about 64.92 GiB; mostly MP4 plus CSV) | Selected watch/search/playlist/subscription activity if CSV fields support it. | Medium metadata. Preview CSV schemas first; distinguish watched, liked, saved and uploaded content. Skip MP4 bytes by default. |
| **Google Photos** (8,630 ZIP entries, about 11.81 GiB; separate unpacked subset) | Photo/video date, album, description, location status and media availability. | Medium metadata. Match sidecar JSON to media by verified identity; preserve source-vs-EXIF time and uncertainty. Location and binary retention need separate approval. Do not import both ZIP and unpacked copies as distinct items. |
| **Chrome** (9 entries, about 44 MiB) | Bookmarks and selected browsing history. | Medium only if useful. Bookmarks can be a saved-item source; history is sensitive and should be opt-in by category/date. |
| **My Activity** (383 entries, about 434 MiB; mixed HTML/media/ZIP) | Search/app activity with times and service context. | Defer broad import. Inventory subservices and select one bounded question; do not treat a log of activity as intention or belief. |
| **Fit** (1,886 entries, about 117 MiB; JSON/TCX/CSV) | Measurements, exercise and trends. | Sensitive optional domain. Require explicit health category choice; preserve units, sensor/source, windows and missing periods. No health conclusions from sparse data. |
| **Maps / Maps (your places) / Timeline** | Places, saved places and location history. | Highly sensitive optional. Start with a redacted coverage preview; no coordinates imported until a concrete use and retention choice. |
| **Saved** (7 CSVs) | Saved Google items, depending on actual CSV columns. | Preview schemas; map only confirmed save semantics, not a generic “interest” claim. |
| **Contacts** (VCF and photos) | Names/contact links for identity resolution. | Default exclude due to third-party privacy. If selected, keep minimal contact identifiers and review all merges. |
| **Google Chat** (one user-info JSON in this export) | Account/membership metadata only. | No conversation adapter or message claim unless a later export actually includes messages. |
| **Gemini** (one HTML file) | Unknown until format/contents are scoped. | Inventory only; never assume it contains usable conversations. |
| **Google Pay / Google Wallet / Google Finance** | Financial transactions, payment instruments or watchlists. | Default exclude; separate explicit financial-data decision. Never mix inferred spending with interest mapping. |
| **Access Log Activity / Google Account / Profile / Android Device Configuration Service / Home App** | Security, account or device metadata. | Default exclude from the knowledge product; retain only if a named account-recovery question requires it. |
| **Google Play Store / Google Play Games Services / Google Play Movies & TV / Google Store** | Purchases, app/device/media history. | Low priority; preview metadata only if an owner question justifies it. Purchases are not evidence of liking or use. |
| **Classroom / Google Meet / Groups / Google Developers / Google Workspace Marketplace** | Course, meeting, group or developer-service metadata if populated. | Low priority; inspect structural coverage first, then a source-specific adapter only for useful, attributed records. |
| **News / Discover / Search Notifications / Search Contributions / Alerts / Google Product Surveys / Google Help Communities / Google Business Profile** | Small service histories or settings. | Low priority. Inventory and defer unless a concrete question or missing evidence makes one valuable. |

Small service categories above are still present in the archive; “defer” means accounted for in preview, not silently omitted from a claim of full Takeout import. Any new export part may change the service list or format. The first contrasting source for R1a should be selected by usefulness and source permission, not only by byte size; Notion, ChatGPT or Keep are strong candidates because they contain authored text unlike Instagram saved activity.

## 5. Build sequence and acceptance evidence

1. **Fix the durable foundation first:** close the [OpenCode job corrections](../opencode/archive/OPEN_CODE_FIX_ORDER_2026-12-10.md), run isolated PostgreSQL migration/concurrency tests and keep real import disabled until a truthful worker exists.
2. **Create a private, read-only export inventory:** identify every top-level container/service, overlap between ZIP/unpacked copies, format/version, file size, likely categories and unreadable files. Store only redacted aggregate coverage in project docs. Do not extract large ZIPs merely to count entries.
3. **Choose one useful cross-source reference set:** write 20–30 questions with Rohan; privately annotate a small sample of expected records/roles/time. Do not put sample text in Git. This determines adapter order and which fields/media are worth retaining.
4. **Choose retained fields per source:** start with original approved text and minimal source/time/role/provenance; select third-party message/mail, location, health, financial and binary media separately. Keep cloud use disabled. Estimate storage under selected scope before import.
5. **Build one source-neutral intake and durable import path:** synthesize fixtures for Instagram plus a contrasting document source. Bind preview approval to exact consumed bytes and versions, then persist source evidence and corrections idempotently. Prove source removal does not break evidence links.
6. **Add adapters in value order:** finish Instagram saved library, then an approved authored-text source such as Notion/ChatGPT/Keep, then other Google services one at a time. Each adapter must pass detection, normal/malformed/duplicate/changed-input/reimport/privacy tests without changing shared source-neutral contracts.
7. **Release useful retrieval before enrichment:** exact search and timeline first; then corpus-backed interests/insights. Add local semantic indexing only after an annotated recall and resource comparison, with lexical fallback and rebuild from retained text.
8. **Prove recovery and deletion at the chosen scope:** encrypted database/file backup, independent minimal deletion journal, isolated restore, freshness check and deleted-item suppression or full erasure. Measure peak disk including original ZIPs, staging, vault, vector rebuild and backup. Never automatically remove source exports.

The first demonstrable end-to-end question should open a real, approved retained record from the vault after its source folder is disconnected. Until that works, the inventory remains planning evidence, not an import claim.

## 6. Decisions that change real-data behavior

Rohan still needs a concrete choice on: (a) which ChatGPT/Instagram/mail third-party text and attachments remain; (b) whether Notion/Drive shared pages are eligible as owner-authored evidence; (c) whether Photos/YouTube/Recorder binaries are copied or only their approved metadata/text; (d) whether health, location, contacts and finance are excluded or scoped; (e) normal deletion's tiny suppression metadata versus full erasure; (f) backup/journal custody; and (g) the first owner-useful cross-source question. Synthetic implementation and aggregate inventory can continue while these are open. A source-specific private sample or import needs explicit source/purpose scope under the repository rule.
