#!/usr/bin/env python3
"""Exercise the pinned installer verifier without altering the repository source ZIP."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "config/source-package.json").read_text(encoding="utf-8"))
SOURCE = ROOT / CONFIG["repository_path"]
EXPECTED = CONFIG["expected_sha256"]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("FAIL: " + message)
    print("PASS: " + message)


def main() -> int:
    digest = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    require(digest == EXPECTED, "committed Stockland 16.2.18 installer matches its SHA-256 pin")
    require(SOURCE.stat().st_size == CONFIG["recorded_size_bytes"], "committed installer matches the recorded byte size")
    require(CONFIG.get("repository_snapshot_role") == "active_pinned_installer_input", "repository ZIP is the active integrated-build input")
    require(CONFIG.get("immutable_source") is True, "source installer remains immutable")
    require(CONFIG.get("expected_sha256") == "22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6", "the main-branch 22b63464 source package provenance is preserved")
    require(CONFIG.get("owner_protected_reference", {}).get("inner_installer_sha256") == "54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601", "Owner protected reference remains separately pinned")

    with tempfile.TemporaryDirectory(prefix="stockland-pinned-source-") as temp:
        temp_path = Path(temp)
        env_file = temp_path / "github-env.txt"
        output_file = temp_path / "github-output.txt"
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts/build/verify-pinned-source.py"),
                "--output-dir",
                str(temp_path / "materialized"),
                "--github-env",
                str(env_file),
                "--github-output",
                str(output_file),
            ],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=False,
            timeout=90,
        )
        if result.returncode:
            raise SystemExit("FAIL: source verifier returned " + str(result.returncode) + "\n" + result.stdout + result.stderr)
        result_json = json.loads(result.stdout)
        require(result_json["status"] == "PINNED_SOURCE_VERIFIED", "verifier confirms the exact repository ZIP and embedded provenance")
        copy = temp_path / "materialized" / SOURCE.name
        require(hashlib.sha256(copy.read_bytes()).hexdigest() == EXPECTED, "materialized build input is byte-identical to the committed installer")
        env = dict(line.split("=", 1) for line in env_file.read_text(encoding="utf-8").splitlines())
        output = dict(line.split("=", 1) for line in output_file.read_text(encoding="utf-8").splitlines())
        require(env["BASE_INSTALLER_SHA"] == EXPECTED, "GitHub Actions receives the pinned installer digest")
        require(env["BASE_SOURCE_COMMIT"] == output["source_commit"], "CI fixture checkout and build receipt use embedded source commit")
        require(env["BASE_SOURCE_BUILD_ID"] == CONFIG["source_build_id"], "CI preserves the deterministic repository package build ID")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
