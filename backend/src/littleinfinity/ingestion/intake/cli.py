"""Local document-capture preview/import; DB URL comes from LI_DATABASE_URL."""
import argparse
import json
from pathlib import Path

from littleinfinity.ingestion.pipeline.capture_documents import process_capture
from littleinfinity.storage.database import get_engine


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture',type=Path)
    parser.add_argument('--import-snapshot',help='Exact preview digest; omitted means preview only')
    parser.add_argument('--account-key',default='')
    parser.add_argument('--policy-version',default='')
    parser.add_argument('--background',action='store_true',help='Enqueue a configured capture alias for the opt-in worker')
    args=parser.parse_args(argv)
    if args.import_snapshot and (not args.account_key or not args.policy_version):
        parser.error('import requires --account-key and --policy-version')
    if args.background and not args.import_snapshot:parser.error('background import requires --import-snapshot')
    try:
        if args.background:
            from littleinfinity.jobs.handlers.document_import import enqueue_import
            result=enqueue_import(get_engine(),args.capture,account_key=args.account_key,
                policy_version=args.policy_version,expected_snapshot=args.import_snapshot)
        else:
            result=process_capture(args.capture,engine=get_engine() if args.import_snapshot else None,
                account_key=args.account_key,policy_version=args.policy_version,expected_snapshot=args.import_snapshot)
    except Exception:
        print(json.dumps({'status':'failed','code':'capture_operation_failed'}))
        return 1
    print(json.dumps(result))
    return 0


if __name__=='__main__':raise SystemExit(main())
