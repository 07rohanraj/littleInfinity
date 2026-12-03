"""Read-only Instagram JSON export preview.

This module does not create canonical records or persist a vault. It emits a file
inventory, aggregate diagnostics, redacted row outcomes, and private saved-post and
like/save collections for import planning.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import count, islice
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit

from littleinfinity.ingestion.adapters.instagram_outcome_sink import (
    DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
    DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    DEFAULT_MAX_SELECTED_ROWS,
    ListOutcomeSink,
    MediaReferenceLimitExceeded,
    OutcomeSink,
)

PARSER_VERSION = "instagram-preview-10-media-availability"
INVENTORY_POLICY_VERSION = "inventory-only-2"
ACTION_ROWS_POLICY_VERSION = "action-rows-2"
TEXT_ROWS_POLICY_VERSION = "text-rows-3"
MESSAGE_ROWS_POLICY_VERSION = "message-rows-2"
MEDIA_POLICY_VERSION = "media-availability-1"
WRITER_POLICY_VERSION = "writer-1-streamed-jsonl"
MAX_JSON_BYTES = 128 * 1024 * 1024
MAX_TOTAL_JSON_BYTES = 512 * 1024 * 1024
MAX_MESSAGE_PARTS = 5000
MAX_INVENTORY_FILES = 100000
MAX_INVENTORY_DEPTH = 64
ACTIVITY = Path("your_instagram_activity")
MESSAGE_DIR = ACTIVITY / "messages"
LIKES = ACTIVITY / "likes" / "liked_posts.json"
SAVES = ACTIVITY / "saved" / "saved_posts.json"
COLLECTIONS = ACTIVITY / "saved" / "saved_collections.json"
POST_COMMENTS = ACTIVITY / "comments" / "post_comments_1.json"
REEL_COMMENTS = ACTIVITY / "comments" / "reels_comments.json"
PROFILE = Path("personal_information/personal_information/personal_information.json")
POST_PATH = re.compile(r"^/(p|reel|tv)/([A-Za-z0-9_-]+)(?:/|$)")
SELECTED_CATEGORIES = {
    PROFILE: "profile",
    LIKES: "liked_posts",
    SAVES: "saved_posts",
    COLLECTIONS: "saved_collections",
    POST_COMMENTS: "post_comments",
    REEL_COMMENTS: "reel_comments",
}


def _inventory_selection(relative: Path) -> tuple[str, str]:
    if relative in SELECTED_CATEGORIES:
        return SELECTED_CATEGORIES[relative], "selected_for_preview"
    if (
        MESSAGE_DIR in relative.parents
        and relative.name.startswith("message_")
        and relative.name.endswith(".json")
    ):
        return "messages", "selected_for_preview"
    return "unselected", "excluded_by_policy"


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def _new_inventory_entry(relative: Path, category: str, selection: str) -> dict[str, Any]:
    selected = selection == "selected_for_preview"
    return {
        "file_id": None,
        "relative_path": relative.as_posix(),
        "byte_size": None,
        "category": category,
        "discovery": "discovered",
        "selection": selection,
        "inventory_status": "unavailable",
        "checksum_status": "unavailable" if selected else "not_computed_by_policy",
        "source_sha256": None,
        "parser_version": PARSER_VERSION if selected else None,
        "policy_versions": {"inventory": INVENTORY_POLICY_VERSION} if selected else None,
        "diagnostics": [],
    }


def _raise_inventory_error(error: OSError) -> None:
    raise error


def _inventory_export(root: Path) -> dict[str, Any]:
    root = root.resolve()
    if not root.is_dir():
        raise ValueError("export root is not a directory")
    entries: dict[str, dict[str, Any]] = {}
    selected_bytes = 0
    inventored = 0
    traversal_steps = 0
    for directory, dirnames, filenames in os.walk(
        root, followlinks=False, onerror=_raise_inventory_error
    ):
        traversal_steps += 1
        if traversal_steps > MAX_INVENTORY_FILES:
            raise ValueError("inventory traversal limit exceeded")
        directory_path = Path(directory)
        if len(directory_path.relative_to(root).parts) > MAX_INVENTORY_DEPTH:
            raise ValueError("inventory depth limit exceeded")
        for name in [*dirnames, *filenames]:
            path = directory_path / name
            relative = path.relative_to(root)
            category, selection = _inventory_selection(relative)
            if (
                name in dirnames
                and not path.is_symlink()
                and selection != "selected_for_preview"
            ):
                continue
            inventored += 1
            traversal_steps += 1
            if inventored > MAX_INVENTORY_FILES or traversal_steps > MAX_INVENTORY_FILES:
                raise ValueError("inventory file count limit exceeded")
            entry = _new_inventory_entry(relative, category, selection)
            if len(relative.parts) > MAX_INVENTORY_DEPTH:
                entry["diagnostics"].append({"category": category, "code": "depth_limit"})
                entries[entry["relative_path"]] = entry
                continue
            try:
                resolved = path.resolve()
                source_stat = path.lstat()
            except OSError as exc:
                entry["diagnostics"].append({"category": category, "code": type(exc).__name__})
                entries[entry["relative_path"]] = entry
                continue
            if not resolved.is_relative_to(root):
                entry["inventory_status"] = "path_escape"
                entry["diagnostics"].append({"category": category, "code": "path_escape"})
                entries[entry["relative_path"]] = entry
                continue
            if not stat.S_ISREG(source_stat.st_mode):
                entry["inventory_status"] = "non_regular"
                entry["diagnostics"].append({"category": category, "code": "non_regular"})
                entries[entry["relative_path"]] = entry
                continue
            entry["byte_size"] = source_stat.st_size
            if selection == "excluded_by_policy":
                entry["inventory_status"] = "available"
                entries[entry["relative_path"]] = entry
                continue
            if source_stat.st_size > MAX_JSON_BYTES:
                entry["inventory_status"] = "oversize"
                entry["diagnostics"].append({"category": category, "code": "oversize"})
                entries[entry["relative_path"]] = entry
                continue
            selected_bytes += source_stat.st_size
            if selected_bytes > MAX_TOTAL_JSON_BYTES:
                raise ValueError("selected JSON exceeds preview total size limit")
            try:
                entry["source_sha256"] = _hash_file(path)
            except OSError as exc:
                entry["diagnostics"].append({"category": category, "code": type(exc).__name__})
                entries[entry["relative_path"]] = entry
                continue
            entry["inventory_status"] = "available"
            entry["checksum_status"] = "computed"
            entries[entry["relative_path"]] = entry
    for relative, category in SELECTED_CATEGORIES.items():
        relative_path = relative.as_posix()
        if relative_path in entries:
            continue
        entry = _new_inventory_entry(relative, category, "selected_for_preview")
        entry["discovery"] = "expected_selected_missing"
        entry["inventory_status"] = "absent"
        entry["diagnostics"].append({"category": category, "code": "expected_selected_missing"})
        entries[relative_path] = entry
    files = [entries[key] for key in sorted(entries)]
    for index, entry in enumerate(files, start=1):
        entry["file_id"] = f"FILE-{index:06d}"
    counts = Counter({
        "inventoried": len(files),
        "selected": sum(entry["selection"] == "selected_for_preview" for entry in files),
        "excluded": sum(entry["selection"] == "excluded_by_policy" for entry in files),
        "unavailable": sum(entry["inventory_status"] != "available" for entry in files),
    })
    return {
        "phase": "inventory_only",
        "status": "inventory_only",
        "parser_version": PARSER_VERSION,
        "inventory_policy_version": INVENTORY_POLICY_VERSION,
        "coverage_warning": "Export records are not a complete account history.",
        "counts": dict(counts),
        "files": files,
    }


def _read_json(root: Path, relative: Path) -> Any:
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("source path escapes export root")
    source_stat = path.lstat()
    if not stat.S_ISREG(source_stat.st_mode):
        raise ValueError("source JSON is not a regular file")
    if source_stat.st_size > MAX_JSON_BYTES:
        raise ValueError("source JSON exceeds preview size limit")
    with path.open("r", encoding="utf-8-sig") as stream:
        return json.load(stream)


def _repair_if_clear(text: str) -> tuple[str, bool]:
    if not any("\u0080" <= char <= "\u009f" for char in text):
        return text, False
    try:
        repaired = text.encode("latin-1").decode("utf-8")
    except (UnicodeError, ValueError):
        return text, False
    return repaired, True


def _utc_instant(raw: Any, *, milliseconds: bool) -> datetime | None:
    if type(raw) is not int or raw <= 0:
        return None
    try:
        if milliseconds:
            seconds, remainder = divmod(raw, 1000)
            return datetime.fromtimestamp(seconds, timezone.utc).replace(
                microsecond=remainder * 1000
            )
        return datetime.fromtimestamp(raw, timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def _render_utc(instant: datetime) -> str:
    return instant.isoformat().replace("+00:00", "Z")


def _media_ref_status(root: Path, uri: Any) -> str:
    if not isinstance(uri, str) or not uri.strip():
        return "unsafe"
    value = uri.strip()
    try:
        parsed = urlsplit(value)
    except ValueError:
        return "unsafe"
    if parsed.scheme in {"http", "https"}:
        return "web_only"
    if (
        parsed.scheme
        or value.startswith(("//", "/", "\\"))
        or re.match(r"^[A-Za-z]:[\\/]", value)
    ):
        return "unsafe"
    candidate = PurePosixPath(value.replace("\\", "/"))
    if candidate.is_absolute() or ".." in candidate.parts:
        return "unsafe"
    path = root.joinpath(*candidate.parts)
    try:
        if not path.resolve().is_relative_to(root.resolve()):
            return "unsafe"
        if path.is_symlink():
            return "unsafe"
        for parent in path.parents:
            if parent == root:
                break
            if parent.is_symlink():
                return "unsafe"
    except (OSError, RuntimeError, ValueError):
        return "unsafe"
    try:
        source_stat = path.lstat()
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unsafe"
    return "local" if stat.S_ISREG(source_stat.st_mode) else "unsafe"


def _utc(raw: Any, *, milliseconds: bool) -> str | None:
    instant = _utc_instant(raw, milliseconds=milliseconds)
    return None if instant is None else _render_utc(instant)


def _label_value(item: dict[str, Any], label: str) -> str | None:
    values = item.get("label_values")
    if not isinstance(values, list):
        return None
    for field in values:
        if isinstance(field, dict) and field.get("label") == label:
            value = field.get("value")
            return value if isinstance(value, str) and value else None
    return None


def _owner_value(item: dict[str, Any], label: str) -> str | None:
    values = item.get("label_values")
    if not isinstance(values, list):
        return None
    for field in values:
        if not isinstance(field, dict) or field.get("title") != "Owner":
            continue
        entries = field.get("dict")
        if not isinstance(entries, list):
            return None
        for entry in entries:
            fields = entry.get("dict") if isinstance(entry, dict) else None
            if not isinstance(fields, list):
                continue
            for detail in fields:
                if isinstance(detail, dict) and detail.get("label") == label:
                    value = detail.get("value")
                    return value if isinstance(value, str) and value else None
    return None


def _text_field(value: str | None) -> dict[str, str | bool | None]:
    if value is None:
        return {"original": None, "normalized": None, "repaired": False}
    normalized, repaired = _repair_if_clear(value)
    return {"original": value, "normalized": normalized, "repaired": repaired}


def _label_timestamp(item: dict[str, Any], label: str) -> int | None:
    values = item.get("label_values")
    if not isinstance(values, list):
        return None
    for field in values:
        if isinstance(field, dict) and field.get("label") == label:
            raw = field.get("timestamp_value")
            return raw if type(raw) is int else None
    return None


def _post_key(url: str) -> str | None:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return None
    if parsed.scheme not in {"http", "https"} or parsed.hostname not in {
        "instagram.com", "www.instagram.com", "m.instagram.com"
    }:
        return None
    match = POST_PATH.match(parsed.path)
    if not match:
        return None
    return f"{match.group(1)}:{match.group(2)}"


def _window(times: list[str]) -> dict[str, str | None]:
    if not times:
        return {"first_utc": None, "last_utc": None}
    key = lambda value: datetime.fromisoformat(value.replace("Z", "+00:00"))
    return {"first_utc": min(times, key=key), "last_utc": max(times, key=key)}


def _new_action_ledger() -> dict[str, int | None]:
    return {
        "attempted": 0,
        "eligible": 0,
        "intentionally_skipped": 0,
        "failed": 0,
    }


def _null_action_ledger() -> dict[str, int | None]:
    return {key: None for key in _new_action_ledger()}


def _unavailable_reason(
    path: Path,
    error: Exception,
    manifest_entry: dict[str, Any] | None,
) -> str:
    if manifest_entry is not None:
        status = manifest_entry.get("inventory_status")
        status_reasons = {
            "absent": "absent",
            "unavailable": "unreadable",
            "unreadable": "unreadable",
            "oversize": "oversize",
            "non_regular": "non_regular",
            "path_escape": "path_escape",
        }
        if status in status_reasons:
            return status_reasons[status]
        if manifest_entry.get("discovery") == "expected_selected_missing":
            return "absent"
    if not path.exists():
        return "absent"
    if isinstance(error, json.JSONDecodeError):
        return "invalid_json"
    if isinstance(error, PermissionError):
        return "unreadable"
    if isinstance(error, FileNotFoundError):
        return "absent"
    if isinstance(error, IsADirectoryError):
        return "non_regular"
    return "unreadable"


def _new_action_outcome(
    *,
    outcome: str,
    source_row_key: str | None,
    category: str,
    ledger: str | None,
    relative: Path,
    selector: str | None,
    terminal_disposition: str | None,
    reason_code: str | None,
    manifest_entry: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    time_status: str | None = None,
) -> dict[str, Any]:
    file_id = manifest_entry.get("file_id") if manifest_entry else None
    checksum_status = (
        manifest_entry.get("checksum_status") if manifest_entry else None
    )
    checksum_available = (
        checksum_status == "computed"
        and bool(manifest_entry and manifest_entry.get("source_sha256"))
    )
    return {
        "outcome": outcome,
        "source_row_key": source_row_key,
        "source_row_key_scope": "batch_local" if source_row_key else None,
        "category": category,
        "ledger": ledger,
        "relative_path": relative.as_posix(),
        "selector": selector,
        "terminal_disposition": terminal_disposition,
        "reason_code": reason_code,
        "warnings": list(warnings or []),
        "time_status": time_status,
        "parser_version": PARSER_VERSION,
        "policy_version": ACTION_ROWS_POLICY_VERSION,
        "source_sha256_ref": (
            f"{file_id}.source_sha256"
            if file_id and checksum_available else None
        ),
    }


def _new_text_outcome(
    *,
    outcome: str,
    source_row_key: str | None,
    category: str,
    relative: Path,
    selector: str | None,
    terminal_disposition: str | None,
    reason_code: str | None,
    manifest_entry: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    time_status: str | None = None,
    payload_roles: list[str] | None = None,
) -> dict[str, Any]:
    result = _new_action_outcome(
        outcome=outcome,
        source_row_key=source_row_key,
        category=category,
        ledger="top_level",
        relative=relative,
        selector=selector,
        terminal_disposition=terminal_disposition,
        reason_code=reason_code,
        manifest_entry=manifest_entry,
        warnings=warnings,
        time_status=time_status,
    )
    result["policy_version"] = TEXT_ROWS_POLICY_VERSION
    result["payload_roles"] = list(payload_roles or [])
    return result


def _new_message_outcome(
    *,
    outcome: str,
    source_row_key: str | None,
    relative: Path,
    selector: str | None,
    terminal_disposition: str | None,
    reason_code: str | None,
    manifest_entry: dict[str, Any] | None = None,
    warnings: list[str] | None = None,
    time_status: str | None = None,
    payload_roles: list[str] | None = None,
    sender_status: str | None = None,
    media_availability: list[str] | None = None,
    media_ref_selectors: list[str] | None = None,
) -> dict[str, Any]:
    result = _new_action_outcome(
        outcome=outcome,
        source_row_key=source_row_key,
        category="messages",
        ledger="top_level",
        relative=relative,
        selector=selector,
        terminal_disposition=terminal_disposition,
        reason_code=reason_code,
        manifest_entry=manifest_entry,
        warnings=warnings,
        time_status=time_status,
    )
    result["policy_version"] = MESSAGE_ROWS_POLICY_VERSION
    result["payload_roles"] = list(payload_roles or [])
    result["sender_status"] = sender_status
    result["media_availability"] = list(media_availability or [])
    result["media_ref_selectors"] = list(media_ref_selectors or [])
    return result


def _action_equation(counts: dict[str, int | None]) -> dict[str, Any]:
    attempted = counts["attempted"]
    eligible = counts["eligible"]
    skipped = counts["intentionally_skipped"]
    failed = counts["failed"]
    balanced = (
        attempted == eligible + skipped + failed
        if all(type(value) is int for value in (attempted, eligible, skipped, failed))
        else None
    )
    return {
        "attempted": attempted,
        "eligible": eligible,
        "intentionally_skipped": skipped,
        "failed": failed,
        "balanced": balanced,
    }


def _category_status(unavailable_reason: str | None, valid_status: str) -> str:
    if unavailable_reason == "absent":
        return "absent"
    if unavailable_reason is not None:
        return "unavailable"
    return valid_status


def preview_export(
    root: Path,
    *,
    outcome_sink: OutcomeSink | None = None,
    max_message_rows_per_part: int = DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    max_selected_rows: int = DEFAULT_MAX_SELECTED_ROWS,
    max_media_refs_per_message: int = DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
) -> tuple[
    dict[str, Any],
    list[dict[str, Any]],
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
    list[dict[str, Any]],
    dict[str, Any],
]:
    """Return a redacted summary, private preview records, row outcomes, and reconciliation.

    Only the explicitly supported categories are parsed. Every reported count is a
    count of export records or inventoried files, not a claim about full history.
    """
    root = root.resolve()
    if not root.is_dir():
        raise ValueError("export root is not a directory")
    if not (root / ACTIVITY).is_dir():
        raise ValueError("expected Instagram activity folder not found")
    manifest = _inventory_export(root)
    manifest_entries = {
        entry["relative_path"]: entry for entry in manifest["files"]
    }
    row_keys = count(1)

    def _next_source_row_key() -> str:
        return f"ROW-{next(row_keys):06d}"

    action_categories = ("liked_posts", "saved_posts", "saved_collections")
    text_categories = ("profile", "post_comments", "reel_comments")
    all_categories = action_categories + text_categories + ("messages",)
    ledger_kinds = ("top_level", "nested_media_refs")
    ledger_counts = {
        category: {
            ledger: _new_action_ledger() for ledger in ledger_kinds
        }
        for category in action_categories
    }
    text_row_counts = {
        category: _new_action_ledger() for category in text_categories
    }
    unavailable_categories: dict[str, str | None] = {
        category: None for category in all_categories
    }
    messages_unavailable = False
    candidate_counts = {
        "post_liked_candidates": 0,
        "post_saved_candidates": 0,
        "collection_snapshot_candidates": 0,
        "collection_membership_candidates": 0,
        "alias_candidates": 0,
        "comment_event_candidates": 0,
        "comment_text_candidates": 0,
        "message_event_candidates": 0,
        "message_content_candidates": 0,
        "message_share_candidates": 0,
        "message_media_candidates": 0,
    }
    sink = outcome_sink or ListOutcomeSink(
        max_message_rows_per_part=max_message_rows_per_part,
        max_selected_rows=max_selected_rows,
    )
    outcomes = getattr(sink, "outcomes", [])

    def _record_action(category: str, ledger: str, disposition: str) -> None:
        ledger_counts[category][ledger]["attempted"] += 1
        ledger_counts[category][ledger][disposition] += 1

    def _record_text(category: str, disposition: str) -> None:
        text_row_counts[category]["attempted"] += 1
        text_row_counts[category][disposition] += 1

    diagnostics: list[dict[str, str]] = []
    owner_name: str | None = None
    profile_manifest_entry = manifest_entries.get(PROFILE.as_posix())
    profile_obj: Any = None
    profile_unavailable_reason: str | None = None
    try:
        profile_obj = _read_json(root, PROFILE)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        diagnostics.append({"category": "profile", "code": type(exc).__name__})
        profile_unavailable_reason = _unavailable_reason(
            root / PROFILE, exc, profile_manifest_entry
        )
    users = profile_obj.get("profile_user") if isinstance(profile_obj, dict) else None
    if profile_unavailable_reason is None and not isinstance(users, list):
        diagnostics.append({"category": "profile", "code": "unknown_shape"})
        profile_unavailable_reason = "unknown_shape"
        users = None
    if profile_unavailable_reason is not None:
        unavailable_categories["profile"] = profile_unavailable_reason
        sink.emit(_new_text_outcome(
            outcome="unavailable_file",
            source_row_key=None,
            category="profile",
            relative=PROFILE,
            selector=None,
            terminal_disposition=None,
            reason_code=profile_unavailable_reason,
            manifest_entry=profile_manifest_entry,
        ))
    else:
        for index, item in enumerate(users or []):
            selector = f"#/profile_user/{index}"
            reason_code: str | None = None
            name_value: str | None = None
            if not isinstance(item, dict):
                reason_code = "invalid_item"
            else:
                fields = item.get("string_map_data")
                field = fields.get("Name") if isinstance(fields, dict) else None
                raw_name = field.get("value") if isinstance(field, dict) else None
                if raw_name is None:
                    reason_code = "missing_name"
                elif not isinstance(raw_name, str) or not raw_name.strip():
                    reason_code = "invalid_name"
                else:
                    name_value = raw_name
            disposition = "failed" if reason_code else "eligible"
            _record_text("profile", disposition)
            sink.emit(_new_text_outcome(
                outcome="attempted",
                source_row_key=_next_source_row_key(),
                category="profile",
                relative=PROFILE,
                selector=selector,
                terminal_disposition=disposition,
                reason_code=reason_code,
                manifest_entry=profile_manifest_entry,
            ))
            if disposition == "eligible":
                candidate_counts["alias_candidates"] += 1
                if index == 0 and owner_name is None:
                    owner_name = _repair_if_clear(name_value or "")[0].casefold()
    if not owner_name:
        diagnostics.append({"category": "profile", "code": "owner_name_unavailable"})

    message_files = sorted(islice((root / MESSAGE_DIR).glob("**/message_*.json"), MAX_MESSAGE_PARTS + 1))
    if len(message_files) > MAX_MESSAGE_PARTS:
        raise ValueError("message part count exceeds preview limit")
    selected_files = [root / relative for relative in (
        PROFILE, LIKES, SAVES, COLLECTIONS, POST_COMMENTS, REEL_COMMENTS
    )] + message_files
    total_bytes = sum(path.lstat().st_size for path in selected_files if path.exists())
    if total_bytes > MAX_TOTAL_JSON_BYTES:
        raise ValueError("selected JSON exceeds preview total size limit")
    message_ledger = _new_action_ledger()
    message_counts = Counter({
        "records": 0,
        "invalid_item": 0,
        "missing_sender": 0,
        "invalid_time": 0,
        "timestamp_ms_fields": 0,
        "timestamp_seconds_fallbacks": 0,
        "content_fields": 0,
        "repairable_content_fields": 0,
        "candidate_owner_content": 0,
        "candidate_owner_text_without_share": 0,
        "candidate_owner_text_30_plus": 0,
        "with_share": 0,
        "unsafe_media_refs": 0,
    })
    message_time_min_instant: datetime | None = None
    message_time_max_instant: datetime | None = None
    threads: set[str] = set()
    sender_counts: Counter[str] = Counter()
    message_parts_read = 0
    messages_unavailable = False
    message_media_candidates = 0
    message_media_availability = Counter({
        "local": 0, "web_only": 0, "missing": 0, "unsafe": 0,
    })
    for path in message_files:
        relative = path.relative_to(root)
        manifest_entry = manifest_entries.get(relative.as_posix())
        try:
            obj = _read_json(root, relative)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            diagnostics.append({"category": "messages", "code": type(exc).__name__})
            messages_unavailable = True
            reason = _unavailable_reason(path, exc, manifest_entry)
            unavailable_categories["messages"] = reason
            sink.emit(_new_message_outcome(
                outcome="unavailable_file",
                source_row_key=None,
                relative=relative,
                selector=None,
                terminal_disposition=None,
                reason_code=reason,
                manifest_entry=manifest_entry,
                warnings=[],
                time_status=None,
                payload_roles=[],
                sender_status=None,
            ))
            continue
        messages = obj.get("messages") if isinstance(obj, dict) else None
        if not isinstance(messages, list):
            diagnostics.append({"category": "messages", "code": "unknown_shape"})
            messages_unavailable = True
            unavailable_categories["messages"] = "unknown_shape"
            sink.emit(_new_message_outcome(
                outcome="unavailable_file",
                source_row_key=None,
                relative=relative,
                selector=None,
                terminal_disposition=None,
                reason_code="unknown_shape",
                manifest_entry=manifest_entry,
                warnings=[],
                time_status=None,
                payload_roles=[],
                sender_status=None,
            ))
            continue
        message_parts_read += 1
        threads.add(str(relative.parent))
        message_counts["records"] += len(messages)
        for index, item in enumerate(messages):
            sink.record_message_row(relative.as_posix())
            selector = f"messages/{index}"
            if not isinstance(item, dict):
                message_counts["invalid_item"] += 1
                message_ledger["attempted"] += 1
                message_ledger["failed"] += 1
                sink.emit(_new_message_outcome(
                    outcome="attempted",
                    source_row_key=_next_source_row_key(),
                    relative=relative,
                    selector=selector,
                    terminal_disposition="failed",
                    reason_code="invalid_item",
                    manifest_entry=manifest_entry,
                    warnings=[],
                    time_status="unknown",
                    payload_roles=[],
                    sender_status="unknown_sender",
                ))
                continue
            message_ledger["attempted"] += 1
            sender = item.get("sender_name")
            warnings: list[str] = []
            if isinstance(sender, str) and sender.strip():
                sender_key = _repair_if_clear(sender)[0].casefold()
                sender_counts[sender_key] += 1
                if owner_name is None:
                    warnings.append("unknown_sender")
                    sender_status = "unknown_sender"
                elif sender_key == owner_name:
                    sender_status = "owner_candidate"
                else:
                    sender_status = "other_sender"
            else:
                message_counts["missing_sender"] += 1
                warnings.append("unknown_sender")
                sender_status = "unknown_sender"
            instant = _utc_instant(item.get("timestamp_ms"), milliseconds=True)
            if instant is not None:
                message_counts["timestamp_ms_fields"] += 1
            else:
                instant = _utc_instant(item.get("timestamp"), milliseconds=False)
                if instant is not None:
                    message_counts["timestamp_seconds_fallbacks"] += 1
            if instant is None:
                message_counts["invalid_time"] += 1
                warnings.append("unknown_time")
                time_status = "unknown"
            else:
                time_status = "known"
                if (
                    message_time_min_instant is None
                    or instant < message_time_min_instant
                ):
                    message_time_min_instant = instant
                if (
                    message_time_max_instant is None
                    or instant > message_time_max_instant
                ):
                    message_time_max_instant = instant
            payload_roles: list[str] = []
            content = item.get("content")
            if isinstance(content, str):
                message_counts["content_fields"] += 1
                normalized, repaired = _repair_if_clear(content)
                message_counts["repairable_content_fields"] += repaired
                if normalized.strip():
                    payload_roles.append("message_content_unreviewed")
                else:
                    payload_roles.append("empty_text")
                if sender_status == "owner_candidate":
                    message_counts["candidate_owner_content"] += 1
                    if "share" not in item:
                        message_counts["candidate_owner_text_without_share"] += 1
                        if len(normalized.strip()) >= 30:
                            message_counts["candidate_owner_text_30_plus"] += 1
            if "share" in item:
                message_counts["with_share"] += 1
                payload_roles.append("shared_content")
            media_availability: list[str] = []
            media_ref_selectors: list[str] = []
            message_media_refs = 0
            for field in ("photos", "videos", "files", "audio_files"):
                entries = item.get(field)
                if not isinstance(entries, list):
                    continue
                for ref_index, ref in enumerate(entries):
                    message_media_refs += 1
                    if message_media_refs > max_media_refs_per_message:
                        raise MediaReferenceLimitExceeded()
                    uri = ref.get("uri") if isinstance(ref, dict) else None
                    status = _media_ref_status(root, uri)
                    media_availability.append(status)
                    media_ref_selectors.append(
                        f"messages/{index}/{field}/{ref_index}"
                    )
                    message_media_availability[status] += 1
                    message_media_candidates += 1
                    if status == "unsafe":
                        message_counts["unsafe_media_refs"] += 1
            if media_availability:
                payload_roles.append("media_ref")
                if "unsafe" in media_availability:
                    warnings.append("unsafe_media_ref")
            message_ledger["eligible"] += 1
            sink.emit(_new_message_outcome(
                outcome="attempted",
                source_row_key=_next_source_row_key(),
                relative=relative,
                selector=selector,
                terminal_disposition="eligible",
                reason_code=None,
                manifest_entry=manifest_entry,
                warnings=warnings,
                time_status=time_status,
                payload_roles=payload_roles,
                sender_status=sender_status,
                media_availability=media_availability,
                media_ref_selectors=media_ref_selectors,
            ))

    message_time_min = (
        _render_utc(message_time_min_instant)
        if message_time_min_instant is not None
        else None
    )
    message_time_max = (
        _render_utc(message_time_max_instant)
        if message_time_max_instant is not None
        else None
    )
    message_counts["candidate_owner_messages"] = sender_counts[owner_name] if owner_name else 0

    actions: dict[str, dict[str, list[dict[str, Any]]]] = {
        "liked": defaultdict(list), "saved": defaultdict(list)
    }
    saved_library: list[dict[str, Any]] = []
    action_summaries: dict[str, dict[str, Any]] = {}
    for category, ledger_category, relative in (
        ("liked", "liked_posts", LIKES),
        ("saved", "saved_posts", SAVES),
    ):
        counts = Counter({
            "records": 0,
            "invalid_item": 0,
            "invalid_time": 0,
            "invalid_post_url": 0,
            "valid_post_url": 0,
            "nonempty_creator_caption": 0,
        })
        times: list[str] = []
        manifest_entry = manifest_entries.get(relative.as_posix())
        unavailable_reason: str | None = None
        try:
            obj = _read_json(root, relative)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            diagnostics.append({"category": category, "code": type(exc).__name__})
            unavailable_reason = _unavailable_reason(root / relative, exc, manifest_entry)
            obj = None
        if unavailable_reason is None and not isinstance(obj, list):
            diagnostics.append({"category": category, "code": "unknown_shape"})
            unavailable_reason = "unknown_shape"
            obj = None
        if unavailable_reason is not None:
            unavailable_categories[ledger_category] = unavailable_reason
            sink.emit(_new_action_outcome(
                outcome="unavailable_file",
                source_row_key=None,
                category=ledger_category,
                ledger="top_level",
                relative=relative,
                selector=None,
                terminal_disposition=None,
                reason_code=unavailable_reason,
                manifest_entry=manifest_entry,
            ))
        else:
            for index, item in enumerate(obj or []):
                counts["records"] += 1
                selector = f"#/{index}"
                if not isinstance(item, dict):
                    counts["invalid_item"] += 1
                    _record_action(ledger_category, "top_level", "failed")
                    sink.emit(_new_action_outcome(
                        outcome="attempted",
                        source_row_key=_next_source_row_key(),
                        category=ledger_category,
                        ledger="top_level",
                        relative=relative,
                        selector=selector,
                        terminal_disposition="failed",
                        reason_code="invalid_item",
                        manifest_entry=manifest_entry,
                    ))
                    continue
                instant = _utc(item.get("timestamp"), milliseconds=False)
                warnings: list[str] = []
                if instant is None:
                    counts["invalid_time"] += 1
                    warnings.append("unknown_time")
                else:
                    times.append(instant)
                url = _label_value(item, "URL")
                key = _post_key(url) if url else None
                if key is None:
                    counts["invalid_post_url"] += 1
                    _record_action(ledger_category, "top_level", "failed")
                    sink.emit(_new_action_outcome(
                        outcome="attempted",
                        source_row_key=_next_source_row_key(),
                        category=ledger_category,
                        ledger="top_level",
                        relative=relative,
                        selector=selector,
                        terminal_disposition="failed",
                        reason_code="invalid_post_url",
                        manifest_entry=manifest_entry,
                        warnings=warnings,
                        time_status="known" if instant is not None else "unknown",
                    ))
                    continue
                counts["valid_post_url"] += 1
                if _label_value(item, "Caption"):
                    counts["nonempty_creator_caption"] += 1
                _record_action(ledger_category, "top_level", "eligible")
                sink.emit(_new_action_outcome(
                    outcome="attempted",
                    source_row_key=_next_source_row_key(),
                    category=ledger_category,
                    ledger="top_level",
                    relative=relative,
                    selector=selector,
                    terminal_disposition="eligible",
                    reason_code=None,
                    manifest_entry=manifest_entry,
                    warnings=warnings,
                    time_status="known" if instant is not None else "unknown",
                ))
                candidate_key = (
                    "post_liked_candidates" if category == "liked"
                    else "post_saved_candidates"
                )
                candidate_counts[candidate_key] += 1
                actions[category][key].append({
                    "url": url,
                    "timestamp_seconds": item.get("timestamp"),
                    "source_selector": f"{relative.as_posix()}#/{index}",
                })
                if category == "saved":
                    saved_library.append({
                        "post_key": key,
                        "url": url,
                        "saved_at_seconds": item.get("timestamp"),
                        "saved_at_utc": instant,
                        "time_status": "known" if instant is not None else "unknown",
                        "warnings": list(warnings),
                        "creator_caption": _text_field(_label_value(item, "Caption")),
                        "creator_title": _text_field(_label_value(item, "Title")),
                        "creator_username": _text_field(_owner_value(item, "Username")),
                        "source_selector": f"{relative.as_posix()}#/{index}",
                    })
        action_summaries[category] = {
            **counts,
            "source_files_found": int((root / relative).exists()),
            "source_files_read": 1 if isinstance(obj, list) else 0,
            "unique_posts": len(actions[category]),
            "window": _window(times),
            "status": _category_status(
                unavailable_reason,
                "partial" if any(counts[key] for key in (
                    "invalid_item", "invalid_time", "invalid_post_url"
                )) else "available",
            ),
        }

    comments: dict[str, Any] = {}
    for category, relative, list_key in (
        ("post_comments", POST_COMMENTS, None),
        ("reel_comments", REEL_COMMENTS, "comments_reels_comments"),
    ):
        counts = Counter({
            "records": 0,
            "invalid_item": 0,
            "missing_fields": 0,
            "missing_comment_text": 0,
            "invalid_comment_text": 0,
            "missing_comment_evidence": 0,
            "nonempty_text": 0,
            "empty_text": 0,
            "eligible": 0,
            "failed": 0,
            "invalid_time": 0,
        })
        times: list[str] = []
        manifest_entry = manifest_entries.get(relative.as_posix())
        unavailable_reason: str | None = None
        rows: list[Any] | None = None
        obj: Any = None
        try:
            obj = _read_json(root, relative)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            diagnostics.append({"category": category, "code": type(exc).__name__})
            unavailable_reason = _unavailable_reason(root / relative, exc, manifest_entry)
        if unavailable_reason is None:
            if list_key is None:
                rows = obj if isinstance(obj, list) else None
            else:
                rows = obj.get(list_key) if isinstance(obj, dict) else None
            if not isinstance(rows, list):
                diagnostics.append({"category": category, "code": "unknown_shape"})
                unavailable_reason = "unknown_shape"
                rows = None
        if unavailable_reason is not None:
            unavailable_categories[category] = unavailable_reason
            sink.emit(_new_text_outcome(
                outcome="unavailable_file",
                source_row_key=None,
                category=category,
                relative=relative,
                selector=None,
                terminal_disposition=None,
                reason_code=unavailable_reason,
                manifest_entry=manifest_entry,
            ))
        else:
            for index, item in enumerate(rows or []):
                selector = f"#/{index}" if list_key is None else f"#/{list_key}/{index}"
                counts["records"] += 1
                warnings: list[str] = []
                reason_code: str | None = None
                has_text = False
                instant: str | None = None
                if not isinstance(item, dict):
                    reason_code = "invalid_item"
                else:
                    fields = item.get("string_map_data")
                    if not isinstance(fields, dict):
                        reason_code = "missing_fields"
                    else:
                        comment = fields.get("Comment")
                        comment_present = "Comment" in fields
                        comment_value = comment.get("value") if isinstance(comment, dict) else None
                        value_present = isinstance(comment, dict) and "value" in comment
                        if isinstance(comment_value, str):
                            if comment_value:
                                has_text = True
                                counts["nonempty_text"] += 1
                            else:
                                warnings.append("empty_text")
                                counts["empty_text"] += 1
                        else:
                            invalid_text = comment_present and (
                                not isinstance(comment, dict)
                                or (value_present and comment_value is not None)
                            )
                            warning = (
                                "invalid_comment_text" if invalid_text
                                else "missing_comment_text"
                            )
                            if "Time" in fields or "Media Owner" in fields:
                                warnings.append(warning)
                                counts[warning] += 1
                            else:
                                reason_code = "missing_comment_evidence"
                        stamp = fields.get("Time")
                        instant = _utc(
                            stamp.get("timestamp") if isinstance(stamp, dict) else None,
                            milliseconds=False,
                        )
                        if instant is None:
                            warnings.append("unknown_time")
                            counts["invalid_time"] += 1
                        else:
                            times.append(instant)
                if reason_code == "invalid_item":
                    counts["invalid_item"] += 1
                elif reason_code == "missing_fields":
                    counts["missing_fields"] += 1
                elif reason_code == "missing_comment_evidence":
                    counts["missing_comment_evidence"] += 1
                disposition = "failed" if reason_code else "eligible"
                counts[disposition] += 1
                _record_text(category, disposition)
                sink.emit(_new_text_outcome(
                    outcome="attempted",
                    source_row_key=_next_source_row_key(),
                    category=category,
                    relative=relative,
                    selector=selector,
                    terminal_disposition=disposition,
                    reason_code=reason_code,
                    manifest_entry=manifest_entry,
                    warnings=warnings,
                    time_status="known" if instant is not None else "unknown",
                    payload_roles=(
                        ["comment_content_unreviewed"] if has_text else []
                    ),
                ))
                if disposition == "eligible":
                    candidate_counts["comment_event_candidates"] += 1
                    if has_text:
                        candidate_counts["comment_text_candidates"] += 1
        comments[category] = {
            **counts,
            "source_files_found": int((root / relative).exists()),
            "source_files_read": 1 if isinstance(rows, list) else 0,
            "unavailable_reason": unavailable_reason,
            "window": _window(times),
            "status": _category_status(
                unavailable_reason,
                "partial" if any(counts[key] for key in (
                    "invalid_item", "missing_fields", "missing_comment_text",
                    "invalid_comment_text", "missing_comment_evidence",
                    "empty_text", "invalid_time"
                )) else "available",
            ),
        }

    collection_counts = Counter({
        "records": 0,
        "invalid_item": 0,
        "missing_label_values": 0,
        "missing_name": 0,
        "invalid_update_time": 0,
        "unknown_media_shape": 0,
        "nonempty": 0,
        "media_references": 0,
        "valid_post_urls": 0,
        "invalid_post_urls": 0,
        "matching_saved_posts": 0,
    })
    collection_rows: list[dict[str, Any]] = []
    memberships: dict[str, list[str]] = defaultdict(list)
    collection_times: list[str] = []
    collection_manifest_entry = manifest_entries.get(COLLECTIONS.as_posix())
    collection_unavailable_reason: str | None = None
    collection_parsed = False
    unavailable_nested_containers = 0
    try:
        raw_collections = _read_json(root, COLLECTIONS)
        collection_parsed = True
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        diagnostics.append({"category": "saved_collections", "code": type(exc).__name__})
        collection_unavailable_reason = _unavailable_reason(
            root / COLLECTIONS, exc, collection_manifest_entry
        )
        raw_collections = None
    if collection_parsed and not isinstance(raw_collections, list):
        diagnostics.append({"category": "saved_collections", "code": "unknown_shape"})
        collection_unavailable_reason = "unknown_shape"
        raw_collections = None
    if collection_unavailable_reason is not None:
        unavailable_categories["saved_collections"] = collection_unavailable_reason
        sink.emit(_new_action_outcome(
            outcome="unavailable_file",
            source_row_key=None,
            category="saved_collections",
            ledger="top_level",
            relative=COLLECTIONS,
            selector=None,
            terminal_disposition=None,
            reason_code=collection_unavailable_reason,
            manifest_entry=collection_manifest_entry,
        ))
    else:
        for index, item in enumerate(raw_collections or []):
            collection_counts["records"] += 1
            row_selector = f"#/{index}"
            if not isinstance(item, dict):
                collection_counts["invalid_item"] += 1
                diagnostics.append({"category": "saved_collections", "code": "invalid_item"})
                _record_action("saved_collections", "top_level", "failed")
                sink.emit(_new_action_outcome(
                    outcome="attempted",
                    source_row_key=_next_source_row_key(),
                    category="saved_collections",
                    ledger="top_level",
                    relative=COLLECTIONS,
                    selector=row_selector,
                    terminal_disposition="failed",
                    reason_code="invalid_item",
                    manifest_entry=collection_manifest_entry,
                ))
                continue
            selector = f"{COLLECTIONS.as_posix()}#/{index}"
            name = _label_value(item, "Name")
            parent_reason: str | None = None
            if name is None:
                collection_counts["missing_name"] += 1
                parent_reason = "missing_name"
            stamp = _label_timestamp(item, "Update time")
            instant = _utc(stamp, milliseconds=False)
            if instant:
                collection_times.append(instant)
            else:
                collection_counts["invalid_update_time"] += 1
                if parent_reason is None:
                    parent_reason = "invalid_update_time"
            values = item.get("label_values")
            if not isinstance(values, list):
                collection_counts["missing_label_values"] += 1
                diagnostics.append({"category": "saved_collections", "code": "missing_label_values"})
                _record_action("saved_collections", "top_level", "failed")
                sink.emit(_new_action_outcome(
                    outcome="attempted",
                    source_row_key=_next_source_row_key(),
                    category="saved_collections",
                    ledger="top_level",
                    relative=COLLECTIONS,
                    selector=row_selector,
                    terminal_disposition="failed",
                    reason_code="missing_label_values",
                    manifest_entry=collection_manifest_entry,
                ))
                continue
            parent_disposition = "eligible" if parent_reason is None else "failed"
            _record_action("saved_collections", "top_level", parent_disposition)
            sink.emit(_new_action_outcome(
                outcome="attempted",
                source_row_key=_next_source_row_key(),
                category="saved_collections",
                ledger="top_level",
                relative=COLLECTIONS,
                selector=row_selector,
                terminal_disposition=parent_disposition,
                reason_code=parent_reason,
                manifest_entry=collection_manifest_entry,
            ))
            if parent_disposition == "eligible":
                candidate_counts["collection_snapshot_candidates"] += 1
            members: list[dict[str, str]] = []
            for field_index, field in enumerate(values):
                if not isinstance(field, dict) or field.get("title") != "Media":
                    continue
                media = field.get("dict")
                if not isinstance(media, list):
                    collection_counts["unknown_media_shape"] += 1
                    unavailable_nested_containers += 1
                    diagnostics.append({"category": "saved_collections", "code": "unknown_media_shape"})
                    sink.emit(_new_action_outcome(
                        outcome="unavailable_nested_container",
                        source_row_key=None,
                        category="saved_collections",
                        ledger="nested_media_refs",
                        relative=COLLECTIONS,
                        selector=f"{row_selector}/label_values/{field_index}",
                        terminal_disposition=None,
                        reason_code="nested_container_unavailable",
                        manifest_entry=collection_manifest_entry,
                    ))
                    continue
                for media_index, entry in enumerate(media):
                    collection_counts["media_references"] += 1
                    nested_selector = (
                        f"{row_selector}/label_values/{field_index}/dict/{media_index}"
                    )
                    nested = entry.get("dict") if isinstance(entry, dict) else None
                    nested_fields = nested if isinstance(nested, list) else []
                    url = next(
                        (value for field in nested_fields if isinstance(field, dict)
                         and field.get("label") == "URL"
                         for value in [field.get("value")] if isinstance(value, str)),
                        None,
                    )
                    key = _post_key(url) if url else None
                    if key is None:
                        collection_counts["invalid_post_urls"] += 1
                        _record_action("saved_collections", "nested_media_refs", "failed")
                        sink.emit(_new_action_outcome(
                            outcome="attempted",
                            source_row_key=_next_source_row_key(),
                            category="saved_collections",
                            ledger="nested_media_refs",
                            relative=COLLECTIONS,
                            selector=nested_selector,
                            terminal_disposition="failed",
                            reason_code="invalid_post_url",
                            manifest_entry=collection_manifest_entry,
                        ))
                        continue
                    collection_counts["valid_post_urls"] += 1
                    _record_action("saved_collections", "nested_media_refs", "eligible")
                    sink.emit(_new_action_outcome(
                        outcome="attempted",
                        source_row_key=_next_source_row_key(),
                        category="saved_collections",
                        ledger="nested_media_refs",
                        relative=COLLECTIONS,
                        selector=nested_selector,
                        terminal_disposition="eligible",
                        reason_code=None,
                        manifest_entry=collection_manifest_entry,
                    ))
                    candidate_counts["collection_membership_candidates"] += 1
                    if key in actions["saved"]:
                        collection_counts["matching_saved_posts"] += 1
                    memberships[key].append(selector)
                    members.append({
                        "post_key": key,
                        "source_selector": f"{selector}/label_values/{field_index}/dict/{media_index}",
                    })
            collection_counts["nonempty"] += bool(members)
            collection_rows.append({
                "source_selector": selector,
                "name": _text_field(name),
                "type": _label_value(item, "Type"),
                "privacy": _label_value(item, "Privacy"),
                "updated_at_seconds": stamp,
                "members": members,
            })
    for saved_item in saved_library:
        saved_item["collection_source_selectors"] = memberships.get(saved_item["post_key"], [])

    keys = sorted(set(actions["liked"]) & set(actions["saved"]))
    overlap = [
        {"post_key": key, "liked": actions["liked"][key], "saved": actions["saved"][key]}
        for key in keys
    ]
    profile_summary: dict[str, Any] = {
        **text_row_counts["profile"],
        "alias_candidates": (
            None if unavailable_categories["profile"] is not None
            else candidate_counts["alias_candidates"]
        ),
        "source_files_found": int((root / PROFILE).exists()),
        "source_files_read": int(profile_unavailable_reason is None),
        "unavailable_reason": profile_unavailable_reason,
        "status": _category_status(
            profile_unavailable_reason,
            "partial" if text_row_counts["profile"]["failed"] else "available",
        ),
    }
    summary: dict[str, Any] = {
        "parser_version": PARSER_VERSION,
        "scope": "read_only_preview_of_selected_categories",
        "status": "partial" if diagnostics else "available",
        "coverage_warning": "Export records are not a complete account history.",
        "inventory": dict(manifest["counts"]),
        "profile": profile_summary,
        "messages": {
            **message_counts,
            "json_parts_found": len(message_files),
            "json_parts_read": message_parts_read,
            "threads_read": len(threads),
            "owner_match_basis": "current_profile_name_candidate_only" if owner_name else "unavailable",
            "window": {"first_utc": message_time_min, "last_utc": message_time_max},
            "media_availability": dict(message_media_availability),
            "media_availability_policy": MEDIA_POLICY_VERSION,
            "status": (
                "partial" if messages_unavailable or message_counts["invalid_item"] or message_counts["missing_sender"] or message_counts["invalid_time"]
                else "available" if message_parts_read else
                "unreadable" if message_files else "absent"
            ),
        },
        "actions": action_summaries,
        "saved_collections": {
            **collection_counts,
            "source_files_found": int((root / COLLECTIONS).exists()),
            "source_files_read": int(isinstance(raw_collections, list)),
            "window": _window(collection_times),
            "status": _category_status(
                collection_unavailable_reason,
                "partial" if any(collection_counts[key] for key in (
                    "invalid_item", "missing_label_values", "missing_name",
                    "invalid_update_time", "unknown_media_shape", "invalid_post_urls"
                )) else "available",
            ),
        },
        "comments": comments,
        "liked_and_saved_unique_posts": len(overlap),
        "diagnostics": diagnostics,
    }
    saved_library.sort(
        key=lambda item: item["saved_at_seconds"]
        if type(item["saved_at_seconds"]) is int else 0,
        reverse=True,
    )
    category_statuses = [
        summary["profile"]["status"],
        summary["messages"]["status"],
        *(item["status"] for item in summary["actions"].values()),
        summary["saved_collections"]["status"],
        *(item["status"] for item in summary["comments"].values()),
    ]
    if diagnostics or any(status != "available" for status in category_statuses):
        summary["status"] = "partial"

    categories: dict[str, Any] = {}
    for category in all_categories:
        unavailable_reason = unavailable_categories[category]
        ledgers: dict[str, Any] = {}
        if category in action_categories:
            for ledger in ledger_kinds:
                ledger_unavailable = unavailable_reason is not None and (
                    ledger == "top_level" or category == "saved_collections"
                )
                counts = (
                    _null_action_ledger()
                    if ledger_unavailable
                    else ledger_counts[category][ledger]
                )
                ledgers[ledger] = _action_equation(counts)
        elif category == "messages":
            counts = _null_action_ledger() if unavailable_reason is not None else message_ledger
            ledgers["top_level"] = _action_equation(counts)
        else:
            counts = (
                _null_action_ledger()
                if unavailable_reason is not None
                else text_row_counts[category]
            )
            ledgers["top_level"] = _action_equation(counts)
        categories[category] = {
            "availability": "unavailable" if unavailable_reason else "evaluated",
            "unavailable_reason": unavailable_reason,
            "ledgers": ledgers,
        }
        if category == "messages":
            categories[category]["media_availability"] = dict(message_media_availability)

    totals: dict[str, Any] = {}
    if any(unavailable_categories[category] is not None for category in all_categories):
        totals["top_level"] = _action_equation(_null_action_ledger())
    else:
        combined_top_level = _new_action_ledger()
        for category in action_categories:
            for key, value in ledger_counts[category]["top_level"].items():
                combined_top_level[key] += int(value or 0)
        for category in text_categories:
            for key, value in text_row_counts[category].items():
                combined_top_level[key] += int(value or 0)
        for key, value in message_ledger.items():
            combined_top_level[key] += int(value or 0)
        totals["top_level"] = _action_equation(combined_top_level)
    if unavailable_categories["saved_collections"] is not None:
        totals["nested_media_refs"] = _action_equation(_null_action_ledger())
    else:
        totals["nested_media_refs"] = _action_equation(
            ledger_counts["saved_collections"]["nested_media_refs"]
        )

    candidate_counts["message_event_candidates"] = int(message_ledger["eligible"] or 0)
    candidate_counts["message_content_candidates"] = message_counts["content_fields"]
    candidate_counts["message_share_candidates"] = message_counts["with_share"]
    candidate_counts["message_media_candidates"] = message_media_candidates
    candidate_owners = {
        "post_liked_candidates": ("liked_posts",),
        "post_saved_candidates": ("saved_posts",),
        "collection_snapshot_candidates": ("saved_collections",),
        "collection_membership_candidates": ("saved_collections",),
        "alias_candidates": ("profile",),
        "comment_event_candidates": ("post_comments", "reel_comments"),
        "comment_text_candidates": ("post_comments", "reel_comments"),
        "message_event_candidates": ("messages",),
        "message_content_candidates": ("messages",),
        "message_share_candidates": ("messages",),
        "message_media_candidates": ("messages",),
    }
    candidate_counts_report = {
        key: (
            None
            if any(unavailable_categories[owner] is not None for owner in owners)
            else candidate_counts[key]
        )
        for key, owners in candidate_owners.items()
    }
    warning_counts, outcome_counts = sink.counters()
    reconciliation: dict[str, Any] = {
        "phase": "selected_rows_partial",
        "status": (
            "incomplete"
            if any(unavailable_categories.values()) or unavailable_nested_containers
            else "partial"
        ),
        "coverage_warning": (
            "liked_posts, saved_posts, saved_collections, profile, post_comments, "
            "reel_comments, and message rows were evaluated where available; media availability and durable import remain separate."
        ),
        "count_semantics": "source row attempts, not canonical events",
        "equation": "attempted = eligible + intentionally_skipped + failed",
        "covered_categories": list(all_categories),
        "not_yet_evaluated_selected_categories": [],
        "source_row_key_policy": "batch_local_ephemeral_not_durable",
        "categories": categories,
        "totals_by_ledger": totals,
        "nested_media_refs_coverage": (
            "incomplete"
            if unavailable_nested_containers or unavailable_categories["saved_collections"]
            else "complete"
        ),
        "unavailable_nested_containers": unavailable_nested_containers,
        "candidate_counts": candidate_counts_report,
        "warning_counts": dict(warning_counts),
        "outcome_counts": {
            "attempted": outcome_counts["attempted"],
            "unavailable_file": outcome_counts["unavailable_file"],
            "unavailable_nested_container": outcome_counts["unavailable_nested_container"],
        },
        "unavailable_files": {
            category: reason
            for category, reason in unavailable_categories.items()
            if reason is not None
        },
        "manifest": {
            "phase": manifest["phase"],
            "status": manifest["status"],
            "inventory_policy_version": manifest["inventory_policy_version"],
        },
        "parser_version": PARSER_VERSION,
        "policy_versions": {
            "inventory": INVENTORY_POLICY_VERSION,
            "action_rows": ACTION_ROWS_POLICY_VERSION,
            "text_rows": TEXT_ROWS_POLICY_VERSION,
            "message_rows": MESSAGE_ROWS_POLICY_VERSION,
            "media": MEDIA_POLICY_VERSION,
            "writer": WRITER_POLICY_VERSION,
        },
        "completion_marker": "not_written",
    }
    return summary, overlap, saved_library, collection_rows, manifest, outcomes, reconciliation
