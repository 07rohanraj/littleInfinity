# Product Blueprint and User Experience

Date: 2026-11-27  
Status: Proposed baseline; see [approval proposal](APPROVAL_PROPOSAL.md).

## Product purpose

littleInfinity helps its owner discover patterns, changes, interests, goals, and memories across historical personal records. Search and traceable evidence provide the foundation. A Digital Twin is a later, explicitly hypothetical simulation based on available historical evidence.

The product should answer “What supports this?” as easily as it answers the original question. It must separate direct statements, recorded activity, computed observations, and interpretations.

## Feature map and delivery scope

The feature IDs match the existing specification. Examples below are illustrative questions, not claims about the owner or conclusions from data.

| ID | Capability | Example | Expected output | Release |
| --- | --- | --- | --- | --- |
| F01 | Personal AI Chat | What have I said about changing careers? | Dated excerpts and a grounded answer with inspectable citations | R1; generated answers require an enabled provider |
| F02 | Knowledge Graph | How do these interests connect to projects and people? | A bounded neighborhood of typed, reviewable links with evidence | R2 |
| F03 | Personal Timeline | What records exist from this month? | Filtered events with source badges, precise/uncertain dates, and an unknown-date section | R1 |
| F04 | Behavioral Patterns | Do my recorded reading and app-use patterns repeat? | Source-specific frequencies/durations, coverage, sample size, and interpretation limits | R2 |
| F05 | Belief Evolution | How have my stated views on a topic changed? | Dated user-authored statements, attributed context, and uncertain current status | R2 |
| F06 | Forgotten Memories | Show older notes I have not revisited here | Evidence cards with hide/snooze and exclusions | R1 text; selected media later |
| F07 | Interest Mapping | Which topics recur across notes and searches? | Counts, recurrence, source breakdown, and inspectable topic labels | R1 basic; R2 richer |
| F08 | Goal Tracking | Which intentions did I express, and what outcomes are recorded? | Suggested goals with user-confirmed state and evidence | R3 |
| F09 | Decision Analysis | What reasons did I give when making a choice? | Reasons at the time, available alternatives, later reflections, and unknown outcomes | R3 |
| F10 | Personal Insights | What recurring themes are worth reviewing? | Reviewable cards distinguishing observations from interpretations | R1 limited descriptive observations; R2 deeper |
| F11 | Digital Twin | How might my documented past preferences shape an answer? | Hypothetical response with a date cutoff and supporting examples | R4, experimental |

A first useful engineering slice precedes R1: one synthetic source → canonical record → evidence search → timeline. R1 then supports the initial source set and a small set of useful discoveries. Later feature pages appear only when implemented, rather than presenting nonfunctional controls.

## Owner-requested extensions (30 December 2026)

- **Personal Life Chronicle and Emotional Timeline (F03/F04/F05/F07/F08/F09/F10):** Create and retain a versioned, evidence-backed monthly account from all eligible available records, including activities, changes, achievements, challenges, new experiences and explicitly reported emotions. Distinguish self-reports from inferences, track coverage and unknowns, and show drill-down trends over time with context and evidence.
- **Personality and Self-Assessment History (F03/F10):** Allow the owner to import dated historic 16Personalities results from multiple years, alongside later retakes and other assessments, and inspect comparable reported outcomes over time. Results are self-assessments, not clinical diagnoses or fixed facts.

See [the detailed requirements and proposed work items](LIFE_CHRONICLE_AND_SELF_ASSESSMENT.md). These additions extend the existing feature IDs; sensitive interpretation and real-data processing remain separately gated, and no implementation or provider enablement is implied.

## R1a and R1b: revised first-release scope

Following the [design review](DESIGN_REVIEW.md), R1a is a smaller proof: two contrasting sources, import reconciliation, evidence search, timeline, one narrow descriptive insight, correction/exclusion/deletion, and backup/restore. Semantic retrieval is evaluated on this small scope. R1b adds broader source coverage, resurfacing, richer interests, and optional generated chat. The feature table's R1 entries describe the combined outcome, not a promise that every R1 feature ships in R1a.

## R1: a useful personal history workspace

R1 should let the owner:
1. Upload a supported export or select a local export folder; review the detected source, preview, choose allowed categories, and import with a reconciliation report. ZIP is the first supported upload container, not a source-specific flow.
2. Search by exact terms, meaning, source, author, and date; inspect the retained evidence without the original archive.
3. Explore a cross-source timeline and identify missing or uncertain coverage.
4. Review basic topic activity and resurface older text records.
5. Read limited descriptive insights generated from explicit calculations; obtain richer narrative answers only when an AI provider is deliberately enabled.
6. Exclude, correct, export, back up, restore, and delete personal records.

R1 does not claim to infer personality or explain causes of behavior. An observed increase in recorded searches is an increase in recorded searches; it is not proof of increased motivation or time spent.

## Screen layout and interactions

Desktop layout follows the earlier concept: left navigation, central workspace, and a contextual evidence drawer on the right. On narrow screens, evidence opens as a full panel. Use readable typography, restrained colors, and one clear primary action per screen. Persistent date/source filters and a visible coverage indicator connect views.

| Screen | Main workspace | Primary interaction | Evidence / controls |
| --- | --- | --- | --- |
| Home | Recent imports, selected insight cards, resurfaced records, coverage | Ask or search; open a discovery | Every card opens supporting records |
| Search / Chat | Query box, filters, results or grounded response | Search; opt into “Generate answer” when configured | Speaker, original text, event time, and source metadata |
| Timeline | Day/month/year grouping and event list | Change range or select an event | Unknown-date bucket; no fabricated placement |
| Insights / Interests | Topic trends, descriptive measures, review queue | Inspect or reject a claim; adjust source/date | Underlying items, denominator, method, and alternatives |
| Data & Settings | Import jobs, sources, retention, backups, permissions | Preview import; manage exclusions and deletion | Counts, errors, cleanup eligibility, and provider status |
| Graph (R2) | Searchable local relationship neighborhood | Expand a node, inspect or reject a link | Type, support, attribution, and merge history |
| Goals / Decisions (R3) | Goal history and decision records | Confirm status or annotate | Explicitly separates inferred fields from owner edits |
| Twin (R4) | Date cutoff, question, hypothetical response | Generate within approved evidence scope | Eligible evidence and limitations; no autonomous actions |

An evidence drawer shows a stable internal record ID, exact retained text where available, author/role, time precision, source category, and parser/version provenance. A source archive path is historical metadata; it is not the only way to open evidence.

## Main journeys

### Import

Select an inbox/export → discover files and multipart completeness → preview sample records and categories → approve local processing scope → import → inspect imported/duplicate/skipped/failed counts → resolve failures → create and verify backup → optionally clear successfully imported inbox material.

Import status and semantic indexing status are separate. “Imported” may mean records are searchable lexically while semantic indexing is still running.

### Ask and inspect

Enter a question → apply source/date/privacy filters → retrieve records and any relevant SQL measures → show results → optionally generate a cited answer → open evidence → correct or reject a claim.

With cloud generation disabled, search results and computed observations remain available. The app says clearly when a narrative answer requires an enabled provider. It never presents a templated search result as a model's reasoned conclusion.

### Correct and forget

Open a record or claim → edit an interpretation, hide it, exclude the source/category, or request deletion → preview affected derived objects → apply changes → invalidate dependent caches and insights → show backup-retention implications.

Corrections do not silently rewrite the original quoted evidence. Rejected interpretations are not regenerated as accepted facts.

## Representative acceptance questions

| Question or action | Required behavior |
| --- | --- |
| Find an exact sentence from a retained note | Return the correct record and text after inbox removal |
| Ask about an unsupported life event | State insufficient evidence; no invented answer |
| Ask how many times a video was watched | Count distinct watch events, not video entities or text chunks |
| Compare two months with different source coverage | Show the coverage difference before interpreting change |
| Ask what the owner believed based only on an assistant reply | Do not attribute the assistant's statement to the owner |
| Search a source that has been excluded | No result, graph link, cached answer, or derived insight leaks the excluded content |
| Import overlapping exports | Preserve repeated real events while avoiding duplicate materialization |
| Open an unretained photo after archive deletion | Explain that only metadata remains; do not imply the image is recoverable |
| Simulate a past date in R4 | Exclude later personal evidence and mark the simulation hypothetical |

## Measurement and honest limits

Proposed release checks use a fixed, synthetic answer set first and later a small owner-approved reference sample. Measure retrieval relevance, citation validity, unsupported claims, arithmetic accuracy, repeated-import behavior, and deletion propagation.

A citation ID existing is not proof that it supports a claim. Both programmatic validity checks and content-level review are required. No small evaluation proves the absence of hallucinations.

Historical simulation can restrict the supplied personal evidence; it cannot prove that a pretrained model contains no general knowledge of later events. The UI must distinguish these limits rather than promise a perfect historical replica.

## Deliberate scope boundaries

The baseline does not include a standalone contradiction detector, continuous device monitoring, autonomous impersonation, medical assessment, public multi-user hosting, or live account integrations. Those are not prerequisites for the eleven selected capabilities.
