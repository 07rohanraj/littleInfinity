from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "preview_notion_csv.py"


def run(path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "backend" / "src")}
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(path), *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_preview_reports_rows_and_identities(tmp_path: Path) -> None:
    path = tmp_path / "table.csv"
    path.write_text("Name\nA\nA\nB\n", encoding="utf-8")
    result = run(path, "--limit", "2")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["valid"] is True
    assert data["row_count"] == 3 and data["duplicate_row_count"] == 1
    assert data["linked_row_count"] == 0
    assert len(data["rows"]) == 2 and data["truncated"] is True
    assert data["rows"][0]["fingerprint"] == data["rows"][1]["fingerprint"]
    assert data["rows"][0]["candidate_id"] != data["rows"][1]["candidate_id"]


def test_preview_fails_closed_on_invalid_input(tmp_path: Path) -> None:
    path = tmp_path / "table.csv"
    path.write_text("ID,Title\nnot-an-id,x\n", encoding="utf-8")
    result = run(path)
    assert result.returncode == 2
    assert json.loads(result.stdout)["valid"] is False
