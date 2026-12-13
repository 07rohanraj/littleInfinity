# Notion, ChatGPT, Instagram and WhatsApp preservation

Rohan authorized complete local capture of these four source exports on 12 December 2026, with particular care for Notion. This extends the earlier inventory-only scope for the authorized capture task. Personal outputs stay in the Git-ignored `Data/_preserved_private/` directory. No external processing or original deletion is part of this task.

The capture utility preserves every source file as compressed chunks with its relative path, size and SHA-256 digest. It reconstructs every retained file and ZIP member, compares the bytes by digest, rereads the original files, and checks the database integrity before publishing a `.sqlite` capture. A `.partial.sqlite` file is unfinished. Original exports remain available. These captures are interim evidence stores for future PostgreSQL import; they are on the same drive and do not constitute an independent recovery backup.

Notion retains original Markdown, page ID candidates, hierarchy through relative paths, Markdown links, CSV headers and every CSV row. Duplicate column names and ragged rows remain positional. No page is discarded for being short, and page/CSV rows are not merged by title. Export modification times are not treated as page creation times.

ChatGPT retains full conversation mappings including alternate branches, current-node pointers, source dates, author roles, source flags, null nodes and attachment bytes. Assistant text and internal reasoning fields remain source-labelled export evidence; they must not become owner-authored facts or default personal-memory extraction inputs. The conversation node index is a navigation aid, not an ownership judgment.

Instagram retains all export JSON and media, including messages, comments, likes, saves and collections where the export supplies them. Original source JSON is retained intact; field normalization and speaker/creator attribution still need the shared import pipeline. Existing `instagram_analysis` reports are generated artifacts and are not counted as another independent export.

WhatsApp retains all ZIPs, their chat text and contact-card members. Candidate message spans preserve the exact text, including multiline continuations and system events. Date format, timezone, sender identity and whether attachments were omitted by the original export remain unresolved unless the source establishes them. A retained contact card does not authorize automatic person merging.

Utilities: `scripts/capture_personal_exports.py` and `scripts/index_preserved_conversations.py`. The preservation utility was exercised with synthetic Unicode Markdown, duplicate CSV column names, binary bytes, and text/binary ZIP members. No private content belongs in tests, logs or this status page.

## Verified results

| Source | Original files | Retained detail | Verification |
| --- | ---: | --- | --- |
| Notion | 4,803 | 4,667 Markdown pages, 136 CSVs, 4,356 data rows, 1,450 Markdown link references | All original files reconstructed and SHA-256 checked; no indexing errors or duplicate page-ID groups; capture about 5.76 MiB |
| ChatGPT | 1,050 | 2,716 complete conversation trees; 45,117 nodes: 19,351 user, 23,051 assistant and 2,715 structural/role-unknown nodes; all 1,008 `.dat` assets | All original files verified; zero index errors; about 407.32 MiB including node index |
| Instagram | 437 | All 233 JSON files plus every media and other export file; 21,837 JSON index records (not unique activities) | All original files verified; zero index errors; about 118.53 MiB |
| WhatsApp | 11 ZIPs | All 14 members: 11 chat texts and three contact cards; 58,395 candidate text spans over 60,091 lines | Original ZIPs and every member verified; spans cover every character of decoded chat text without gaps; zero index errors; about 4.56 MiB |
| Phone data (added 12 December) | 4 TXT files | Installed apps, app details, usage history and digital wellbeing, preserved as full original text and bytes | All four files reconstructed and SHA-256 checked; zero index errors; capture about 3.15 MiB |

All five capture databases passed final SQLite integrity checks. Their combined size is approximately **539.4 MiB**. Original files and ZIPs remain untouched. Captured binary attachments have been preserved, but their image/audio/video meaning has not been extracted. Notion Markdown links are retained as written; link resolution and CSV/page identity reconciliation remain future adapter work. WhatsApp contact cards are retained exactly and have not been mapped to people. The record indexes preserve source material; app ingestion, deduplication, semantic memory extraction and searchable product screens remain subsequent work.

The later PhoneData addition contains **112,006 app-detail lines, 6,837 digital-wellbeing lines, 94 installed-app lines and 48,377 usage-history lines**. These counts are format coverage, not claims about time spent or personal interests. A future phone adapter must identify time units, local timezone, app identifiers, aggregation windows and duplicated events before producing usage measures. Keep raw app and usage observations separate from inferred preferences or beliefs. The phone capture passed SQLite integrity checking and is Git-ignored with the other private captures.
