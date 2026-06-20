import os
import subprocess
import sys
from pathlib import Path


def main_handler(event, context):
    root = Path(__file__).resolve().parents[2]
    os.environ.setdefault("RADAR_DATA_DIR", "/tmp/opportunity-radar/data")
    os.environ.setdefault("RADAR_OUTBOX_DIR", "/tmp/opportunity-radar/collector")
    script = root / "scripts" / "opportunity_radar.py"
    config = root / "config" / "sources.example.json"
    cmd = [
        sys.executable,
        str(script),
        "--config",
        str(config),
        "--limit",
        os.environ.get("RADAR_LIMIT", "30"),
    ]
    result = subprocess.run(cmd, cwd=str(root), text=True, capture_output=True, timeout=540)
    if result.returncode != 0:
        raise RuntimeError(
            "opportunity radar failed\n"
            f"STDOUT:\n{result.stdout}\n"
            f"STDERR:\n{result.stderr}"
        )
    return {
        "ok": True,
        "stdout": result.stdout[-3000:],
        "stderr": result.stderr[-3000:],
    }
