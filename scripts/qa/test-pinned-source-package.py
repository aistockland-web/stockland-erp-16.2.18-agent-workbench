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
    overlay = CONFIG.get("erp_source_overlay", {})
    require(overlay.get("repository") == "aistockland-web/Erp-version-16.1.89", "selected ERP improvements are sourced from the canonical ERP repository")
    require(overlay.get("baseline_commit") == "471bfc55a4100b2b3fe330de305c50e3f3941515", "selected ERP overlay is based on the installer-embedded source commit")
    require(overlay.get("commit") == "9f945a0fe5f38bb4dd135e5ea18d46ecdba524a0", "selected ERP improvements are pinned to the reviewed immutable 16-commit source revision")
    require(len(overlay.get("files", [])) == 14, "selected ERP overlay contains the explicit 14-file application source allow-list")
    require(overlay.get("e2e_scenarios", [{}])[0].get("source_path") == "scripts/release/e2e/s27_sop_document_management.php", "the SOP regression is sourced from the exact ERP overlay commit")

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
        require(env["BASE_ERP_OVERLAY_COMMIT"] == overlay["commit"], "CI receives the separately pinned ERP overlay commit")
        require(output["erp_overlay_source_commit"] == overlay["commit"], "source verifier emits the ERP overlay commit for the exact checkout")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
