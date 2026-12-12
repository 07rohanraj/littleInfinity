from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def test_health_ping_not_registered_in_fresh_process() -> None:
    root = Path(__file__).resolve().parents[2]
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root / "backend" / "src")
    env.pop("LI_ENABLE_HEALTH_PING_HANDLER", None)
    code = (
        "from littleinfinity.jobs import registry; "
        "print('jobs.health_ping' in registry.registered_job_types()); "
        "print(registry.get_handler('jobs.health_ping') is None)"
    )
    proc = subprocess.run([sys.executable, "-c", code], cwd=root, env=env, capture_output=True, text=True, check=True)
    lines = [l.strip() for l in proc.stdout.splitlines() if l.strip()]
    assert lines[-2:] == ["False", "True"]
