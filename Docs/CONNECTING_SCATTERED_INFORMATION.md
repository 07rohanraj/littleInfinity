# How scattered information becomes useful knowledge

Date: 2026-11-27  
Status: Proposed design for review. All examples are fictional.

## What we are trying to preserve

A person leaves different kinds of traces. A typed sentence can show what they said at a particular time. A search may show curiosity about a subject. Repeated usage records can show that an app was open during measured intervals. A note can record a plan. None of these, on its own, gives a complete explanation of the person's thoughts or actions.

littleInfinity should retain the individual traces, connect them cautiously, and answer questions by showing what each connection rests on. This design extends [data and retention](DATA_AND_RETENTION.md) and the [product blueprint](PRODUCT_BLUEPRINT.md). It is a proposal pending the owner's approval and real sample inspection.

## Where each kind of information goes

The private vault contains the durable information. The Git repository contains code and documentation. The import inbox is a temporary place for supplied exports. After verified ingestion, the vault answers questions without opening the original export.

| Source trace | Retained record | What it can support | What it cannot establish by itself |
| --- | --- | --- | --- |
| User-authored message or note | Exact approved excerpt, author, context, date, source reference | What the owner expressed then | A permanent belief, a completed action, or a diagnosis |
| Assistant reply, quote, or forwarded text | Attributed context with role and origin | Context for interpreting the conversation | An independent statement of the owner's beliefs |
| Search query | Query event and linked topic, with source and time | An expressed information need or possible interest | Endorsement, intent, action, or time spent |
| Watched video, liked item, saved page | Source-specific event with available metadata | A recorded interaction | Its motivation or what was understood |
| App-use snapshot | Measurement, original window, units, collection time | Activity within that measurement window | What happened inside the app or why it was used |
| Note task, calendar entry, or goal statement | Attributed statement or planned event | An intention or scheduled event | Completion without an outcome record |
| Photo metadata | Media reference and verified capture time or location when permitted | A recorded media artifact | Who was present or why it was taken unless supported elsewhere |
| Owner correction | Explicit override with scope, author, and date | How the owner wants the record understood or excluded | Retroactive modification of what the original source said |

Each importer identifies source records, checks duplicates, preserves meaningful fields, and maps them into shared event, observation, statement, entity, and evidence records. Source-specific fields remain available in versioned extensions. The vault keeps exact retained evidence and its location within the source record. Search vectors and generated summaries can be rebuilt from that evidence.

## How records connect

Every imported item gets a stable ID, source/account identifier, source record identifier when available, time with precision, author or actor, privacy settings, and its import/parser revision. A topic, project, place, or person may appear in several sources. A link to that entity records its basis and review state. Ambiguous names stay unmerged until there is enough support or the owner resolves them.

A connection can be explicit, such as the owner naming a project in a note. It can be a proposed match, such as a similar topic in a search query. It can be a computed count over source events. These types are stored separately. Repeated copies of the same text and AI-generated summaries do not become independent witnesses. Statements that change over time remain dated statements, rather than being overwritten by a guessed current position.

The database can store the source records and typed relationships. Text search finds literal terms. Semantic vectors find related wording. Structured filters and aggregates answer questions about dates, counts, or changes across a specified time range. The semantic vector is an index for finding records, not the durable memory itself.

## A fictional cross-source example

Suppose the vault contains these separate records:

1. In January, a user-authored note says, “I might try watercolor.”
2. In February, there are five searches for beginner watercolor supplies. The search export has exact timestamps.
3. In March, a user-authored note says, “I painted twice this month.”
4. An app-use snapshot covers one week in February and records 40 minutes in a drawing app. It contains no screen content.
5. In April, a note says, “I stopped because I got busy.”

The system could answer “What happened with watercolor?” by showing the January idea, the February searches, the March self-report, and the April reflection in order. It would describe the app-use record only as drawing-app activity during one measured week. It could say that watercolor appeared across several sources and dates. It could not claim five purchases, a daily painting habit, or a psychological reason for stopping.

If a later note says “I have started painting again,” the timeline extends. Earlier evidence stays available. A current-status answer considers the date and reliability of both statements, and may ask for clarification if the meaning is unclear. If the owner corrects the February searches as research for a friend, the proposed personal-interest link is withdrawn while the underlying search events follow the owner's retention choice.

## How answers and discoveries work

For a direct question such as “What did I say about painting in March?”, apply author/date/source filters, retrieve the matching retained excerpt, and quote it with its record and date.

For a broader question such as “Which interests have lasted across years?”, define the eligible time span and sources, count supported appearances with deduplication, show coverage and missing periods, and provide example records. Text similarity can help group related wording. A few search results cannot establish a years-long pattern.

For a discovery such as “I may have returned to watercolor,” require an explicit rule or reviewable model proposal based on independent dated evidence. Label it as an interpretation. Show the supporting items and alternative explanations. Store the inputs and method version so a correction, deletion, or new import can recalculate or invalidate it.

In the interface, a result should show its claim, source types, time range, links to retained evidence, and whether it is a recorded fact, owner statement, measurement, or interpretation. Source coverage matters: absence of records can reflect an export gap rather than a period of inactivity.

## Safe accumulation and future data

New imports append and reconcile records against stable identities and source IDs. Corrections survive reimport. When a new format arrives, its importer maps known fields into the shared types and keeps additional validated fields in a versioned extension. An additive migration handles concepts that truly need a new type. Existing evidence remains readable and does not require the old source files.

Removing the import inbox after field-level verification leaves the retained evidence, connections, owner corrections, and derived views in the vault. Removing the vault itself removes the personal knowledge. An export of the vault can reproduce retained knowledge and provenance, but it cannot reconstruct source fields or media bytes that were never retained.

## Questions to settle with real samples

- Which precise conversation and note fields must survive import so a later answer remains verifiable?
- What time windows and units are present in the actual phone usage export, and which overlap?
- Which exported search/watch events include timestamps, edits, or stable IDs?
- Which private categories may be connected across sources, and which must remain excluded?
- What is the minimum useful insight after importing two contrasting sources?

Answer these from inspected samples and owner preferences before fixing parsers or declaring the first-release acceptance checks complete.
