# Data inventory (non-sensitive agent note)

`Data/` is ignored by Git (`.gitignore` contains `/Data`). It contains personal exports supplied by the owner. **No file contents were inspected, extracted, copied, or committed by this agent.** The list below was derived only from a top-level directory listing of names and byte sizes.

## High-level observation (2026-11-29)

| Category | Observation | Approximate size |
| --- | --- | ---: |
| AI chat export | One large archive plus an extracted folder containing conversation JSON files, manifests, summaries, and opaque media blobs | ~319 MB |
| Google Takeout | Three numbered archive parts; one effectively empty, two substantial | ~1.54 GB total |
| Social media export | One Instagram archive | ~177 MB |
| Other service export | One additional provider export archive; format not inspected | ~17 MB |
| Incomplete downloads | Five unfinished browser download files | ~157 MB total |

Total directory footprint is roughly 2.15 GB. Filenames with account handles, provider-specific identifiers, and opaque IDs are deliberately not reproduced here.

## Handling rules for this workspace

- Never inspect, quote, summarize, or copy real source records into `opencode/`, `Docs/`, fixtures, logs, screenshots, or Git.
- Synthetic fixtures only for implementation and tests.
- Runtime paths for inbox, vault, backups, models, logs, and secrets are configured outside the repository; the app must reject paths inside the repo, including symlink resolutions.
- Actual export mappings, timestamps, volumes, and completeness are unverified and must be validated on small owner-approved samples before real ingestion.
- Removing source files is not authorized and is not the same as erasing personal data from the vault, indexes, caches, logs, backups, or derived material.
