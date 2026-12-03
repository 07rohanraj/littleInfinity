"""Create a redacted preview and optional private saved-post collections."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from littleinfinity.ingestion.adapters.instagram_json import preview_export  # noqa: E402
from littleinfinity.ingestion.adapters.instagram_outcome_sink import (  # noqa: E402
    DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
    DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    DEFAULT_MAX_SELECTED_ROWS,
    DiscardOutcomeSink,
    FileOutcomeSink,
    RowLimitExceeded,
)
from littleinfinity.ingestion.instagram_preview_bundle import (  # noqa: E402
    BUNDLE_ARTIFACTS,
    PreviewBundleError,
    validate_private_destination,
    write_preview_bundle,
)

PRIVATE_FILENAMES = BUNDLE_ARTIFACTS


def _validate_destination(destination: Path) -> Path:
    return validate_private_destination(destination)


def _write_private(
    destination: Path,
    payloads: dict[str, Any],
    *,
    staged: tuple[tuple[Path, Path], ...] = (),
    fail_after_stage: bool = False,
) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    pending = [(temporary, target) for temporary, target in staged]
    try:
        for filename, payload in payloads.items():
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=destination,
                prefix=".instagram-preview-", suffix=".tmp", delete=False,
            ) as stream:
                json.dump(payload, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            pending.append((Path(stream.name), destination / filename))
        if fail_after_stage:
            raise OSError("injected_stage_failure")
        for temporary, target in pending:
            os.replace(temporary, target)
    finally:
        for temporary, _ in pending:
            temporary.unlink(missing_ok=True)


def write_preview_outputs(
    export_root: Path,
    destination: Path,
    *,
    max_message_rows_per_part: int = DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
    max_selected_rows: int = DEFAULT_MAX_SELECTED_ROWS,
    max_media_refs_per_message: int = DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE,
    fail_after_stage: bool = False,
) -> dict[str, Any]:
    destination = _validate_destination(destination)
    destination.mkdir(parents=True, exist_ok=True)
    outcome_temp: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination,
            prefix=".instagram-preview-", suffix=".tmp", delete=False,
        ) as stream:
            outcome_temp = Path(stream.name)
            sink = FileOutcomeSink(
                stream,
                max_message_rows_per_part=max_message_rows_per_part,
                max_selected_rows=max_selected_rows,
            )
            (
                summary, overlap, saved_library, collection_rows, manifest,
                _, reconciliation,
            ) = preview_export(
                export_root,
                outcome_sink=sink,
                max_media_refs_per_message=max_media_refs_per_message,
            )
            sink.finish()
        _write_private(
            destination,
            {
                "preview.json": summary,
                "manifest.json": manifest,
                "reconciliation.json": reconciliation,
                "both_liked_saved.json": overlap,
                "saved_post_library.json": saved_library,
                "saved_collections.json": collection_rows,
            },
            staged=((outcome_temp, destination / "outcomes.jsonl"),),
            fail_after_stage=fail_after_stage,
        )
        outcome_temp = None
        return summary
    finally:
        if outcome_temp is not None:
            outcome_temp.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export_root", type=Path)
    parser.add_argument(
        "--private-output-dir", type=Path,
        help=(
            "Publish a versioned, checksum-marked preview generation under this "
            "private directory; keep this directory out of Git."
        ),
    )
    args = parser.parse_args()
    try:
        if args.private_output_dir:
            summary = write_preview_bundle(args.export_root, args.private_output_dir)
        else:
            (
                summary, _, _, _, _, _, _
            ) = preview_export(args.export_root, outcome_sink=DiscardOutcomeSink())
    except RowLimitExceeded as exc:
        print(
            json.dumps({"status": "error", "code": exc.code}),
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    except PreviewBundleError as exc:
        print(json.dumps({"status": "error", "code": exc.code}), file=sys.stderr)
        raise SystemExit(2) from None
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}), file=sys.stderr)
        raise SystemExit(2) from None
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
