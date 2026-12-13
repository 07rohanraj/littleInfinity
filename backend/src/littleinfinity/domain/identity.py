"""Pure identity keys and alias normalization; similarity never establishes identity."""
from __future__ import annotations

import json
import unicodedata
from uuid import NAMESPACE_URL, uuid5


ENTITY_KINDS = frozenset({"person", "organization", "project", "document", "topic"})
RESOLUTION_STATES = frozenset({"proposed", "accepted", "rejected", "retracted"})


def validate_text(value: str, *, limit: int, code: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\x00" in value:
        raise ValueError(code)
    return value


def source_entity_id(account_id: str, kind: str, key_scheme: str, source_key: str) -> str:
    validate_text(account_id, limit=36, code="identity_invalid_account")
    if kind not in ENTITY_KINDS:
        raise ValueError("identity_invalid_kind")
    validate_text(key_scheme, limit=64, code="identity_invalid_key_scheme")
    validate_text(source_key, limit=1024, code="identity_invalid_source_key")
    return str(uuid5(NAMESPACE_URL, "littleinfinity-entity:" + json.dumps(
        [account_id, kind, key_scheme, source_key], ensure_ascii=False, separators=(",", ":"))))


def normalize_alias(value: str) -> str:
    validate_text(value, limit=512, code="identity_invalid_alias")
    normalized = " ".join(unicodedata.normalize("NFKC", value).casefold().split())
    return validate_text(normalized, limit=512, code="identity_invalid_alias")


def resolution_id(left_id: str, right_id: str) -> str:
    if left_id == right_id:
        raise ValueError("identity_self_resolution")
    return str(uuid5(NAMESPACE_URL, "littleinfinity-same-entity:" + json.dumps(sorted([left_id, right_id]))))
