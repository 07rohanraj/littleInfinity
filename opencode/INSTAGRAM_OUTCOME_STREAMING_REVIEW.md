# Instagram outcome writer streaming contract review

**Task:** `Q-IG-015`  
**Status:** Static contract review for Codex; no implementation authorized.  
**Scope:** Current CLI writer, `preview_export` return shape, focused Instagram row tests, and the message-row scaling decision. No `Data/` access, code or fixture edit, parser/test run, network, or output-layout change.

## Evidence reviewed

- Adapter: `backend/src/littleinfinity/ingestion/adapters/instagram_json.py`.
- CLI: `scripts/instagram_export_preview.py`.
- Focused tests: `tests/unit/test_instagram_action_rows.py`, `tests/unit/test_instagram_text_rows.py`.
- Scaling decision: `opencode/archive/INSTAGRAM_IMPORT_PLAN.md:135-139`.

## Current contract and bottleneck

- `preview_export(root)` returns a seven-item tuple: redacted summary, overlap records, saved-library records, collection rows, manifest, row outcomes, and reconciliation (`instagram_json.py:454-465`, `instagram_json.py:1341`).
- Outcome dictionaries are accumulated in one list (`instagram_json.py:509`) and appended across all action/text categories (`instagram_json.py:538`, `instagram_json.py:567`, `instagram_json.py:693-753`, `instagram_json.py:842-911`, `instagram_json.py:981-1110`). The redaction shape is already centralized in `_new_action_outcome` / `_new_text_outcome` (`instagram_json.py:352-424`).
- `reconciliation` derives `warning_counts` and `outcome_counts` by walking the full outcome list at the end (`instagram_json.py:1288-1291`). Ledgers and candidate counts are already incremental (`instagram_json.py:488-517`, `instagram_json.py:1246-1287`).
- The CLI builds a second full copy of every outcome as a JSONL string (`scripts/instagram_export_preview.py:18-22`), then stages all seven private files and replaces them one by one (`scripts/instagram_export_preview.py:25-44`, `scripts/instagram_export_preview.py:69-77`). It prints only the redacted summary (`scripts/instagram_export_preview.py:81`).
- Focused tests rely on the returned outcome list (`tests/unit/test_instagram_action_rows.py:253`, `tests/unit/test_instagram_text_rows.py:84`) and on the CLI-produced `outcomes.jsonl` file (`tests/unit/test_instagram_action_rows.py:328-355`, `tests/unit/test_instagram_text_rows.py:404-426`).
- Messages are still explicitly unevaluated (`instagram_json.py:1306`; `tests/unit/test_instagram_text_rows.py:109-133`). Current message parsing keeps counters and a row-proportional `message_times` list (`instagram_json.py:593-659`, especially `instagram_json.py:607` and `instagram_json.py:644`), with part discovery capped at 5,000 (`instagram_json.py:584-586`).
- Codex's measured decision records 161 message parts, 66,052 message rows, a largest part of 10,000 rows, and a median of 16. It requires streaming redacted outcomes to a private temporary JSONL file, incremental counters, no CLI-path retention of all message outcome dictionaries or a second JSONL string, and caps of 25,000 message rows per part and 250,000 selected rows per preview (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:137`).

## Proposed outcome sink contract

- Add an optional sink parameter to `preview_export`, for example `preview_export(root, *, outcome_sink=None)`. When omitted, use a bounded-scope in-memory list sink so the current seven-item return shape and focused tests remain valid. When the CLI supplies a sink, `preview_export` calls `sink.emit(record)` at every current `outcomes.append(...)` site instead of building the list.
- The sink receives already-redacted dictionaries from the existing outcome helpers (`instagram_json.py:352-424`). It must not receive raw message text, sender names, share text, URLs, media values, or profile names.
- Minimal sink surface:

```python
class OutcomeSink:
    def emit(self, record: dict[str, Any]) -> None: ...
    def counters(self) -> tuple[Counter[str], Counter[str], int]: ...
    def finish(self) -> Path: ...
    def abort(self) -> None: ...
```

- `emit` serializes one compact redacted JSON line immediately and increments warning/outcome counters from that same record. This replaces the end-of-run list walks at `instagram_json.py:1288-1291` on the CLI path. It also increments a total emitted-row counter and a per-message-part row counter.
- Cap semantics: count every emitted outcome line toward the 250,000 selected-row preview cap. Count only message-category rows toward the 25,000-per-part cap. Exceedance raises a redacted failure carrying fixed code `row_limit_reached`, category, and export-relative path only; it must not include source values and must not emit a partial/truncated report.
- `finish` flushes and returns the private temporary JSONL path only after a successful parse. `abort` closes and unlinks the temporary file on parse failure, row-limit failure, staging failure, or cancellation.
- Keep all existing aggregate ledgers, candidate counters, message counters, and fixed diagnostics in memory; they are already incremental. Convert `message_times` to aggregate statistics or a bounded histogram before adding message outcomes so the CLI path does not retain one value per valid message.
- Source-row keys stay batch-local with exact selectors, and no durable fingerprint or confirmed owner role is emitted (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:139`). Share-bearing rows stay eligible with separate source-level payload roles. These remain upstream policy constraints on the records handed to the sink, not sink responsibilities.

## CLI staging proposal

- Keep the destination allow-list unchanged (`scripts/instagram_export_preview.py:63-68`).
- Create the private destination, then create the outcome JSONL as a `.instagram-preview-*.tmp` file inside it before calling `preview_export` with a file sink.
- On any exception, call `sink.abort()` and print only the existing redacted error shape (`scripts/instagram_export_preview.py:78-80`); use fixed code `row_limit_reached` for cap failures. No previous output file is replaced on that path.
- After a successful parse, stage the other six payloads as temporary files, add the already-written outcome temp file to the same pending replacement list, and replace the seven targets:

  - `preview.json`
  - `manifest.json`
  - `outcomes.jsonl`
  - `reconciliation.json`
  - `both_liked_saved.json`
  - `saved_post_library.json`
  - `saved_collections.json`

- The current seven-file set and `selected_rows_partial` phase remain unchanged. No `COMPLETE.json` or other completion marker is written; existing tests assert no completion marker (`tests/unit/test_instagram_action_rows.py:345`, `tests/unit/test_instagram_text_rows.py:423`).
- Cleanup must cover both the outcome temp file and any six staged temps. Current cleanup in `_write_private` only runs after all payloads have been staged (`scripts/instagram_export_preview.py:25-44`), so parse and row-limit failures need their own abort path before staging.

## Synthetic-test boundary

- Keep the in-memory list sink for existing small synthetic roots so `preview_export` still returns the outcome list and warning/outcome counters can be asserted directly.
- Add separate focused tests later for a recording/file sink: exact emitted line count, counter parity with emitted records, redacted first/last line checks, per-file and preview cap failures, temporary-file cleanup, and no target replacement after failure.
- Do not use real export content. Do not add message outcomes or message fixtures as part of this review.

## Non-atomic replacement limitation

- Streaming reduces memory but does not make the output set transactional. `_write_private` currently replaces targets sequentially (`scripts/instagram_export_preview.py:40-41`), so interruption after the first `os.replace` and before the last can leave a mixed set from different preview runs.
- The proposal keeps that limitation exactly where it is today. Transaction-wide replacement and output-set completion markers remain separate Codex gates (`opencode/archive/INSTAGRAM_IMPORT_PLAN.md:139`); this review neither implements nor changes them.
- A future hardening would need a versioned output directory and a single final directory swap or marker, but that is outside `Q-IG-015` and would change the output contract.

## Recommendation for Codex

- Approve the sink boundary as an adapter-internal optional collaborator plus CLI file implementation, preserving the current seven-item return for tests.
- Approve `25,000` message rows per part and `250,000` emitted outcome lines per preview as fail-closed limits, with fixed redacted `row_limit_reached` error handling and full temporary cleanup.
- Treat `message_times` aggregation and transaction-wide replacement as separate authorized changes before any real message-row run or completeness claim.

## Limits

- Static review only. No `Data/` path was accessed or enumerated; no parser, CLI, test, formatter, lint check, install, migration, network call, UI action, code edit, fixture edit, branch, commit, or push was performed.
- No architecture, identity, retention, or output-layout decision was made for Rohan. No real export content was copied into this document or Git.
