from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any

from .validation import (
    reject_unknown_fields,
    require_mapping,
    require_present,
    require_string,
)

_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME_MARKER = "T"


class TimePrecision(str, Enum):
    DAY = "day"
    SECOND = "second"
    MILLISECOND = "millisecond"
    UNKNOWN = "unknown"


class TimezoneStatus(str, Enum):
    DATE_ONLY = "date_only"
    UNKNOWN = "unknown"
    EXPLICIT_OFFSET = "explicit_offset"
    ABSENT = "absent"


def _validate_fractional_precision(
    parsed: datetime, precision: TimePrecision, *, field: str
) -> None:
    if precision is TimePrecision.SECOND and parsed.microsecond != 0:
        raise ValueError(
            f"{field}.value has fractional seconds but precision is 'second'"
        )
    if precision is TimePrecision.MILLISECOND and parsed.microsecond % 1000 != 0:
        raise ValueError(
            f"{field}.value has sub-millisecond precision; use 'millisecond' "
            "only for exact millisecond values"
        )


@dataclass(frozen=True)
class TemporalValue:
    value: str | None
    precision: TimePrecision
    timezone_status: TimezoneStatus
    original: str | None

    @classmethod
    def from_dict(cls, raw: Any, *, field: str) -> "TemporalValue":
        source = require_mapping(raw, field=field)
        reject_unknown_fields(
            source,
            {"value", "precision", "timezone_status", "original"},
            field=field,
        )

        precision_raw = require_string(
            require_present(source, "precision", field=field),
            field=f"{field}.precision",
        )
        status_raw = require_string(
            require_present(source, "timezone_status", field=field),
            field=f"{field}.timezone_status",
        )
        try:
            precision = TimePrecision(precision_raw)
        except ValueError as exc:
            raise ValueError(
                f"{field}.precision must be one of "
                f"{[item.value for item in TimePrecision]}; got {precision_raw!r}"
            ) from exc
        try:
            status = TimezoneStatus(status_raw)
        except ValueError as exc:
            raise ValueError(
                f"{field}.timezone_status must be one of "
                f"{[item.value for item in TimezoneStatus]}; got {status_raw!r}"
            ) from exc

        value_raw = require_present(source, "value", field=field)
        original_raw = require_present(source, "original", field=field)

        if value_raw is None:
            if precision is not TimePrecision.UNKNOWN or status is not TimezoneStatus.ABSENT:
                raise ValueError(
                    f"{field}: a null value requires precision 'unknown' "
                    "and timezone_status 'absent'"
                )
            if original_raw is not None:
                raise ValueError(f"{field}.original must be null when value is null")
            return cls(None, precision, status, None)

        value = require_string(value_raw, field=f"{field}.value")
        original = None
        if original_raw is not None:
            original = require_string(
                original_raw,
                field=f"{field}.original",
                allow_empty=True,
            )

        if precision is TimePrecision.DAY:
            if status is not TimezoneStatus.DATE_ONLY:
                raise ValueError(
                    f"{field}: precision 'day' requires timezone_status 'date_only'"
                )
            if not _DATE_RE.fullmatch(value):
                raise ValueError(f"{field}.value must be a date in YYYY-MM-DD form")
            try:
                date.fromisoformat(value)
            except ValueError as exc:
                raise ValueError(f"{field}.value is not a valid date: {value!r}") from exc
            if original is not None and original != value:
                raise ValueError(f"{field}.original must equal value for a date-only time")
            return cls(value, precision, status, value)

        if _TIME_MARKER not in value:
            raise ValueError(f"{field}.value must include a time component after 'T'")

        if precision in (
            TimePrecision.SECOND,
            TimePrecision.MILLISECOND,
        ) and status is TimezoneStatus.UNKNOWN:
            try:
                parsed = datetime.fromisoformat(value)
            except ValueError as exc:
                raise ValueError(f"{field}.value is not a valid timestamp: {value!r}") from exc
            if parsed.tzinfo is not None:
                raise ValueError(
                    f"{field}.value with timezone_status 'unknown' must not contain an offset"
                )
            _validate_fractional_precision(parsed, precision, field=field)
            if original is not None and original != value:
                raise ValueError(
                    f"{field}.original must equal value when timezone_status is 'unknown'"
                )
            return cls(value, precision, status, value)

        if precision in (
            TimePrecision.SECOND,
            TimePrecision.MILLISECOND,
        ) and status is TimezoneStatus.EXPLICIT_OFFSET:
            parse_text = value[:-1] + "+00:00" if value.endswith("Z") else value
            try:
                parsed = datetime.fromisoformat(parse_text)
            except ValueError as exc:
                raise ValueError(f"{field}.value is not a valid timestamp: {value!r}") from exc
            if parsed.tzinfo is None or parsed.utcoffset() is None:
                raise ValueError(
                    f"{field}.value with timezone_status 'explicit_offset' must contain an offset"
                )
            _validate_fractional_precision(parsed, precision, field=field)
            timespec = (
                "milliseconds"
                if precision is TimePrecision.MILLISECOND
                else "seconds"
            )
            return cls(
                parsed.isoformat(timespec=timespec),
                precision,
                status,
                original or value,
            )

        raise ValueError(
            f"{field}: unsupported precision/timezone_status pair "
            f"({precision.value!r}, {status.value!r})"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "value": self.value,
            "precision": self.precision.value,
            "timezone_status": self.timezone_status.value,
            "original": self.original,
        }
