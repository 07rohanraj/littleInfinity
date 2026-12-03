"""Developer prototype: synthetic exact search and timeline demo."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date as date_type
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from littleinfinity.domain.records import AuthorRole, Bundle
from littleinfinity.retrieval import project_timeline, search_exact

FIXTURE_PATH = ROOT / "tests" / "fixtures" / "synthetic" / "minimal_bundle.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Preview synthetic exact search and timeline results as JSON."
    )
    parser.add_argument("query", nargs="?", default="watercolor", help="exact phrase to search")
    parser.add_argument("--source", help="filter by source_id")
    parser.add_argument("--date", help="filter by declared local date (YYYY-MM-DD)")
    parser.add_argument(
        "--author",
        choices=[role.value for role in AuthorRole],
        help="filter by author role",
    )
    return parser


def load_bundle() -> Bundle:
    if not FIXTURE_PATH.is_file():
        raise FileNotFoundError(f"synthetic fixture is missing: {FIXTURE_PATH}")
    raw = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return Bundle.from_dict(raw)


def build_result(args: argparse.Namespace, bundle: Bundle) -> dict[str, Any]:
    known_sources = sorted({item.source_id for item in bundle.evidence})
    if args.source is not None and args.source not in known_sources:
        raise ValueError(f"unknown source_id {args.source!r}; expected one of {known_sources}")
    if args.date is not None:
        try:
            date_type.fromisoformat(args.date)
        except ValueError as exc:
            raise ValueError(f"invalid date {args.date!r}; expected YYYY-MM-DD") from exc
    hits = search_exact(
        bundle,
        args.query,
        source_id=args.source,
        author_role=args.author,
        date=args.date,
    )
    groups = project_timeline(
        bundle,
        source_id=args.source,
        author_role=args.author,
    )
    return {
        "synthetic_demo": True,
        "semantic_search": "unavailable",
        "query": args.query,
        "filters": {
            "source_id": args.source,
            "date": args.date,
            "author_role": args.author,
        },
        "search_hits": [hit.to_dict() for hit in hits],
        "timeline_groups": [group.to_dict() for group in groups],
    }


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        bundle = load_bundle()
        result = build_result(args, bundle)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
