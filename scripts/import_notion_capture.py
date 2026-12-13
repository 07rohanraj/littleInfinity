"""Local-only preview/import entry point. Supply DB URL through LI_DATABASE_URL."""
import argparse
import json
from pathlib import Path

from littleinfinity.ingestion.pipeline.notion_capture import process_capture
from littleinfinity.storage.database import get_engine


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--import-snapshot", help="Exact digest from the preceding preview; omitted means preview only")
    parser.add_argument("--account-key", default="")
    parser.add_argument("--policy-version", default="")
    parser.add_argument("--background",action="store_true",help="Enqueue a configured capture alias for the opt-in worker")
    args = parser.parse_args()
    try:
        if args.import_snapshot and (not args.account_key or not args.policy_version):
            parser.error("import requires --account-key and --policy-version")
        if args.background:
            if not args.import_snapshot:parser.error("background import requires --import-snapshot")
            from littleinfinity.jobs.handlers.document_import import enqueue_import
            result=enqueue_import(get_engine(),args.capture,account_key=args.account_key,
                                  policy_version=args.policy_version,expected_snapshot=args.import_snapshot)
        else:
            result = process_capture(args.capture, engine=get_engine() if args.import_snapshot else None,
                account_key=args.account_key, policy_version=args.policy_version, expected_snapshot=args.import_snapshot)
    except Exception:
        # DB/SQLite errors can embed bound values; do not print exception messages.
        print(json.dumps({"status": "failed", "code": "capture_operation_failed"}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
