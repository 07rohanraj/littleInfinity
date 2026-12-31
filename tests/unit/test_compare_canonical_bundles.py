from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "compare_canonical_bundles.py"


def run(left: Path, right: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "backend" / "src")}
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(left), str(right)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def test_bundle_diff_reports_summary_and_identity_sets() -> None:
    result = run(
        ROOT / "contracts" / "examples" / "canonical_bundle_v3.json",
        ROOT / "contracts" / "examples" / "canonical_record_v2.json",
    )
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data["valid"] is True
    assert data["left"]["schema_version"] == 3 and data["right"]["schema_version"] == 2
    assert data["summary_delta"]["document_count"] == -1
    assert "rec_v3_document_001" in data["left_only_record_ids"]
    assert "rec_v3_document_001" not in data["right_only_record_ids"]


def test_bundle_diff_fails_closed_on_invalid_input(tmp_path: Path) -> None:
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{}", encoding="utf-8")
    result = run(invalid, ROOT / "contracts" / "examples" / "canonical_bundle_v3.json")
    assert result.returncode == 2
    assert json.loads(result.stdout)["valid"] is False
