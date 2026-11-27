# Preparation Before Personal Data Arrives

Date: 2026-11-27  
Status: Historical preparation sequence. The owner subsequently requested a consolidated recommendation; see [the approval proposal](APPROVAL_PROPOSAL.md) and its supporting documents. Approval and implementation are pending.

## Basis and objective

This plan follows the [project charter](PROJECT_CHARTER.md) and the repository's [product and data specification](../Digital_Self_Product_and_Data_Specification.docx), version 0.1. The specification is a planning draft: its architecture, schema, stack, and UI proposals need evaluation. Its references to a repository not yet existing are historical; this repository and its Docs folder now exist.

Prepare the product definition, design decisions, and a reproducible development foundation while exports are pending. The current work remains exploration and planning; implementation follows the decisions we reach together. Do not interpret “decide everything” as freezing assumptions that require real samples. The aim is to reduce avoidable rework and make necessary changes inexpensive.

## Known product direction

The primary purpose is self-discovery, supported by historical memory and evidence. All eleven capabilities remain in the product vision: personal AI chat, knowledge graph, timeline, behavioral patterns, belief evolution, forgotten memories, interest mapping, goal tracking, decision analysis, personal insights, and Digital Twin simulation. Their implementation order and first-release scope remain to be agreed. Standalone contradiction detection is excluded in the existing specification.

## Expected inputs, not verified deliveries

The specification prioritizes ChatGPT exports, Google Search and YouTube history, photo metadata, and Notion/notes. Google Takeout, Notion exports, and Android usage statistics are part of the expected collection context. Browser history and selected communications are possible later additions.

Actual files, formats, account coverage, date ranges, completeness, and volume are unknown. Do not assume that every Google service or candidate source will be in the arriving archives. Prior collection of an Android usage dump does not mean it is currently available for implementation or that its contents have been inspected.

## Proposed sequence

### 1. Define the product blueprint

Translate the eleven capabilities into concrete user questions, expected screens or outputs, evidence requirements, and dependencies. Distinguish the complete vision from the first useful release. Choose representative questions that will later be used to judge whether the system works.

Output: A product blueprint and proposed delivery order, with unresolved choices visible.

### 2. Establish operating constraints

Clarify the target computer and available memory/storage, local versus hosted use, whether external AI may receive approved data, acceptable initial and recurring spending, and expected usage. Record unknowns rather than inventing a budget or assuming previous hardware details still apply.

Output: A short constraints and budget document that guides subsequent comparisons.

### 3. Map expected sources to features

Build a source matrix listing expected export families, formats to investigate, likely useful information, possible limitations, and the features each source supports. Separate confirmed collection plans from optional sources. Use synthetic examples for discussion, explicitly labeled as such.

Output: A source inventory template and proposed import priority.

### 4. Decide what “learning” and deletion should mean

Explain and compare stored records, semantic indexes, summaries, graphs, retrieval, and model fine-tuning. Determine what must remain after source archives are removed to support the agreed features.

Resolve a design tension in the baseline specification: it promises exact source evidence while the newer requirement permits deleting imported source files. Choose whether to keep approved evidence excerpts and selected media in a managed store, retain original files separately, or accept reduced evidence/media functionality. Retained representations remain personal data even if the import folder is empty.

Treat removal of an import archive and erasure of all personal information as distinct operations. Specify what happens to records, indexes, insights, caches, logs, and backups, and whether retained canonical records are sufficient to rebuild indexes after a model change.

Output: A data lifecycle and retention proposal, including source-removal behavior and full deletion behavior.

### 5. Research relevant existing work

Investigate comparable personal memory, archive ingestion, knowledge graph, and personal analytics projects. Use primary sources and actual repository/documentation evidence. Compare useful design ideas, fit to our requirements, maintenance activity, licenses, portability, dependency burden, and costs.

Output: A comparison with references, useful ideas, limits, and a reasoned recommendation; no automatic adoption.

### 6. Choose architecture and technology candidates

Design module boundaries for import, normalized storage, search, semantic processing, analytics, and UI. Compare practical stack options against the constraints, research, and product requirements. Investigate whether one backend/runtime is sufficient before accepting multiple services or languages.

Estimate initial import cost, ongoing question/enrichment cost, storage, and maintenance using stated scenarios until actual volumes are known. Research dependency and model replacement paths, migrations, portable exports, and restart after a year. Version choices must be checked when selected.

Output: Architecture diagrams, a stack comparison, a provisional choice, and a cost/longevity assessment. Performance-sensitive decisions remain subject to sample validation.

### 7. Design the user experience

Sketch navigation and the core journey: import, preview, progress, search/chat, inspect evidence, explore timeline/insights, correct, and delete. Include empty, partial, failed, and insufficient-data states.

Output: Wireframes and clear behavior for the first release, tied back to the broader product vision.

### 8. Specify repository structure and interfaces

Choose the folder structure after the stack decision. Define adapter inputs and outputs, schema versions, stable IDs, time precision, provenance, privacy fields, job progress, and API boundaries. Keep source-specific parsing isolated so an export format change does not force a rewrite of the application.

Define an external personal-data location: the code repository contains documentation and synthetic examples, while personal imports and derived stores live outside it. Exact paths and subfolders are to be chosen in the retention design.

Output: A repository plan, draft schemas and contracts, development setup instructions, and the quality checks required for implementation.

### 9. Build a small foundation with synthetic data after design agreement

Create the agreed scaffold, configuration examples, migrations, synthetic fixtures, and reproducible startup. Exercise one narrow path from a synthetic import to storage and evidence-backed retrieval. Check repeated imports, interrupted work, missing dates, exclusions, deletion, and backup/restore at the appropriate level.

Output: A small working foundation and documented checks. Synthetic success demonstrates internal behavior; it does not prove compatibility with real exports or real-scale performance.

## When the real data arrives

Inspect a small approved sample and the archive manifests first. Check formats, volume, coverage, speaker attribution, timestamps, overlap, and missing categories. Validate or revise the draft schema and adapters before full ingestion. Benchmark with real-scale information before finalizing resource sizing and cost estimates.

Do not remove real source files merely because processing returned success. First reconcile the import, verify retained evidence and required functionality, and make the retention consequences clear.

## How we proceed

For each step: explain the problem, compare options where needed, recommend an approach with evidence, discuss the trade-offs, and record the agreed decision. Proposed designs stay labeled as proposed until chosen. Document what would require revisiting a choice. Current next step: owner review of the consolidated approval proposal. The recommendations cover the planning steps; synthetic setup and real-data validation have not yet been performed.
