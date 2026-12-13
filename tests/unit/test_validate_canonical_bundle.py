from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "validate_canonical_bundle.py"


def run(path: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "backend" / "src")}
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(path)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_valid_v3_bundle_prints_summary() -> None:
    result = run(ROOT / "contracts" / "examples" / "canonical_bundle_v3.json")
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["valid"] is True and data["schema_version"] == 3
    assert data["summary"]["document_count"] == 1
    assert data["summary"]["table_row_count"] == 2
    assert data["summary"]["measurement_count"] == 2


def test_invalid_bundle_fails_closed(tmp_path: Path) -> None:
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps({"schema_version": 3, "evidence": [], "records": []}), encoding="utf-8")
    result = run(path)
    assert result.returncode == 2
    data = json.loads(result.stdout)
    assert data["valid"] is False
    assert "evidence" in data["error"]
