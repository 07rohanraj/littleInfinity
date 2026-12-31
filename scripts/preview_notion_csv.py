"""Preview a synthetic Notion-style CSV with redacted row identities."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.ingestion.adapters.notion_csv import (
    candidate_row_identity,
    parse_notion_csv,
    row_fingerprints,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--selector", default=None)
    parser.add_argument("--limit", type=int, default=50)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if not 1 <= args.limit <= 1000:
        print(json.dumps({"valid": False, "error": "invalid_limit"}))
        return 2
    try:
        table = parse_notion_csv(args.csv.read_bytes(), args.selector or args.csv.name)
        fingerprints = row_fingerprints(table)
    except (OSError, ValueError) as error:
        print(json.dumps({"valid": False, "error": str(error)}, ensure_ascii=False))
        return 2
    rows = []
    for row, (fingerprint, occurrence) in zip(table.rows, fingerprints, strict=True):
        rows.append({
            "row_number": row.row_number,
            "candidate_id": candidate_row_identity(table, row, occurrence=occurrence),
            "fingerprint": fingerprint,
            "occurrence": occurrence,
            "explicit_page_id": row.page_id is not None,
        })
    linked = sum(item["explicit_page_id"] for item in rows)
    duplicates = sum(item["occurrence"] > 0 for item in rows)
    print(json.dumps({
        "valid": True,
        "selector": table.selector,
        "table_title": table.title,
        "headers": list(table.headers),
        "row_count": len(rows),
        "linked_row_count": linked,
        "unlinked_row_count": len(rows) - linked,
        "duplicate_row_count": duplicates,
        "rows": rows[:args.limit],
        "truncated": len(rows) > args.limit,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
