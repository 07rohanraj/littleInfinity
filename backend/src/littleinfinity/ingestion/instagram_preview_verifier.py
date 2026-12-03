"""Verify read-only Instagram preview artifacts without importing a vault."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path, PurePosixPath
from stat import S_ISREG
from typing import Any, Iterator

VERIFIER_PHASE = "read_only_preview_verification"
ARTIFACT_KIND = "read_only_preview"
REQUIRED_ARTIFACTS = ("manifest.json", "outcomes.jsonl", "reconciliation.json")
COMPLETION_ARTIFACT = "COMPLETE.json"
MAX_ARTIFACT_BYTES = 512 * 1024 * 1024
MAX_OUTCOME_LINE_CHARS = 1024 * 1024
MAX_OUTCOME_LINES = 1_000_000

ALL_CATEGORIES = (
    "liked_posts",
    "saved_posts",
    "saved_collections",
    "profile",
    "post_comments",
    "reel_comments",
    "messages",
)
ACTION_CATEGORIES = frozenset({"liked_posts", "saved_posts", "saved_collections"})
TEXT_CATEGORIES = frozenset({"profile", "post_comments", "reel_comments"})
LEDGER_FIELDS = ("attempted", "eligible", "intentionally_skipped", "failed")
LEDGER_KINDS = ("top_level", "nested_media_refs")
DISPOSITIONS = frozenset({"eligible", "intentionally_skipped", "failed"})
MEDIA_STATUSES = frozenset({"local", "web_only", "missing", "unsafe"})
EXPECTED_SELECTED_PATHS = {
    "personal_information/personal_information/personal_information.json": "profile",
    "your_instagram_activity/likes/liked_posts.json": "liked_posts",
    "your_instagram_activity/saved/saved_posts.json": "saved_posts",
    "your_instagram_activity/saved/saved_collections.json": "saved_collections",
    "your_instagram_activity/comments/post_comments_1.json": "post_comments",
    "your_instagram_activity/comments/reels_comments.json": "reel_comments",
}
CANDIDATE_OWNERS = {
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
INVENTORY_STATUS_REASONS = {
    "absent": "absent",
    "unavailable": "unreadable",
    "unreadable": "unreadable",
    "oversize": "oversize",
    "non_regular": "non_regular",
    "path_escape": "path_escape",
}
INVENTORY_STATUSES = frozenset({"available", *INVENTORY_STATUS_REASONS})
CHECKSUM_STATUSES = frozenset(
    {"computed", "unavailable", "not_computed_by_policy"}
)
SELECTIONS = frozenset({"selected_for_preview", "excluded_by_policy"})
DISCOVERIES = frozenset({"discovered", "expected_selected_missing"})
SHA256_REF = re.compile(r"^sha256:[0-9a-f]{64}$")
FILE_ID = re.compile(r"^FILE-[0-9]{6}$")


class PreviewVerificationError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _reject(code: str) -> None:
    raise PreviewVerificationError(code)


def _is_nonnegative_int(value: Any) -> bool:
    return type(value) is int and value >= 0


def _is_safe_relative_path(value: Any) -> bool:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        return False
    path = PurePosixPath(value)
    return (
        not path.is_absolute()
        and path.as_posix() == value
        and all(part not in {"", ".", ".."} for part in path.parts)
    )


def _artifact_path(directory: Path, name: str) -> tuple[Path, int]:
    path = directory / name
    try:
        source_stat = path.lstat()
    except FileNotFoundError:
        _reject("artifact_missing")
    except OSError:
        _reject("artifact_unreadable")
    if not S_ISREG(source_stat.st_mode):
        _reject("artifact_not_regular")
    try:
        resolved = path.resolve(strict=True)
    except OSError:
        _reject("artifact_unreadable")
    if not resolved.is_relative_to(directory.resolve()):
        _reject("artifact_path_escape")
    if source_stat.st_size > MAX_ARTIFACT_BYTES:
        _reject("artifact_too_large")
    return resolved, source_stat.st_size


def _load_json(directory: Path, name: str) -> dict[str, Any]:
    path, _ = _artifact_path(directory, name)
    try:
        with path.open("r", encoding="utf-8") as stream:
            value = json.load(stream)
    except (OSError, UnicodeError, json.JSONDecodeError):
        _reject("artifact_invalid_json")
    if not isinstance(value, dict):
        _reject("artifact_invalid_json")
    return value


def _iter_outcomes(directory: Path) -> Iterator[dict[str, Any]]:
    path, _ = _artifact_path(directory, "outcomes.jsonl")
    line_count = 0
    try:
        with path.open("r", encoding="utf-8") as stream:
            for line in stream:
                line_count += 1
                if line_count > MAX_OUTCOME_LINES:
                    _reject("outcome_line_limit")
                if len(line) > MAX_OUTCOME_LINE_CHARS:
                    _reject("outcome_line_limit")
                if not line.strip():
                    _reject("artifact_invalid_json")
                try:
                    value = json.loads(line)
                except (UnicodeError, json.JSONDecodeError):
                    _reject("artifact_invalid_json")
                if not isinstance(value, dict):
                    _reject("artifact_invalid_json")
                yield value
    except (OSError, UnicodeError):
        _reject("artifact_unreadable")


def _selected_parser_version(entry: dict[str, Any]) -> str | None:
    if entry["selection"] == "selected_for_preview":
        return entry["parser_version"]
    return None


def _verify_manifest(manifest: dict[str, Any]) -> tuple[
    dict[str, dict[str, Any]], dict[str, int], str, str
]:
    if (
        manifest.get("phase") != "inventory_only"
        or manifest.get("status") != "inventory_only"
    ):
        _reject("manifest_invalid")
    parser_version = manifest.get("parser_version")
    inventory_policy_version = manifest.get("inventory_policy_version")
    if (
        not isinstance(parser_version, str)
        or not parser_version
        or not isinstance(inventory_policy_version, str)
        or not inventory_policy_version
        or not isinstance(manifest.get("coverage_warning"), str)
        or not manifest["coverage_warning"]
    ):
        _reject("manifest_invalid")
    counts = manifest.get("counts")
    if not isinstance(counts, dict) or set(counts) != {
        "inventoried",
        "selected",
        "excluded",
        "unavailable",
    }:
        _reject("manifest_invalid")
    if any(not _is_nonnegative_int(value) for value in counts.values()):
        _reject("manifest_invalid")
    files = manifest.get("files")
    if not isinstance(files, list) or not files:
        _reject("manifest_invalid")

    entries: dict[str, dict[str, Any]] = {}
    file_ids: set[str] = set()
    for entry in files:
        if not isinstance(entry, dict):
            _reject("manifest_invalid")
        file_id = entry.get("file_id")
        relative_path = entry.get("relative_path")
        category = entry.get("category")
        discovery = entry.get("discovery")
        selection = entry.get("selection")
        inventory_status = entry.get("inventory_status")
        checksum_status = entry.get("checksum_status")
        source_sha256 = entry.get("source_sha256")
        byte_size = entry.get("byte_size")
        diagnostics = entry.get("diagnostics")
        if (
            not isinstance(file_id, str)
            or not FILE_ID.fullmatch(file_id)
            or file_id in file_ids
            or not _is_safe_relative_path(relative_path)
            or not isinstance(category, str)
            or not category
            or discovery not in DISCOVERIES
            or selection not in SELECTIONS
            or inventory_status not in INVENTORY_STATUSES
            or checksum_status not in CHECKSUM_STATUSES
            or not isinstance(diagnostics, list)
            or (
                byte_size is not None
                and not _is_nonnegative_int(byte_size)
            )
        ):
            _reject("manifest_invalid")
        if relative_path in entries:
            _reject("manifest_path_invalid")
        path_parts = PurePosixPath(relative_path).parts
        is_message_path = (
            len(path_parts) >= 4
            and path_parts[0] == "your_instagram_activity"
            and path_parts[1] == "messages"
            and path_parts[-1].startswith("message_")
            and path_parts[-1].endswith(".json")
        )
        if selection == "selected_for_preview":
            if EXPECTED_SELECTED_PATHS.get(relative_path) != category and not (
                category == "messages" and is_message_path
            ):
                _reject("manifest_category_mismatch")
        elif category != "unselected":
            _reject("manifest_category_mismatch")
        parser_entry = entry.get("parser_version")
        policies = entry.get("policy_versions")
        if selection == "selected_for_preview":
            if (
                parser_entry != parser_version
                or not isinstance(policies, dict)
                or policies.get("inventory") != inventory_policy_version
            ):
                _reject("manifest_invalid")
        elif parser_entry is not None or policies is not None:
            _reject("manifest_invalid")
        if selection == "selected_for_preview":
            if inventory_status == "available":
                if (
                    checksum_status != "computed"
                    or not isinstance(source_sha256, str)
                    or not SHA256_REF.fullmatch(source_sha256)
                ):
                    _reject("manifest_checksum_mismatch")
            elif checksum_status != "unavailable" or source_sha256 is not None:
                _reject("manifest_checksum_mismatch")
        elif (
            checksum_status != "not_computed_by_policy"
            or source_sha256 is not None
        ):
            _reject("manifest_checksum_mismatch")
        file_ids.add(file_id)
        entries[relative_path] = entry

    derived_counts = {
        "inventoried": len(entries),
        "selected": sum(
            entry["selection"] == "selected_for_preview"
            for entry in entries.values()
        ),
        "excluded": sum(
            entry["selection"] == "excluded_by_policy"
            for entry in entries.values()
        ),
        "unavailable": sum(
            entry["inventory_status"] != "available"
            for entry in entries.values()
        ),
    }
    if derived_counts != counts:
        _reject("manifest_counts_mismatch")

    for relative_path, category in EXPECTED_SELECTED_PATHS.items():
        entry = entries.get(relative_path)
        if (
            entry is None
            or entry["selection"] != "selected_for_preview"
            or entry["category"] != category
        ):
            _reject("manifest_path_invalid")

    return entries, derived_counts, parser_version, inventory_policy_version


def _parse_ledger(value: Any, code: str) -> dict[str, int | None] | None:
    if not isinstance(value, dict) or set(value) != {
        *LEDGER_FIELDS,
        "balanced",
    }:
        _reject(code)
    fields = {key: value[key] for key in LEDGER_FIELDS}
    if any(item is None for item in fields.values()):
        if any(item is not None for item in fields.values()):
            _reject(code)
        if value["balanced"] is not None:
            _reject(code)
        return None
    if any(not _is_nonnegative_int(item) for item in fields.values()):
        _reject(code)
    if value["balanced"] is not True:
        _reject("ledger_mismatch")
    if fields["attempted"] != (
        fields["eligible"]
        + fields["intentionally_skipped"]
        + fields["failed"]
    ):
        _reject("ledger_mismatch")
    return fields


def _policy_version_for(category: str, reconciliation: dict[str, Any]) -> Any:
    policies = reconciliation["policy_versions"]
    if category in ACTION_CATEGORIES:
        return policies["action_rows"]
    if category in TEXT_CATEGORIES:
        return policies["text_rows"]
    return policies["message_rows"]


def _verify_reconciliation(
    reconciliation: dict[str, Any],
    manifest: dict[str, Any],
    parser_version: str,
    inventory_policy_version: str,
    expected_completion_marker: str,
) -> tuple[
    dict[str, Any],
    dict[str, dict[str, dict[str, int | None] | None]],
    dict[str, dict[str, int | None] | None],
    dict[str, Any],
]:
    if (
        reconciliation.get("phase") != "selected_rows_partial"
        or reconciliation.get("count_semantics")
        != "source row attempts, not canonical events"
        or reconciliation.get("equation")
        != "attempted = eligible + intentionally_skipped + failed"
        or reconciliation.get("source_row_key_policy")
        != "batch_local_ephemeral_not_durable"
        or reconciliation.get("not_yet_evaluated_selected_categories") != []
        or not isinstance(reconciliation.get("coverage_warning"), str)
        or not reconciliation["coverage_warning"]
    ):
        _reject("reconciliation_invalid")
    if reconciliation.get("completion_marker") != expected_completion_marker:
        if expected_completion_marker == "not_written":
            _reject("completion_marker_present")
        _reject("completion_marker_missing")
    if reconciliation.get("parser_version") != parser_version:
        _reject("reconciliation_manifest_mismatch")
    if reconciliation.get("manifest") != {
        "phase": manifest["phase"],
        "status": manifest["status"],
        "inventory_policy_version": manifest["inventory_policy_version"],
    }:
        _reject("reconciliation_manifest_mismatch")

    policy_versions = reconciliation.get("policy_versions")
    if (
        not isinstance(policy_versions, dict)
        or set(policy_versions) != {
            "inventory",
            "action_rows",
            "text_rows",
            "message_rows",
            "media",
            "writer",
        }
        or any(
            not isinstance(value, str) or not value
            for value in policy_versions.values()
        )
        or policy_versions.get("inventory") != inventory_policy_version
    ):
        _reject("reconciliation_policy_mismatch")

    covered = reconciliation.get("covered_categories")
    if (
        not isinstance(covered, list)
        or len(covered) != len(ALL_CATEGORIES)
        or set(covered) != set(ALL_CATEGORIES)
    ):
        _reject("reconciliation_invalid")
    categories = reconciliation.get("categories")
    if not isinstance(categories, dict) or set(categories) != set(ALL_CATEGORIES):
        _reject("reconciliation_invalid")

    parsed_categories: dict[
        str, dict[str, dict[str, int | None] | None]
    ] = {}
    for category in ALL_CATEGORIES:
        record = categories[category]
        if not isinstance(record, dict):
            _reject("reconciliation_invalid")
        availability = record.get("availability")
        unavailable_reason = record.get("unavailable_reason")
        if availability not in {"evaluated", "unavailable"}:
            _reject("reconciliation_invalid")
        if availability == "evaluated":
            if unavailable_reason is not None:
                _reject("reconciliation_invalid")
        elif not isinstance(unavailable_reason, str) or not unavailable_reason:
            _reject("reconciliation_invalid")
        ledgers = record.get("ledgers")
        expected_ledgers = (
            LEDGER_KINDS if category in ACTION_CATEGORIES else ("top_level",)
        )
        if not isinstance(ledgers, dict) or set(ledgers) != set(expected_ledgers):
            _reject("reconciliation_invalid")
        parsed_ledgers: dict[str, dict[str, int | None] | None] = {}
        for ledger in expected_ledgers:
            parsed = _parse_ledger(ledgers[ledger], "reconciliation_invalid")
            parsed_ledgers[ledger] = parsed
            if availability == "unavailable":
                if ledger == "top_level" and parsed is not None:
                    _reject("unavailable_count_not_null")
                if (
                    ledger == "nested_media_refs"
                    and category == "saved_collections"
                    and parsed is not None
                ):
                    _reject("unavailable_count_not_null")
            elif parsed is None:
                _reject("unavailable_count_not_null")
        if category == "messages":
            media = record.get("media_availability")
            if (
                not isinstance(media, dict)
                or set(media) != MEDIA_STATUSES
                or any(not _is_nonnegative_int(value) for value in media.values())
            ):
                _reject("reconciliation_invalid")
        parsed_categories[category] = parsed_ledgers

    unavailable_nested = reconciliation.get("unavailable_nested_containers")
    if not _is_nonnegative_int(unavailable_nested):
        _reject("reconciliation_invalid")
    has_unavailable = any(
        categories[category]["availability"] == "unavailable"
        for category in ALL_CATEGORIES
    )
    expected_status = (
        "incomplete"
        if has_unavailable or unavailable_nested
        else "partial"
    )
    if reconciliation.get("status") != expected_status:
        _reject("status_mismatch")
    expected_coverage = (
        "incomplete"
        if unavailable_nested
        or categories["saved_collections"]["availability"] == "unavailable"
        else "complete"
    )
    if reconciliation.get("nested_media_refs_coverage") != expected_coverage:
        _reject("status_mismatch")

    unavailable_files = reconciliation.get("unavailable_files")
    if (
        not isinstance(unavailable_files, dict)
        or set(unavailable_files)
        != {
            category
            for category in ALL_CATEGORIES
            if categories[category]["availability"] == "unavailable"
        }
        or any(
            not isinstance(reason, str) or not reason
            for reason in unavailable_files.values()
        )
    ):
        _reject("reconciliation_invalid")

    totals = reconciliation.get("totals_by_ledger")
    if not isinstance(totals, dict) or set(totals) != set(LEDGER_KINDS):
        _reject("reconciliation_invalid")
    parsed_totals: dict[str, dict[str, int | None] | None] = {}
    for ledger in LEDGER_KINDS:
        parsed_totals[ledger] = _parse_ledger(
            totals[ledger], "reconciliation_invalid"
        )

    expected_top = None
    if not has_unavailable:
        expected_top = {key: 0 for key in LEDGER_FIELDS}
        for category in ALL_CATEGORIES:
            counts = parsed_categories[category].get("top_level")
            if counts is None:
                _reject("totals_mismatch")
            for key in LEDGER_FIELDS:
                expected_top[key] += counts[key]
    if expected_top is None:
        if parsed_totals["top_level"] is not None:
            _reject("unavailable_count_not_null")
    elif parsed_totals["top_level"] != expected_top:
        _reject("totals_mismatch")

    if categories["saved_collections"]["availability"] == "unavailable":
        if parsed_totals["nested_media_refs"] is not None:
            _reject("unavailable_count_not_null")
    else:
        expected_nested = parsed_categories["saved_collections"].get(
            "nested_media_refs"
        )
        if expected_nested is None:
            _reject("totals_mismatch")
        if parsed_totals["nested_media_refs"] != expected_nested:
            _reject("totals_mismatch")

    candidate_counts = reconciliation.get("candidate_counts")
    if (
        not isinstance(candidate_counts, dict)
        or set(candidate_counts) != set(CANDIDATE_OWNERS)
        or any(
            value is not None and not _is_nonnegative_int(value)
            for value in candidate_counts.values()
        )
    ):
        _reject("reconciliation_invalid")
    warning_counts = reconciliation.get("warning_counts")
    if (
        not isinstance(warning_counts, dict)
        or any(
            not isinstance(key, str)
            or not key
            or not _is_nonnegative_int(value)
            for key, value in warning_counts.items()
        )
    ):
        _reject("reconciliation_invalid")
    outcome_counts = reconciliation.get("outcome_counts")
    if (
        not isinstance(outcome_counts, dict)
        or set(outcome_counts)
        != {"attempted", "unavailable_file", "unavailable_nested_container"}
        or any(not _is_nonnegative_int(value) for value in outcome_counts.values())
    ):
        _reject("reconciliation_invalid")

    return (
        parsed_categories,
        parsed_totals,
        {
            "candidate_counts": candidate_counts,
            "warning_counts": warning_counts,
            "outcome_counts": outcome_counts,
            "unavailable_nested_containers": unavailable_nested,
        },
        categories,
    )


def _expected_checksum_ref(entry: dict[str, Any]) -> str | None:
    if (
        entry["checksum_status"] == "computed"
        and isinstance(entry["source_sha256"], str)
        and entry["source_sha256"]
    ):
        return f"{entry['file_id']}.source_sha256"
    return None


def verify_preview_outputs(
    preview_output_dir: Path | str,
    *,
    completion_marker: str = "not_written",
) -> dict[str, Any]:
    directory = Path(preview_output_dir)
    if not directory.is_dir():
        _reject("artifact_missing")
    marker_path = directory / COMPLETION_ARTIFACT
    if completion_marker == "not_written":
        if marker_path.exists():
            _reject("completion_marker_present")
    elif not marker_path.is_file():
        _reject("completion_marker_missing")

    manifest = _load_json(directory, "manifest.json")
    entries, manifest_counts, parser_version, inventory_policy_version = (
        _verify_manifest(manifest)
    )
    reconciliation = _load_json(directory, "reconciliation.json")
    (
        category_ledgers,
        _totals,
        reconciliation_counts,
        categories,
    ) = _verify_reconciliation(
        reconciliation,
        manifest,
        parser_version,
        inventory_policy_version,
        completion_marker,
    )

    outcome_totals: Counter[str] = Counter()
    warning_totals: Counter[str] = Counter()
    attempted: Counter[tuple[str, str, str]] = Counter()
    row_keys: set[str] = set()
    unavailable_file_paths: dict[str, str] = {}
    unavailable_file_categories: set[str] = set()
    unavailable_nested = 0
    candidates: Counter[str] = Counter()

    for record in _iter_outcomes(directory):
        outcome = record.get("outcome")
        category = record.get("category")
        ledger = record.get("ledger")
        relative_path = record.get("relative_path")
        entry = entries.get(relative_path)
        if entry is None:
            _reject("outcome_unknown_file")
        if entry["selection"] != "selected_for_preview":
            _reject("outcome_unknown_file")
        if category != entry["category"]:
            _reject("outcome_category_mismatch")
        if ledger not in LEDGER_KINDS:
            _reject("outcome_invalid")
        if category not in ACTION_CATEGORIES and ledger != "top_level":
            _reject("outcome_invalid")
        if (
            record.get("parser_version") != parser_version
            or record.get("policy_version")
            != _policy_version_for(category, reconciliation)
        ):
            _reject("outcome_policy_mismatch")
        if record.get("source_sha256_ref") != _expected_checksum_ref(entry):
            _reject("outcome_checksum_ref_mismatch")
        warnings = record.get("warnings")
        if (
            not isinstance(warnings, list)
            or any(not isinstance(warning, str) or not warning for warning in warnings)
        ):
            _reject("outcome_invalid")
        warning_totals.update(warnings)
        time_status = record.get("time_status")
        if time_status not in {None, "known", "unknown"}:
            _reject("outcome_invalid")

        if outcome == "attempted":
            source_row_key = record.get("source_row_key")
            disposition = record.get("terminal_disposition")
            reason_code = record.get("reason_code")
            if (
                not isinstance(source_row_key, str)
                or not source_row_key
                or record.get("source_row_key_scope") != "batch_local"
                or source_row_key in row_keys
                or not isinstance(record.get("selector"), str)
                or not record["selector"]
                or disposition not in DISPOSITIONS
                or (
                    disposition == "eligible"
                    and reason_code is not None
                )
                or (
                    disposition != "eligible"
                    and (not isinstance(reason_code, str) or not reason_code)
                )
            ):
                _reject("outcome_invalid")
            row_keys.add(source_row_key)
            outcome_totals["attempted"] += 1
            attempted[(category, ledger, "attempted")] += 1
            attempted[(category, ledger, disposition)] += 1

            if category in TEXT_CATEGORIES:
                payload_roles = record.get("payload_roles")
                if (
                    not isinstance(payload_roles, list)
                    or any(
                        not isinstance(role, str) or not role
                        for role in payload_roles
                    )
                ):
                    _reject("outcome_invalid")
            if category == "messages":
                payload_roles = record.get("payload_roles")
                media = record.get("media_availability")
                selectors = record.get("media_ref_selectors")
                if (
                    not isinstance(payload_roles, list)
                    or any(
                        not isinstance(role, str) or not role
                        for role in payload_roles
                    )
                    or not isinstance(media, list)
                    or any(status not in MEDIA_STATUSES for status in media)
                    or not isinstance(selectors, list)
                    or len(selectors) != len(media)
                    or any(
                        not isinstance(selector, str) or not selector
                        for selector in selectors
                    )
                    or record.get("sender_status")
                    not in {
                        "owner_candidate",
                        "other_sender",
                        "unknown_sender",
                    }
                ):
                    _reject("outcome_invalid")
                if disposition == "eligible":
                    candidates["message_event_candidates"] += 1
                    if any(
                        role in {"message_content_unreviewed", "empty_text"}
                        for role in payload_roles
                    ):
                        candidates["message_content_candidates"] += 1
                    if "shared_content" in payload_roles:
                        candidates["message_share_candidates"] += 1
                    candidates["message_media_candidates"] += len(media)
            elif disposition == "eligible":
                if category == "liked_posts":
                    candidates["post_liked_candidates"] += 1
                elif category == "saved_posts":
                    candidates["post_saved_candidates"] += 1
                elif category == "saved_collections":
                    if ledger == "top_level":
                        candidates["collection_snapshot_candidates"] += 1
                    else:
                        candidates["collection_membership_candidates"] += 1
                elif category == "profile":
                    candidates["alias_candidates"] += 1
                elif category in {"post_comments", "reel_comments"}:
                    candidates["comment_event_candidates"] += 1
                    if "comment_content_unreviewed" in record["payload_roles"]:
                        candidates["comment_text_candidates"] += 1
        elif outcome == "unavailable_file":
            if (
                ledger != "top_level"
                or record.get("source_row_key") is not None
                or record.get("source_row_key_scope") is not None
                or record.get("selector") is not None
                or record.get("terminal_disposition") is not None
                or not isinstance(record.get("reason_code"), str)
                or not record["reason_code"]
            ):
                _reject("outcome_invalid")
            if relative_path in unavailable_file_paths:
                _reject("outcome_invalid")
            reason = record["reason_code"]
            if entry["inventory_status"] in INVENTORY_STATUS_REASONS:
                if INVENTORY_STATUS_REASONS[entry["inventory_status"]] != reason:
                    _reject("unavailable_reason_mismatch")
            elif reason not in {"invalid_json", "unknown_shape", "unreadable"}:
                _reject("unavailable_reason_mismatch")
            unavailable_file_paths[relative_path] = reason
            unavailable_file_categories.add(category)
            outcome_totals["unavailable_file"] += 1
        elif outcome == "unavailable_nested_container":
            if (
                category != "saved_collections"
                or ledger != "nested_media_refs"
                or record.get("source_row_key") is not None
                or record.get("source_row_key_scope") is not None
                or not isinstance(record.get("selector"), str)
                or not record["selector"]
                or record.get("terminal_disposition") is not None
                or record.get("reason_code") != "nested_container_unavailable"
            ):
                _reject("outcome_invalid")
            unavailable_nested += 1
            outcome_totals["unavailable_nested_container"] += 1
        else:
            _reject("outcome_invalid")

    reported_outcomes = {
        key: outcome_totals[key]
        for key in (
            "attempted",
            "unavailable_file",
            "unavailable_nested_container",
        )
    }
    if reported_outcomes != reconciliation_counts["outcome_counts"]:
        _reject("outcome_count_mismatch")
    if dict(warning_totals) != reconciliation_counts["warning_counts"]:
        _reject("warning_count_mismatch")
    if unavailable_nested != reconciliation_counts["unavailable_nested_containers"]:
        _reject("unavailable_count_mismatch")

    for category in ALL_CATEGORIES:
        availability = categories[category]["availability"]
        for ledger, counts in category_ledgers[category].items():
            if counts is None:
                continue
            if availability == "unavailable" and ledger == "top_level":
                _reject("unavailable_count_not_null")
            for disposition in LEDGER_FIELDS:
                if counts[disposition] != attempted[(category, ledger, disposition)]:
                    _reject("ledger_mismatch")

    for key, owners in CANDIDATE_OWNERS.items():
        owners_unavailable = any(
            categories[owner]["availability"] == "unavailable"
            for owner in owners
        )
        reported = reconciliation_counts["candidate_counts"][key]
        if owners_unavailable:
            if reported is not None:
                _reject("candidate_count_mismatch")
        elif reported is None or reported != candidates[key]:
            _reject("candidate_count_mismatch")

    for relative_path, entry in entries.items():
        if (
            entry["selection"] == "selected_for_preview"
            and entry["inventory_status"] != "available"
            and relative_path not in unavailable_file_paths
        ):
            _reject("unavailable_outcome_missing")
    for category in ALL_CATEGORIES:
        if (
            categories[category]["availability"] == "unavailable"
            and category not in unavailable_file_categories
        ):
            _reject("unavailable_outcome_missing")
    for category in unavailable_file_categories:
        if categories[category]["availability"] != "unavailable":
            _reject("unavailable_count_not_null")

    eligible = sum(
        count
        for (category, ledger, disposition), count in attempted.items()
        if disposition == "eligible"
    )
    failed = sum(
        count
        for (category, ledger, disposition), count in attempted.items()
        if disposition == "failed"
    )
    skipped = sum(
        count
        for (category, ledger, disposition), count in attempted.items()
        if disposition == "intentionally_skipped"
    )
    return {
        "status": "verified",
        "artifact_kind": ARTIFACT_KIND,
        "phase": VERIFIER_PHASE,
        "parser_version": parser_version,
        "counts": {
            "files": manifest_counts["inventoried"],
            "selected_files": manifest_counts["selected"],
            "attempted_outcomes": outcome_totals["attempted"],
            "eligible_outcomes": eligible,
            "failed_outcomes": failed,
            "intentionally_skipped_outcomes": skipped,
            "unavailable_file_outcomes": outcome_totals["unavailable_file"],
            "unavailable_nested_container_outcomes": unavailable_nested,
        },
    }
