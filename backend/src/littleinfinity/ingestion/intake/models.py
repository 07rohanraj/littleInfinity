"""Intake helpers (skeleton).

Future: bounded ZIP/folder staging, structural manifest, adapter registry dispatch.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


IntakeKind = Literal["zip", "folder"]


@dataclass(frozen=True)
class IntakeRequest:
    kind: IntakeKind
    source_label: str | None = None
