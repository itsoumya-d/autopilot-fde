"""The README's console walkthrough must run end to end and report what it read."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_console_walkthrough_runs_to_completion():
    env = {**os.environ, "PYTHONPATH": str(ROOT)}
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "test_pipeline_v2.py")],
        cwd=ROOT, env=env, capture_output=True, text=True, timeout=120,
    )
    assert result.returncode == 0, result.stderr[-2000:]
    assert "158 messages across 7 departments" in result.stdout
    assert "Step 7" in result.stdout
    assert "Walkthrough complete" in result.stdout
