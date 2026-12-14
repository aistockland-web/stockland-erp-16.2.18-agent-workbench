#!/usr/bin/env python3
"""Materialize a clean, provenance-marked Stockland app/ from the verified builder output.

The generated app folder contains only the integrated plugin tree produced from the
immutable ERP 16.2.18 installer plus the current workbench integration overlay.
Any previous app/ is preserved under build/verification/app-folder-backups/ before
replacement; it is never silently mixed with the new build or deleted.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


REPOSITORY = "aistockland-web/stockland-erp-16.2.18-agent-workbench"
OVERLAY_NAME = "STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
RECEIPT_NAME = "STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json"
MARKER_NAME = ".stockland-generated-app.json"
MAIN_PLUGIN_FILE = "stockland-inventory.php"


class MaterializationError(RuntimeError):
    """Raised when a clean app directory cannot be safely prepared."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_value(root: Path, *args: str) -> str:
    try:
        return subprocess.check_output(
            ["git", *args], cwd=root, text=True, stderr=subprocess.PIPE
        ).strip()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise MaterializationError(f"Cannot read Git provenance: {exc}") from exc


def inventory(directory: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for path in sorted(directory.rglob("*")):
        if path.is_symlink():
            raise MaterializationError(f"Symlink rejected in application build: {path}")
        if not path.is_file():
            continue
        relative = path.relative_to(directory).as_posix()
        if relative == MARKER_NAME:
            continue
        rows.append({
            "path": relative,
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        })
    if not rows:
        raise MaterializationError("The integrated application source folder is empty.")
    return rows


def verify_inputs(root: Path) -> dict[str, object]:
    config_path = root / "config/source-package.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if config.get("input_repository") != REPOSITORY:
        raise MaterializationError("The immutable source package belongs to a different repository.")
    if config.get("input_branch") != "main" or config.get("immutable_source") is not True:
        raise MaterializationError("The integrated ERP input must be the immutable main-branch source.")
    if config.get("target_plugin_version") != "16.2.18":
        raise MaterializationError("The app materializer requires ERP version 16.2.18.")

    installer = root / str(config["repository_path"])
    if not installer.is_file() or installer.is_symlink():
        raise MaterializationError("The immutable repository installer is missing or unsafe.")
    installer_sha = sha256_file(installer)
    if installer_sha != str(config["expected_sha256"]).lower():
        raise MaterializationError("The immutable source installer SHA-256 does not match source-package.json.")
    if installer.stat().st_size != int(config["recorded_size_bytes"]):
        raise MaterializationError("The immutable source installer byte size does not match source-package.json.")

    output = root / "build/integrated-output"
    source = output / "stockland-erp-agent"
    overlay = output / OVERLAY_NAME
    sidecar = Path(str(overlay) + ".sha256")
    receipt_path = output / RECEIPT_NAME
    if not source.is_dir() or source.is_symlink():
        raise MaterializationError("The integrated builder plugin folder is missing.")
    if not (source / MAIN_PLUGIN_FILE).is_file() or not (source / "includes").is_dir():
        raise MaterializationError("The integrated builder output is not a complete Stockland ERP plugin folder.")
    if not overlay.is_file() or not sidecar.is_file() or not receipt_path.is_file():
        raise MaterializationError("The integrated candidate ZIP, checksum or build receipt is missing.")

    overlay_sha = sha256_file(overlay)
    declared_sha = sidecar.read_text(encoding="utf-8").strip().split()[0].lower()
    if overlay_sha != declared_sha:
        raise MaterializationError("Integrated installer SHA-256 does not match its builder sidecar.")
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    exact_anchor = receipt.get("exact_anchor_build_validation", {})
    mcp = receipt.get("mcp_protocol_validation", {})
    if exact_anchor.get("status") != "PASS":
        raise MaterializationError("Exact-anchor build validation is not PASS.")
    if mcp.get("status") != "PASS" or mcp.get("protocol_version") != "2026-07-28":
        raise MaterializationError("Packaged MCP protocol validation is not PASS.")

    branch = git_value(root, "branch", "--show-current")
    commit = git_value(root, "rev-parse", "HEAD")
    if len(commit) != 40:
        raise MaterializationError("The workbench commit SHA is not a full 40-character Git SHA.")
    return {
        "source": source,
        "source_package": config,
        "installer_sha256": installer_sha,
        "overlay_sha256": overlay_sha,
        "builder_receipt_sha256": sha256_file(receipt_path),
        "workbench_branch": branch,
        "workbench_commit": commit,
    }


def backup_existing_app(root: Path, app_path: Path, commit: str, branch: str) -> Path | None:
    if not app_path.exists() and not app_path.is_symlink():
        return None
    if app_path.is_symlink() or not app_path.is_dir():
        raise MaterializationError("Existing app/ is not a normal directory; refusing to replace it.")
    backup_root = root / "build/verification/app-folder-backups"
    backup_root.mkdir(parents=True, exist_ok=True)
    safe_branch = "".join(c if c.isalnum() or c in "-_" else "-" for c in branch)[:48] or "detached"
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = f"app-{safe_branch}-{commit[:12]}-{timestamp}"
    backup = backup_root / base
    suffix = 1
    while backup.exists():
        backup = backup_root / f"{base}-{suffix}"
        suffix += 1
    os.replace(app_path, backup)
    return backup


def materialize(root: Path, require_main: bool = False) -> dict[str, object]:
    root = root.resolve()
    provenance = verify_inputs(root)
    branch = str(provenance["workbench_branch"])
    commit = str(provenance["workbench_commit"])
    if require_main and branch != "main":
        raise MaterializationError(
            f"Codespaces app generation requires branch main; this workspace is on {branch!r}. "
            "Switch the Codespaces Git branch to main, update the checkout, then rerun the Codespaces bootstrap."
        )

    source = Path(provenance["source"])
    app_path = root / "app"
    stage_root = root / "build/app-materialization"
    stage_root.mkdir(parents=True, exist_ok=True)
    stage_dir = Path(tempfile.mkdtemp(prefix="stage-", dir=stage_root))
    staged_app = stage_dir / "app"
    backup: Path | None = None
    try:
        source_files = inventory(source)
        shutil.copytree(source, staged_app, symlinks=False)
        files = inventory(staged_app)
        if files != source_files:
            raise MaterializationError("The staged app file inventory differs from the verified builder source.")
        marker = {
            "schema_version": "1.0.0",
            "generated": True,
            "purpose": "clean_codespaces_application_folder",
            "repository": REPOSITORY,
            "workbench_branch": branch,
            "workbench_commit": commit,
            "erp_version": "16.2.18",
            "source_installer_path": str(provenance["source_package"]["repository_path"]),
            "source_installer_config_branch": "main",
            "source_installer_sha256": provenance["installer_sha256"],
            "integrated_upgrade_sha256": provenance["overlay_sha256"],
            "builder_receipt_sha256": provenance["builder_receipt_sha256"],
            "file_count": len(files),
            "files": files,
        }
        (staged_app / MARKER_NAME).write_text(
            json.dumps(marker, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        backup = backup_existing_app(root, app_path, commit, branch)
        try:
            os.replace(staged_app, app_path)
        except Exception:
            if backup is not None and not app_path.exists():
                os.replace(backup, app_path)
            raise
        return {
            "status": "PASS",
            "app_directory": "app/",
            "branch": branch,
            "commit": commit,
            "files": len(files),
            "backup_directory": str(backup.relative_to(root)) if backup else None,
            "installer_sha256": provenance["installer_sha256"],
            "integrated_upgrade_sha256": provenance["overlay_sha256"],
        }
    finally:
        if stage_dir.exists():
            shutil.rmtree(stage_dir)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-main", action="store_true", help="Refuse to generate app/ from a non-main checkout.")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    try:
        result = materialize(root, require_main=args.require_main)
    except (MaterializationError, OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"APP MATERIALIZATION FAILED: {exc}", file=sys.stderr)
        return 1
    print("CLEAN STOCKLAND ERP APP FOLDER: PASS")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
