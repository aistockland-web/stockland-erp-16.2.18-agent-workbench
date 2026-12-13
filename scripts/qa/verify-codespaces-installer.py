#!/usr/bin/env python3
"""Verify the immutable Stockland ERP 16.2.18 installer pinned in this repository."""
from __future__ import annotations

import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "source-package.json"
EXPECTED_REPOSITORY = "aistockland-web/stockland-erp-16.2.18-agent-workbench"
PLUGIN_ROOT = "stockland-erp-app"


def fail(message: str) -> None:
    raise SystemExit("FAIL in-repository Stockland ERP source installer verification: " + message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: verify-codespaces-installer.py <installer.zip>")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    relative = PurePosixPath(str(config.get("repository_path", "")))
    if (
        config.get("immutable_source") is not True
        or config.get("input_repository") != EXPECTED_REPOSITORY
        or config.get("input_branch") != "main"
        or relative.is_absolute()
        or any(part in ("", ".", "..") for part in relative.parts)
        or str(relative) != "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"
    ):
        fail("source-package.json does not identify the active immutable 16.2.18 main-branch installer")

    archive_path = Path(sys.argv[1]).resolve()
    expected_path = (ROOT / str(relative)).resolve()
    if archive_path != expected_path:
        fail("the supplied archive is not the exact installer path pinned in this repository")
    if not archive_path.is_file():
        fail(f"installer file not found: {archive_path}")

    expected_size = int(config["recorded_size_bytes"])
    expected_digest = str(config["expected_sha256"]).lower()
    actual_size = archive_path.stat().st_size
    actual_digest = sha256(archive_path)
    if actual_size != expected_size:
        fail(f"byte-size mismatch: expected {expected_size}, received {actual_size}")
    if not re.fullmatch(r"[0-9a-f]{64}", expected_digest) or actual_digest != expected_digest:
        fail(f"SHA-256 mismatch: expected {expected_digest}, received {actual_digest}")

    sidecar_path = ROOT / str(config["repository_sidecar_path"])
    if not sidecar_path.is_file():
        fail("committed SHA-256 sidecar is missing")
    sidecar_parts = sidecar_path.read_text(encoding="utf-8").strip().split()
    if not sidecar_parts or sidecar_parts[0].lower() != expected_digest:
        fail("committed sidecar digest differs from source-package.json")

    try:
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() is not None:
                fail("ZIP CRC/integrity check failed")
            names = [item.filename for item in archive.infolist()]
            if len(names) != len(set(names)):
                fail("duplicate archive member names")
            roots = {PurePosixPath(name).parts[0] for name in names if name}
            if roots != {PLUGIN_ROOT}:
                fail(f"unexpected archive roots: {sorted(roots)}")

            content: dict[str, bytes] = {}
            for item in archive.infolist():
                name = item.filename
                path = PurePosixPath(name)
                mode = (item.external_attr >> 16) & 0xFFFF
                if (
                    not name
                    or "\\" in name
                    or path.is_absolute()
                    or any(part in ("", ".", "..") for part in path.parts)
                    or path.parts[0] != PLUGIN_ROOT
                    or stat.S_ISLNK(mode)
                ):
                    fail(f"unsafe archive member: {name!r}")
                if not item.is_dir():
                    content[str(path.relative_to(PLUGIN_ROOT))] = archive.read(item)

            manifest_raw = content.get("RELEASE_MANIFEST.json")
            if manifest_raw is None:
                fail("RELEASE_MANIFEST.json is absent")
            manifest = json.loads(manifest_raw)
            version = str(config["target_plugin_version"])
            if manifest.get("application", {}).get("version") != version:
                fail(f"embedded application version is not {version}")
            inventory = manifest.get("file_inventory", {})
            if inventory.get("count") != 128:
                fail("embedded manifest inventory count is not the pinned 128 source files")
            listed_items = inventory.get("files")
            if not isinstance(listed_items, list):
                fail("manifest file inventory is malformed")
            expected_files = {}
            for item in listed_items:
                path = item.get("path")
                checksum = item.get("sha256")
                if not isinstance(path, str) or not isinstance(checksum, str) or path in expected_files:
                    fail("manifest contains invalid or duplicate file entries")
                expected_files[path] = checksum
            actual_files = {
                name: hashlib.sha256(data).hexdigest()
                for name, data in content.items()
                if name != "RELEASE_MANIFEST.json"
            }
            if len(actual_files) != inventory["count"] or actual_files != expected_files:
                missing = sorted(set(expected_files) - set(actual_files))[:5]
                extra = sorted(set(actual_files) - set(expected_files))[:5]
                changed = sorted(
                    name for name in set(actual_files) & set(expected_files)
                    if actual_files[name] != expected_files[name]
                )[:5]
                fail(f"per-file manifest mismatch; missing={missing}, extra={extra}, changed={changed}")

            entry_name = str(config["expected_main_plugin_file"])
            entry = content.get(entry_name)
            if entry is None:
                fail(f"main plugin entry {entry_name!r} is missing")
            plugin_text = entry.decode("utf-8")
            header = re.search(r"^\s*\*\s*Version:\s*([0-9.]+)", plugin_text, re.M)
            constant = re.search(r"define\(\s*'STOCKLAND_VERSION',\s*'([0-9.]+)'", plugin_text)
            if not header or not constant or header.group(1) != version or constant.group(1) != version:
                fail("plugin header and STOCKLAND_VERSION constant do not both match the pinned version")
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError, UnicodeDecodeError, KeyError, TypeError) as exc:
        fail(str(exc))

    print(
        "PASS in-repository immutable Stockland ERP 16.2.18 installer: "
        f"sha256={actual_digest} bytes={actual_size} "
        f"manifest_files={inventory['count']} "
        f"repository={config['input_repository']} branch={config['input_branch']}"
    )


if __name__ == "__main__":
    main()
