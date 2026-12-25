"""Compare two synthetic canonical bundles without exposing private content."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.domain.records import Bundle

MAX_REPORTED_IDS = 100


def _load(path: Path) -> Bundle:
    return Bundle.from_dict(json.loads(path.read_text(encoding="utf-8")))


def _ids(bundle: Bundle, attribute: str) -> list[str]:
    values = sorted(item.evidence_id if attribute == "evidence" else item.record_id
                    for item in (bundle.evidence if attribute == "evidence" else bundle.records))
    return values[:MAX_REPORTED_IDS]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("left", type=Path)
    parser.add_argument("right", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        left, right = _load(args.left), _load(args.right)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(json.dumps({"valid": False, "error": str(error)}, ensure_ascii=False))
        return 2
    left_summary, right_summary = left.summary(), right.summary()
    left_evidence, right_evidence = set(_ids(left, "evidence")), set(_ids(right, "evidence"))
    left_records, right_records = set(_ids(left, "records")), set(_ids(right, "records"))
    print(json.dumps({
        "valid": True,
        "left": {"schema_version": left.schema_version, "summary": left_summary},
        "right": {"schema_version": right.schema_version, "summary": right_summary},
        "summary_delta": {key: right_summary[key] - left_summary[key] for key in left_summary},
        "left_only_evidence_ids": sorted(left_evidence - right_evidence),
        "right_only_evidence_ids": sorted(right_evidence - left_evidence),
        "left_only_record_ids": sorted(left_records - right_records),
        "right_only_record_ids": sorted(right_records - left_records),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
