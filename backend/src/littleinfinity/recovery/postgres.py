"""Consistent PostgreSQL backups and fail-closed restore to fresh local targets.

Run only against owner-controlled databases and trusted locally produced dumps.
Backups contain personal data. Encryption/independent storage is supplied by the
operator; these primitives do not claim a complete encrypted recovery policy.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url


class RecoveryError(RuntimeError):
    pass


def _env(url: str) -> dict[str,str]:
    parsed=make_url(url)
    if parsed.get_backend_name() != "postgresql" or not parsed.database:
        raise RecoveryError("postgresql_required")
    # Remove ambient client configuration to avoid restoring to the wrong target.
    env={k:v for k,v in os.environ.items() if not k.startswith("PG")}
    env.update(PGHOST=parsed.host or "localhost",PGPORT=str(parsed.port or 5432),
               PGDATABASE=parsed.database,PGUSER=parsed.username or "",PGCONNECT_TIMEOUT="10")
    if parsed.password is not None:env["PGPASSWORD"]=parsed.password
    for key, value in parsed.query.items():
        if key not in {"sslmode","sslrootcert","sslcert","sslkey"} or not isinstance(value,str):
            raise RecoveryError("unsupported_connection_option")
        env["PG"+key.upper()]=value
    return env


def _tool(bin_dir: Path | None, name: str) -> str:
    path=str(bin_dir/(name+(".exe" if os.name=="nt" else ""))) if bin_dir else shutil.which(name)
    if not path or not Path(path).is_file():raise RecoveryError("postgres_client_missing")
    return path


def _run(command: list[str], url: str) -> None:
    try:
        result=subprocess.run(command,env=_env(url),stdin=subprocess.DEVNULL,capture_output=True,timeout=1800)
    except (OSError,subprocess.TimeoutExpired):raise RecoveryError("postgres_client_failed") from None
    if result.returncode:raise RecoveryError("postgres_client_failed")


def _digest(path: Path) -> str:
    with path.open("rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()


def backup(url: str, destination: Path, *, bin_dir: Path | None=None) -> dict:
    _env(url)
    destination=destination.resolve()
    repo=Path(__file__).resolve().parents[4]
    if destination.is_relative_to(repo):raise RecoveryError("backup_inside_repository")
    if destination.exists():raise RecoveryError("backup_destination_exists")
    destination.mkdir(parents=True,exist_ok=False)
    dump=destination/"vault.dump.partial"
    engine=create_engine(url,isolation_level="REPEATABLE READ",hide_parameters=True)
    try:
        with engine.connect() as conn,conn.begin():
            snapshot=conn.scalar(text("SELECT pg_export_snapshot()"))
            versions=conn.execute(text("SELECT version_num FROM alembic_version ORDER BY version_num")).scalars().all()
            tables=inspect(conn).get_table_names(schema="public")
            counts={name:conn.scalar(text('SELECT count(*) FROM '+conn.dialect.identifier_preparer.quote(name))) for name in tables}
            _run([_tool(bin_dir,"pg_dump"),"--format=custom","--no-owner","--no-acl","--snapshot="+snapshot,"--file",str(dump)],url)
        with dump.open("rb+") as stream:stream.flush();os.fsync(stream.fileno())
        manifest={"format":"li-postgres-backup-v1","created_at":datetime.now(timezone.utc).isoformat(),
                  "schema_versions":versions,"table_counts":counts,"dump_sha256":_digest(dump),"dump_bytes":dump.stat().st_size,
                  "contains_personal_data":True,"encrypted":False,"restore_state":"quarantined"}
        dump.rename(destination/"vault.dump")
        with (destination/"manifest.json").open("x",encoding="utf-8") as stream:
            json.dump(manifest,stream,ensure_ascii=False,indent=2);stream.flush();os.fsync(stream.fileno())
        return manifest
    except RecoveryError:raise
    except Exception:raise RecoveryError("backup_failed") from None
    finally:engine.dispose()


def restore(source: Path, target_url: str, *, trusted_local_backup: bool=False, bin_dir: Path | None=None) -> dict:
    if not trusted_local_backup:raise RecoveryError("trusted_backup_required")
    parsed=make_url(target_url)
    if parsed.host not in {"localhost","127.0.0.1","::1"} or not re.fullmatch(r"li_restore_[a-z0-9_]+",parsed.database or ""):
        raise RecoveryError("fresh_local_restore_target_required")
    _env(target_url)
    source=source.resolve(strict=True)
    try:
        manifest=json.loads((source/"manifest.json").read_text(encoding="utf-8"))
        dump=source/"vault.dump"
        if dump.is_symlink() or manifest["format"]!="li-postgres-backup-v1" or dump.stat().st_size!=manifest['dump_bytes'] or _digest(dump)!=manifest['dump_sha256']:
            raise RecoveryError("backup_verification_failed")
    except (OSError,ValueError,KeyError,TypeError):raise RecoveryError("backup_verification_failed") from None
    engine=create_engine(target_url,hide_parameters=True)
    try:
        with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
            if inspect(conn).get_table_names(schema="public"):raise RecoveryError("restore_target_not_empty")
            name=conn.dialect.identifier_preparer.quote(parsed.database)
            # Database-level setting survives the dump and is visible to all new
            # app/worker connections. Never automatically remove quarantine.
            conn.execute(text(f"ALTER DATABASE {name} SET li.recovery_quarantined = '1'"))
        _run([_tool(bin_dir,"pg_restore"),"--no-owner","--no-acl","--exit-on-error","--single-transaction","--dbname",parsed.database,str(dump)],target_url)
        engine.dispose()
        with engine.connect() as conn:
            versions=conn.execute(text("SELECT version_num FROM alembic_version ORDER BY version_num")).scalars().all()
            counts={name:conn.scalar(text('SELECT count(*) FROM '+conn.dialect.identifier_preparer.quote(name))) for name in manifest['table_counts']}
            if versions!=manifest['schema_versions'] or counts!=manifest['table_counts']:
                raise RecoveryError("restore_reconciliation_failed")
        return {"state":"quarantined","schema_versions":versions,"table_counts":counts}
    except RecoveryError:raise
    except Exception:raise RecoveryError("restore_failed") from None
    finally:engine.dispose()
