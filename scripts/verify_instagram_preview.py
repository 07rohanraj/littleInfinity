"""Verify a read-only Instagram preview directory or versioned bundle."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend" / "src"))

from littleinfinity.ingestion.instagram_preview_bundle import (  # noqa: E402
    BUNDLE_ARTIFACT_KIND,
    verify_preview_bundle,
)
from littleinfinity.ingestion.instagram_preview_verifier import (  # noqa: E402
    ARTIFACT_KIND,
    PreviewVerificationError,
    verify_preview_outputs,
)


def _is_bundle(path: Path) -> bool:
    return (path / "generations").is_dir()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("preview_output_dir", type=Path)
    args = parser.parse_args()
    artifact_kind = (
        BUNDLE_ARTIFACT_KIND
        if _is_bundle(args.preview_output_dir)
        else ARTIFACT_KIND
    )
    try:
        if artifact_kind == BUNDLE_ARTIFACT_KIND:
            report = verify_preview_bundle(args.preview_output_dir)
        else:
            report = verify_preview_outputs(args.preview_output_dir)
    except PreviewVerificationError as exc:
        print(
            json.dumps(
                {
                    "status": "rejected",
                    "artifact_kind": artifact_kind,
                    "code": exc.code,
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    except Exception:
        print(
            json.dumps(
                {
                    "status": "rejected",
                    "artifact_kind": artifact_kind,
                    "code": "verification_failed",
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
