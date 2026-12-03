from __future__ import annotations

import json
from collections import Counter
from typing import Any, TextIO

DEFAULT_MAX_MESSAGE_ROWS_PER_PART = 25_000
DEFAULT_MAX_SELECTED_ROWS = 250_000
DEFAULT_MAX_MEDIA_REFS_PER_MESSAGE = 1_000


class RowLimitExceeded(ValueError):
    code = "row_limit_reached"


class MediaReferenceLimitExceeded(RowLimitExceeded):
    code = "media_ref_limit_reached"


class OutcomeSink:
    def __init__(
        self,
        *,
        max_message_rows_per_part: int = DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
        max_selected_rows: int = DEFAULT_MAX_SELECTED_ROWS,
    ) -> None:
        self.max_message_rows_per_part = max_message_rows_per_part
        self.max_selected_rows = max_selected_rows
        self.warning_counts: Counter[str] = Counter()
        self.outcome_counts: Counter[str] = Counter()
        self.selected_rows = 0
        self.message_rows_by_part: Counter[str] = Counter()

    def record_message_row(self, relative_path: str) -> None:
        if self.message_rows_by_part[relative_path] >= self.max_message_rows_per_part:
            raise RowLimitExceeded()
        self.message_rows_by_part[relative_path] += 1

    def emit(self, record: dict[str, Any]) -> None:
        if self.selected_rows >= self.max_selected_rows:
            raise RowLimitExceeded()
        self._write(record)
        self.selected_rows += 1
        for warning in record["warnings"]:
            self.warning_counts[warning] += 1
        self.outcome_counts[record["outcome"]] += 1

    def counters(self) -> tuple[Counter[str], Counter[str]]:
        return Counter(self.warning_counts), Counter(self.outcome_counts)

    def finish(self) -> None:
        return None

    def _write(self, record: dict[str, Any]) -> None:
        return None


class ListOutcomeSink(OutcomeSink):
    def __init__(
        self,
        *,
        max_message_rows_per_part: int = DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
        max_selected_rows: int = DEFAULT_MAX_SELECTED_ROWS,
    ) -> None:
        super().__init__(
            max_message_rows_per_part=max_message_rows_per_part,
            max_selected_rows=max_selected_rows,
        )
        self.outcomes: list[dict[str, Any]] = []

    def _write(self, record: dict[str, Any]) -> None:
        self.outcomes.append(record)


class FileOutcomeSink(OutcomeSink):
    def __init__(
        self,
        stream: TextIO,
        *,
        max_message_rows_per_part: int = DEFAULT_MAX_MESSAGE_ROWS_PER_PART,
        max_selected_rows: int = DEFAULT_MAX_SELECTED_ROWS,
    ) -> None:
        super().__init__(
            max_message_rows_per_part=max_message_rows_per_part,
            max_selected_rows=max_selected_rows,
        )
        self._stream = stream

    def _write(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        self._stream.write(line + "\n")

    def finish(self) -> None:
        self._stream.flush()


class DiscardOutcomeSink(OutcomeSink):
    pass
