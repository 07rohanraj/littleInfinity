# First Instagram import preview: screen proposal

**Task:** `IG-DOC-002`  
**Date:** 2026-11-29  
**Scope:** A short proposal for the first read-only import preview screen. This is not a product specification, durable import consent, or an architecture change. No private export or personal content was inspected or copied.

## 1. Screen purpose and top banner

The screen appears after a read-only scan and before any vault write. It answers: **What was found, what could not be read, what is being set aside, and what still needs a decision?**

Top banner, shown on every state:

> **Preview only. Nothing has been imported into the durable vault.** This screen reports what the export contains. It does not import records, copy media into the durable vault, send data anywhere, or prove what happened outside this export. Temporary local preview artifacts may be written.

Primary controls: **Choose a different export**, **Review category choices**, and **Stop here**. A **Continue to import** control stays unavailable until Rohan makes the decisions in section 3.

## 2. Plain-language labels and explanations

### Categories included in this preview

Use a compact table with these labels. Counts are placeholders in this proposal.

| Label on screen | Plain-language explanation |
| --- | --- |
| **Posts you saved** | Save actions found in the export. These feed the first saved-post library; captions are creator text, not Rohan's statements. |
| **Posts you liked** | Like actions found in the export. A like and a save stay separate even for the same post. |
| **Messages and comments with possible match to you** | Current-name candidate text. Each item keeps its date and source file and is not counted as Rohan's words until confirmed. |
| **Messages from other people** | Incoming messages kept as context. These are other people's words and are not treated as statements by Rohan. |
| **Your posts and story metadata** | Records about posts or stories from the selected account. Media files are listed but are not imported into the durable vault in this preview. |
| **Views and short-window activity** | Views or similar records that may cover only part of a history. Listed for inventory, not used as a complete history. |
| **Set aside by default** | Contacts, login/location history, payment, ad targeting, off-Meta activity, and similar sensitive or weakly useful records. They are not part of the first import proposal. |

The later saved-post library will search retained creator captions and usernames, display the original post link and save date from the export, and label captions as creator text. Title is rare, so title search is not a primary path. The link may later fail and cannot be assumed to open on Instagram.

The preview found 714 posts present in both liked and saved export records. A like and a save remain separate actions with their own dates.

Each row shows: **records found**, **source files used**, **records skipped**, and **notes**. Footer under the table:

> Counts are records in this export, not a count of all activity or proof that an absent category never happened.

### Coverage

> **Date range in this export:** [stated range]  
> If no range is stated: **The export did not state a date range.**

> Coverage means what this export makes available for the selected categories. Deleted, unsent, excluded, or unreadable material will not appear here. A blank category means “not found or not readable in this export,” not “no activity.”

### Actor matching

Show these badges rather than a single author field:

- **Possible match to you** — The export's current profile name matches the writer's name. This is a candidate only; Rohan has not confirmed the alias or found stronger evidence.
- **Confirmed as you** — A later, explicit state used only after Rohan confirms the alias or stronger evidence is found.
- **Someone else** — The export identifies another sender, creator, or account.
- **Not sure** — The writer could not be resolved. These records remain visible as context but are excluded from “Your words.”

Plain-language note:

> People can change display names. Names and captions are clues, not proof of identity. Records marked **Possible match to you** are candidate owner text, not Rohan's words, until the state changes to **Confirmed as you**. Incoming messages and creator captions are never Rohan's words.

### Authorship boundary

Use two visually separate summary cards:

- **Your words** — Messages and comments explicitly confirmed as Rohan's, not current-name candidates.
- **Words from others** — Incoming messages, post captions, shared content, and creator text.

Note under both:

> A caption in a liked or saved post is the creator's writing. A message from another person is that sender's writing. Neither becomes Rohan's statement because it appears in the export.

### Missing media

> **Text and metadata found; media file missing.** The export references media that is not available in the selected folder.

Distinguish three counts: **media found in the export**, **media referenced but missing**, and **web-only references**. Add:

> No media has been imported into the durable vault. Keeping media bytes is a separate later choice.

### Text repair

> **Some text was stored with incorrect characters.** A repaired reading is shown where it is safe to infer one. The original text is preserved, and [count] fields were changed for display only.

Explain that repair is a versioned display/search transform, not a rewrite of source evidence. If repair fails, show:

> **Original kept; repair uncertain.** No repaired reading is available.

## 3. Preview states

Each state keeps the top banner and uses the same category table where possible.

| State | Headline and explanation | What the screen must not say |
| --- | --- | --- |
| **Unrecognized export** | **We could not confirm this is a supported Instagram export.** Show only non-sensitive reasons such as missing expected folder markers or unsupported format. Offer **Choose a different export** and **Stop here**. | Do not present zero counts or call the folder empty. Do not guess categories from names. |
| **Partial or read-error export** | **We could read part of this export.** Show files checked, files read, unreadable files, and unsupported record shapes. Show known records with a warning badge; keep unknown sections as **Not readable**, not zero. | Do not call the preview complete or imply missing records never happened. |
| **Available records with exclusions** | **We found records to review.** Show found counts, the default exclusions, uncertain actor matches, and missing media. Include the coverage note from section 2. | Do not describe excluded or absent categories as no activity. Do not prompt an automatic import. |
| **Clean preview** | **We found records and read all selected source files without errors.** Still show coverage and authorship limits. | Do not claim this is the account's complete history. “No read errors” is not “nothing missing.” |

## 4. Decisions Rohan must make before a later durable import

These are questions only. This research request and this preview do not grant consent to import records or media into the durable vault.

1. Which actor is the selected account when the export gives several names or uncertain matches?
2. Which categories should be retained locally later: your messages/comments, incoming messages, likes, saves, your post/story metadata, and view inventory?
3. Should any media bytes be copied into the private vault, or only text, metadata, and references?
4. Should curated display text be used where repair is safe, while the original remains available as evidence?
5. Should possible and uncertain matches be kept only as context, and never counted as Rohan's words?
6. Which display timezone should be used for dated records, accepting that the export does not establish a physical location?
7. Does Rohan explicitly approve a later durable import after reviewing these choices? Separate approval is still required for any external AI or cloud use.

## 5. Acceptance questions for Codex review

1. Does the first line clearly say that nothing has been imported into the durable vault and no import has been approved?
2. Can a reviewer distinguish **found**, **read error**, **excluded by default**, and **not found in this export** with one glance?
3. Are all counts labelled as records/files in this export rather than total lifetime activity?
4. Are **Possible match to you**, **Confirmed as you**, **Someone else**, and **creator caption/shared content** visibly separated?
5. Are missing media, text repair counts, and possible or uncertain actor matches disclosed without exposing personal content in this proposal?
6. Does every state avoid turning an absent category into a claim of no activity?
7. Are Rohan's decisions listed as unanswered questions, with no import action enabled by this document?
8. Does the saved-post library come first with caption/username search, original link and save date, creator-text labels, no primary title-search promise, and no assumption that the link still opens?
