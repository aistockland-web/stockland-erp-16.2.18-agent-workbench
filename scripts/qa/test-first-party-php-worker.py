#!/usr/bin/env python3
"""Static/CLI validation for the first-party PHP worker entry point."""
from __future__ import annotations

import subprocess
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "integration/stockland-agent-bridge/cli/stockland-erp-worker.php"

if not SCRIPT.is_file():
    raise SystemExit("First-party PHP CLI worker entry point is missing.")

source = SCRIPT.read_text(encoding="utf-8")
required = (
    "PHP_SAPI",
    "STOCKLAND_WP_PATH",
    "wp-load.php",
    "Stockland_Server_Automation::cli_worker",
    "--idle-sleep",
    "--max-runtime",
    "--max-ticks",
)
for marker in required:
    if marker not in source:
        raise SystemExit("Worker entry point is missing: " + marker)
if "WP_CLI::" in source or "wp stockland-automation-worker" in source:
    raise SystemExit("First-party PHP worker must not require a WP-CLI package.")
if "stockland-automation-worker" in source:
    raise SystemExit("The direct PHP worker script must not invoke a WP-CLI command.")

php = shutil.which("php")
if php:
    lint = subprocess.run([php, "-l", str(SCRIPT)], text=True, capture_output=True)
    if lint.returncode:
        raise SystemExit("Worker PHP syntax check failed:\n" + lint.stdout + lint.stderr)

    invalid = subprocess.run(
        [php, str(SCRIPT), "--unknown-option=1"],
        text=True,
        capture_output=True,
    )
    if invalid.returncode != 2 or "Unknown worker argument" not in invalid.stderr:
        raise SystemExit("Worker must reject unsupported CLI arguments before bootstrapping WordPress.")

    invalid_value = subprocess.run(
        [php, str(SCRIPT), "--idle-sleep=999"],
        text=True,
        capture_output=True,
    )
    if invalid_value.returncode != 2 or "Invalid worker argument" not in invalid_value.stderr:
        raise SystemExit("Worker must reject values outside its configured bounds before bootstrapping WordPress.")

print("FIRST-PARTY PHP WORKER ENTRY CONTRACT PASS")
