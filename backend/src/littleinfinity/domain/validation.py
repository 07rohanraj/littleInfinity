from __future__ import annotations

import re
from typing import Any, Mapping

ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_.-]{1,127}$")


def require_mapping(value: Any, *, field: str) -> Mapping[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be a JSON object")
    return value


def require_list(value: Any, *, field: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a JSON array")
    return value


def require_present(raw: Mapping[str, Any], key: str, *, field: str) -> Any:
    if key not in raw:
        raise ValueError(f"{field}.{key} is required")
    return raw[key]


def reject_unknown_fields(raw: Mapping[str, Any], allowed: set[str], *, field: str) -> None:
    unknown = sorted(set(raw) - allowed)
    if unknown:
        raise ValueError(
            f"{field} has unknown field(s): {', '.join(unknown)}. "
            f"Allowed fields: {', '.join(sorted(allowed))}"
        )


def require_string(value: Any, *, field: str, allow_empty: bool = False) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    if not allow_empty and not value.strip():
        raise ValueError(f"{field} must not be empty")
    return value


def require_id(value: Any, *, field: str) -> str:
    text = require_string(value, field=field)
    if not ID_RE.fullmatch(text):
        raise ValueError(f"{field} must be a stable identifier matching {ID_RE.pattern}")
    return text


def require_bool(value: Any, *, field: str) -> bool:
    if not isinstance(value, bool):
        raise ValueError(f"{field} must be a boolean")
    return value


def require_int(value: Any, *, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} must be an integer")
    return value


def require_string_map(value: Any, *, field: str) -> dict[str, str]:
    raw = require_mapping(value, field=field)
    result: dict[str, str] = {}
    for key, item in raw.items():
        name = require_string(key, field=f"{field} key")
        result[name] = require_string(item, field=f"{field}.{name}", allow_empty=True)
    return result
