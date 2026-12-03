# IG-MSG-019 — review requires correction

OpenCode produced per-row redacted outcomes, a message ledger, fixed role and sender codes, and constant-memory date tracking. The handoff reports 26 focused tests passing. Codex reviewed the implementation and found three contract defects before acceptance:

1. The message summary changed the established window keys from `first_utc` / `last_utc` to `earliest_utc` / `latest_utc`.
2. The new min/max compares ISO strings. Within the same second, a millisecond timestamp such as `.123000Z` sorts before the whole-second `Z`, reversing chronological order.
3. `message_event_candidates` counts every array item, including malformed non-object rows; those are failed rows, not event candidates. Also, a known sender is labeled `other_sender` when no profile owner candidate exists, although that comparison is unavailable.

**Status:** Changes requested on 2026-12-01. Correction order `IG-MSG-019-FIX` precedes backlog task `IG-MSG-020`.
