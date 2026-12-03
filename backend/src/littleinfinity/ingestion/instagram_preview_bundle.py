"""Publish and verify versioned read-only Instagram preview generations."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from stat import S_ISREG
from typing import Any

from littleinfinity.ingestion.adapters.instagram_json import preview_export
from littleinfinity.ingestion.adapters.instagram_outcome_sink import (
    DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
    DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    DEFAULT_MAX_SELECTED_ROWS,
    FileOutcomeSink,
)
from littleinfinity.ingestion.instagram_preview_verifier import (
    PreviewVerificationError,
    verify_preview_outputs,
)

BUNDLE_ARTIFACTS = (
    "preview.json",
    "manifest.json",
    "outcomes.jsonl",
    "reconciliation.json",
    "both_liked_saved.json",
    "saved_post_library.json",
    "saved_collections.json",
)
BUNDLE_MARKER = "COMPLETE.json"
BUNDLE_MARKER_VERSION = "preview-bundle-complete-1"
BUNDLE_ARTIFACT_KIND = "read_only_preview_bundle"
BUNDLE_PHASE = "read_only_preview_bundle_verification"
BUNDLE_WRITER_POLICY_VERSION = "writer-2-versioned-bundle"
_SHA256_REF = re.compile(r"^sha256:[0-9a-f]{64}$")
_GENERATION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


class PreviewBundleError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _reject(code: str) -> None:
    raise PreviewVerificationError(code)


def validate_private_destination(destination: Path) -> Path:
    repository = Path(__file__).resolve().parents[4]
    private_workspace = repository / "Data"
    resolved = destination.resolve()
    if resolved.is_relative_to(repository) and not resolved.is_relative_to(
        private_workspace
    ):
        raise PreviewBundleError("private_output_location_not_allowed")
    return resolved


def _new_generation_id() -> str:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    return f"preview-{timestamp}-{uuid.uuid4().hex[:8]}"


def _write_json(path: Path, payload: Any) -> None:
    with path.open("w", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return f"sha256:{digest.hexdigest()}"


def _marker_payload(
    generation_id: str,
    summary: dict[str, Any],
    staging: Path,
) -> dict[str, Any]:
    artifacts = {
        name: {
            "size": (staging / name).stat().st_size,
            "sha256": _sha256(staging / name),
        }
        for name in BUNDLE_ARTIFACTS
    }
    return {
        "marker_version": BUNDLE_MARKER_VERSION,
        "artifact_kind": BUNDLE_ARTIFACT_KIND,
        "generation": generation_id,
        "parser_version": summary["parser_version"],
        "writer_policy_version": BUNDLE_WRITER_POLICY_VERSION,
        "artifacts": artifacts,
    }


def write_preview_bundle(
    export_root: Path,
    destination: Path,
    *,
    generation_id: str | None = None,
    max_message_rows_per_part: int = DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    max_selected_rows: int = DEFAULT_MAX_SELECTED_ROWS,
    max_media_refs_per_message: int = DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
    fail_before_marker: bool = False,
) -> dict[str, Any]:
    destination = validate_private_destination(destination)
    generation_id = generation_id or _new_generation_id()
    if not _GENERATION_ID.fullmatch(generation_id):
        raise PreviewBundleError("bundle_generation_invalid")
    generations = destination / "generations"
    generations.mkdir(parents=True, exist_ok=True)
    staging_root = destination / ".staging"
    staging_root.mkdir(parents=True, exist_ok=True)
    target = generations / generation_id
    if target.exists():
        raise PreviewBundleError("bundle_generation_exists")
    staging = Path(
        tempfile.mkdtemp(prefix=f"{generation_id}-", dir=staging_root)
    )
    try:
        with (staging / "outcomes.jsonl").open("w", encoding="utf-8") as stream:
            sink = FileOutcomeSink(
                stream,
                max_message_rows_per_part=max_message_rows_per_part,
                max_selected_rows=max_selected_rows,
            )
            (
                summary,
                overlap,
                saved_library,
                collection_rows,
                manifest,
                _,
                reconciliation,
            ) = preview_export(
                export_root,
                outcome_sink=sink,
                max_media_refs_per_message=max_media_refs_per_message,
            )
            sink.finish()
        reconciliation = dict(reconciliation)
        reconciliation["policy_versions"] = dict(reconciliation["policy_versions"])
        reconciliation["policy_versions"]["writer"] = BUNDLE_WRITER_POLICY_VERSION
        reconciliation["completion_marker"] = BUNDLE_MARKER_VERSION
        payloads = {
            "preview.json": summary,
            "manifest.json": manifest,
            "reconciliation.json": reconciliation,
            "both_liked_saved.json": overlap,
            "saved_post_library.json": saved_library,
            "saved_collections.json": collection_rows,
        }
        for name, payload in payloads.items():
            _write_json(staging / name, payload)
        if fail_before_marker:
            raise OSError("injected_before_marker")
        marker = _marker_payload(generation_id, summary, staging)
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=staging,
            prefix=".instagram-bundle-",
            suffix=".tmp",
            delete=False,
        ) as stream:
            json.dump(marker, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
            marker_temp = Path(stream.name)
        os.replace(marker_temp, staging / BUNDLE_MARKER)
        os.replace(staging, target)
        staging = None
        return summary
    finally:
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)


def _read_marker(generation_dir: Path) -> dict[str, Any]:
    marker_path = generation_dir / BUNDLE_MARKER
    try:
        marker_stat = marker_path.lstat()
    except FileNotFoundError:
        _reject("bundle_marker_missing")
    except OSError:
        _reject("bundle_marker_unreadable")
    if not S_ISREG(marker_stat.st_mode):
        _reject("bundle_marker_invalid")
    try:
        resolved = marker_path.resolve(strict=True)
    except OSError:
        _reject("bundle_marker_unreadable")
    if not resolved.is_relative_to(generation_dir.resolve()):
        _reject("bundle_marker_invalid")
    try:
        marker = json.loads(marker_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        _reject("bundle_marker_unreadable")
    if not isinstance(marker, dict) or set(marker) != {
        "marker_version",
        "artifact_kind",
        "generation",
        "parser_version",
        "writer_policy_version",
        "artifacts",
    }:
        _reject("bundle_marker_invalid")
    if (
        marker["marker_version"] != BUNDLE_MARKER_VERSION
        or marker["artifact_kind"] != BUNDLE_ARTIFACT_KIND
        or marker["generation"] != generation_dir.name
        or not isinstance(marker["parser_version"], str)
        or not marker["parser_version"]
        or marker["writer_policy_version"] != BUNDLE_WRITER_POLICY_VERSION
    ):
        _reject("bundle_marker_invalid")
    artifacts = marker["artifacts"]
    if not isinstance(artifacts, dict) or set(artifacts) != set(BUNDLE_ARTIFACTS):
        _reject("bundle_marker_invalid")
    for value in artifacts.values():
        if (
            not isinstance(value, dict)
            or set(value) != {"size", "sha256"}
            or type(value["size"]) is not int
            or value["size"] < 0
            or not isinstance(value["sha256"], str)
            or not _SHA256_REF.fullmatch(value["sha256"])
        ):
            _reject("bundle_marker_invalid")
    return marker


def _verify_artifact_hashes(
    generation_dir: Path,
    artifacts: dict[str, dict[str, Any]],
) -> None:
    for name in BUNDLE_ARTIFACTS:
        path = generation_dir / name
        try:
            source_stat = path.lstat()
        except FileNotFoundError:
            _reject("bundle_artifact_missing")
        except OSError:
            _reject("bundle_artifact_unreadable")
        if not S_ISREG(source_stat.st_mode):
            _reject("bundle_artifact_missing")
        try:
            resolved = path.resolve(strict=True)
        except OSError:
            _reject("bundle_artifact_unreadable")
        if not resolved.is_relative_to(generation_dir.resolve()):
            _reject("bundle_artifact_missing")
        if source_stat.st_size != artifacts[name]["size"]:
            _reject("bundle_checksum_mismatch")
        try:
            actual = _sha256(path)
        except OSError:
            _reject("bundle_artifact_unreadable")
        if actual != artifacts[name]["sha256"]:
            _reject("bundle_checksum_mismatch")


def verify_preview_generation(generation_dir: Path | str) -> dict[str, Any]:
    generation_dir = Path(generation_dir)
    if not generation_dir.is_dir():
        _reject("bundle_generation_missing")
    marker = _read_marker(generation_dir)
    _verify_artifact_hashes(generation_dir, marker["artifacts"])
    report = verify_preview_outputs(
        generation_dir,
        completion_marker=BUNDLE_MARKER_VERSION,
    )
    if report["parser_version"] != marker["parser_version"]:
        _reject("bundle_marker_invalid")
    return {
        "status": "verified",
        "artifact_kind": BUNDLE_ARTIFACT_KIND,
        "phase": BUNDLE_PHASE,
        "marker_version": BUNDLE_MARKER_VERSION,
        "generation": generation_dir.name,
        "parser_version": report["parser_version"],
        "counts": report["counts"],
    }


def verify_preview_bundle(bundle_root: Path | str) -> dict[str, Any]:
    bundle_root = Path(bundle_root)
    generations = bundle_root / "generations"
    if not bundle_root.is_dir() or not generations.is_dir():
        _reject("bundle_generation_missing")
    candidates = sorted(
        (path for path in generations.iterdir() if path.is_dir()),
        key=lambda path: path.name,
    )
    if not candidates:
        _reject("bundle_generation_missing")
    return verify_preview_generation(candidates[-1])
