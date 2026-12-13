"""Local owner maintenance commands; no model/network client or archive deletion."""
import argparse
import json
import os
from pathlib import Path

from littleinfinity.recovery.portable import export_account
from littleinfinity.retrieval.chunks import rebuild_chunks
from littleinfinity.storage.database import db_session


def write_portable_directory(session, account_id: str, destination: Path) -> dict:
    destination = destination.resolve()
    repository = Path(__file__).resolve().parents[4]
    if destination.is_relative_to(repository):
        raise ValueError("portable_export_inside_repository")
    destination.mkdir(parents=True, exist_ok=False)
    partial = destination / "evidence.jsonl.partial"
    # A new private directory avoids replacing an existing owner's export.
    with partial.open("x", encoding="utf-8", newline="\n") as output:
        manifest = export_account(session, account_id, output)
        os.fsync(output.fileno())
    return manifest


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    chunks = commands.add_parser("rebuild-chunks", help="Rebuild one bounded page of lexical chunks")
    chunks.add_argument("--account-id", required=True)
    chunks.add_argument("--after-id", default="")
    chunks.add_argument("--limit", type=int, default=50)
    knowledge = commands.add_parser('rebuild-knowledge',help='Rebuild one bounded page of typed statement indexes')
    knowledge.add_argument('--account-id',required=True)
    knowledge.add_argument('--after-id',default='')
    knowledge.add_argument('--limit',type=int,default=50)
    portable = commands.add_parser("export", help="Export a private portable projection, not a full backup")
    portable.add_argument("--account-id", required=True)
    portable.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        with db_session() as session:
            if args.operation == "rebuild-chunks":
                result = rebuild_chunks(session, args.account_id, after_id=args.after_id, limit=args.limit)
            elif args.operation == 'rebuild-knowledge':
                from littleinfinity.intelligence.statements import rebuild_statement_index
                result = rebuild_statement_index(session,args.account_id,after_id=args.after_id,limit=args.limit)
            else:
                result = write_portable_directory(session, args.account_id, args.output_directory)
            session.commit()
        if args.operation == "export":
            directory = args.output_directory.resolve()
            (directory / "evidence.jsonl.partial").rename(directory / "evidence.jsonl")
    except Exception:
        print(json.dumps({"error": "maintenance_failed"}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
