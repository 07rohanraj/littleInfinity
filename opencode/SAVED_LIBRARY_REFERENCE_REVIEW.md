# Posy saved-library reference review

**Queue item:** `Q-IG-004`  
**Date:** 2026-11-29  
**Primary sources only:** `theacmajor/posy` GitHub repository: [README](https://raw.githubusercontent.com/theacmajor/posy/main/README.md), [parser](https://raw.githubusercontent.com/theacmajor/posy/main/ig_organizer/parser.py), [store](https://raw.githubusercontent.com/theacmajor/posy/main/ig_organizer/store.py), [indexer](https://raw.githubusercontent.com/theacmajor/posy/main/ig_organizer/indexer.py), [categorizer](https://raw.githubusercontent.com/theacmajor/posy/main/ig_organizer/categorize.py), [config](https://raw.githubusercontent.com/theacmajor/posy/main/ig_organizer/config.py), [LICENSE](https://raw.githubusercontent.com/theacmajor/posy/main/LICENSE), [commit history](https://github.com/theacmajor/posy/commits/main/).

## Scope

Static source review only. I did not inspect or enumerate `Data/`, execute Posy, copy code, install dependencies, add tests, edit application code, or change architecture. No private export content is included. Facts below come only from the primary repository; inferences are labelled and tied to those facts.

## Source facts

### Product, maintenance, and license

- Repository description: “100% local” Instagram Saved export library; no login, no scraping, no servers. README says Python 3.8+ and standard library only; Node is optional for a dashboard feedback toolbar.
- `main.py` exposes `scan`, `organize`, `covers`, and `build-index`; `package.json` is version `1.0.0`, private, and maps npm scripts to those Python commands.
- GitHub repository state at review: public, `0` stars, `0` forks, `0` watchers, one commit on `main` dated Jun 15, 2026, SHA `3247239f1902927b226ed92514a765a6df14ae2c`, co-authored by `theacmajor` and `claude`. No releases or packages were shown.
- `LICENSE` is MIT, Copyright (c) 2026 Anand Chauhan. README names Anand Chauhan as author.

**Inference:** This is a useful product reference but a weak maintenance signal: a single-commit project with no public adoption metrics. MIT would permit code reuse with the license notice preserved, but the implementation shape below argues for ideas-only reuse.

### Exact export shapes the published parser accepts

**HTML path (source facts from `parser.py`):**

- Discovery looks for `your_instagram_activity/saved/saved_posts.html` and `saved_collections.html`.
- Saved posts are segmented by primary-URL anchors matching `https://www.instagram.com/(reel|p|tv)/...`.
- Per item it extracts: `URL` from an anchor element, `Caption` and `Username` from styled table cells, and a human-readable timestamp such as `Jun 14, 2026 12:12 pm` from a specific div class. It parses two `%b %d, %Y ...` formats.
- Hashtags are lowercased and sorted from caption text with `#([A-Za-z0-9_]+)`.
- Collection names are attached by segmenting `saved_collections.html` on `Name`/`Type` headers and matching item URLs.

**JSON path (source facts from `parser.py`):**

- Discovery looks for `saved_saved_media.json`; the fallback walk parses any `.json` filename containing `saved` or `collection`, excluding its own output/library directories.
- The recursion recognizes a saved entry when a dict has `string_map_data` or `string_list_data`.
- For `string_map_data`, it accepts keys `Saved on` or `Saved On` whose dict contains `href` and `timestamp`.
- For `string_list_data`, it accepts entries containing `href` and optional `timestamp`.
- The URL must match `https?://(?:www\.)?instagram\.com/(reel|p|tv)/<shortcode>`; the shortcode becomes the merge key. `title` becomes the username. Epoch seconds become a UTC ISO timestamp.
- It records `collection_name` only when the caller passes one. The JSON file caller does not pass a collection name, so JSON collection membership is not attached by the published JSON path.

Shape-only illustration of the accepted JSON entry (not copied from any private export):

```json
{
  "title": "creator_name",
  "string_map_data": {
    "Saved on": {
      "href": "https://www.instagram.com/reel/SHORTCODE/",
      "timestamp": 1781400000
    }
  }
}
```

### Local storage and dashboard (source facts)

- `store.py` defines a flat record with: `id`, `type`, `url`, `username`, `caption`, `hashtags`, `saved_at`, `collection_name`, `source_file`, `local_file_path`, `suggested_category`, `final_category`, `notes`.
- It writes `saved_items.json` and `saved_items.csv` to both `output/` and `Instagram Saved Library/_metadata/`; `load_database()` prefers `_metadata`. Hashtags are normalized between list and whitespace-separated string forms.
- A timestamped text log is written under `Instagram Saved Library/_metadata/logs/`.
- `indexer.py` embeds the full item array into a self-contained local `index.html`; no server or external assets are required. It includes a first-run/empty state, grid/list toggle, light/dark theme, responsive sidebar, and onboarding.
- Dashboard search checks `collection_name`, `caption`, `username`, hashtags, and URL. Filters include category, collection folder, and type (`reel`, `post`, `unknown`). Sidebar counts are derived from local arrays.
- Category changes and custom categories persist in browser `localStorage`; the dashboard can export edited `saved_items.json` and reset local edits.
- `categorize.py` uses exact collection-name routing first, then weighted keyword scoring over collection/hashtags/caption/username/URL/file path; ties or low scores become `Uncategorized`. `config.py` contains the fixed category map, keyword lists, weights, and minimum confidence.

## Inference: would Posy parse a `saved_posts.json` / `label_values` archive?

**No, not in its published form.**

- Auto-discovery would not recognize a tree whose saved files are `saved_posts.json` and `saved_collections.json`; `find_export()` looks for `saved_posts.html` or `saved_saved_media.json`.
- With an explicit `--export` root, the fallback walk would open those JSON files, but its extraction rule requires `string_map_data` / `string_list_data` with `Saved on` / `Saved On`, `href`, and `timestamp`.
- The target archive shape instead uses list rows with `label_values` entries such as `URL`, `Caption`, `Title`, and nested `Owner` / `Media` objects. The published parser has no rule for `label_values`, so it would extract zero items from those rows.
- Its JSON path also would not attach collection membership from nested `Media` entries; only the HTML collection parser attaches collection names.

This confirms and sharpens the preliminary inference in `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:11`.

## Comparison to the Codex plan

| Topic | Posy source fact | Codex plan requirement | Fit |
| --- | --- | --- | --- |
| Saved library first | Product centered on saved reels/posts, collection browsing, caption/username search. | Saved-post library is first slice: save date, creator username, collections, caption search, original link (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:17`). | Strong interaction reference; adapt field semantics, not its parser. |
| Collection identity | Flat `collection_name` strings, semicolon-joined; `categorize.py` treats mapped names as authoritative for categories. | Collection snapshots with name/type/privacy/update time and member post keys; no member time fabricated; rename/merge needs review (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:51`, `:67`). | Use collections as a browse facet and evidence-bearing relationship, not as an automatic category or stable ID. |
| Search | Local exact substring over caption, username, collection, hashtags, URL; filters for category/collection/type. | Exact filtered search with author/text-role filters before results; no hashtag-based personality claims (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:23`, `:72`, `:85`). | Reuse the filter/empty-state pattern; keep search server-side over retained evidence with creator attribution. |
| Storage | Mirrored flat JSON/CSV plus browser `localStorage` overrides. | PostgreSQL with source accounts, import batches, file manifests, evidence, entities, events, corrections, source policy (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:56-70`, `:83`). | Does not fit as durable storage; no manifest, hashes, stable IDs, transactions, or audit trail. |
| Provenance | Flat `source_file` basename; timestamped run logs. | Relative selectors, SHA-256, parser/policy versions, attempted/accepted/skipped/failed counts, stable source keys (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:42`, `:63`, `:70`). | Insufficient for the full-preview/vault gates. |
| Media | Does not download; optional local inbox filing by shortcode; generated SVG covers. | `media_ref` with original URI and `local` / `web_only` / `missing`, no automatic download (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:68`, `:79`). | Good “no scraping/no auto-download” posture; missing availability inventory. |
| Multi-category ingestion | Ignores everything except saved-related files. | First import also needs likes, messages, comments, overlap, and policy boundaries (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:27-35`, `:44-54`). | Independent adapter is required. |
| License | MIT. | Architecture is framework-specific and requires canonical evidence traceability (`opencode/archive/AGENT.md:21-31`). | MIT permits learning; vendoring would not avoid substantial adaptation. |

## Local search and collection interaction ideas worth adapting

1. Put collection browsing beside category browsing, with counts, as Posy does.
2. Show a clear empty state when a filter has no matches; do not imply absent data means no activity.
3. Search over retained creator caption and username with exact substring behavior first; expose save date and original link on each result.
4. Use the user’s collection names as browse facets only. Do not adopt Posy’s keyword auto-categorization as a topic or interest claim without review.
5. Keep edits reviewable and exportable, but store them in the application’s versioned backend state, not browser `localStorage`, so they survive device changes and remain auditable.
6. Preserve a no-network/no-scraping default and make media retention an explicit choice.

## Recommendation

Use Posy as a **product interaction reference only**. Do not vendor or adapt its parser as the littleInfinity adapter:

- The accepted JSON shape is different and its published code would extract zero records from the target `label_values` archive.
- It lacks the plan’s source manifests, parser versioning, stable identities, evidence roles, policy flags, multi-category events, collection membership selectors, and media availability model.
- Its flat JSON/CSV plus `localStorage` model cannot satisfy PostgreSQL-backed provenance, corrections, and idempotency requirements.

Independently implement the adapter in the existing ingestion layer, while borrowing the narrow, useful ideas above: shortcode-based post keys, collection-first browsing, exact caption/username search, responsive grid/list views, honest empty states, and no automatic fetching. If any Posy code were ever copied, its MIT notice must be preserved; this review copied none.

## Checks not run

No Posy code was executed; no repository tests, builds, installs, or network calls beyond reading the listed primary GitHub URLs. No `Data/` path was opened or enumerated. No application code, architecture, dependency, decision, `opencode/archive/`, or `Docs/` file was changed.
