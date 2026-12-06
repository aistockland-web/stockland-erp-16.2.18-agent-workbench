#!/usr/bin/env python3
"""Verify the active repository's immutable Stockland ERP 16.2.18 installer for Codespaces."""
from __future__ import annotations

import hashlib
import json
import re
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "codespaces-source.json"
PACKAGE_CONFIG = ROOT / "config" / "source-package.json"


def fail(message: str) -> None:
    raise SystemExit("FAIL Codespaces source installer verification: " + message)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: verify-codespaces-installer.py <repository-installer.zip>")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    package = json.loads(PACKAGE_CONFIG.read_text(encoding="utf-8"))

    if config.get("application_version") != "16.2.18" or package.get("target_plugin_version") != "16.2.18":
        fail("the Codespaces preview and active source package must both identify ERP 16.2.18")
    pairs = (
        ("source_repository", "input_repository"),
        ("source_branch", "input_branch"),
        ("installer_path", "repository_path"),
        ("sha256", "expected_sha256"),
        ("size_bytes", "recorded_size_bytes"),
    )
    for preview_key, package_key in pairs:
        if config.get(preview_key) != package.get(package_key):
            fail(f"Codespaces source pin differs from config/source-package.json for {preview_key}")
    if config.get("source_commit") != "d895285921900a25b4999da78c1d27ef80f4bd3b":
        fail("Codespaces source commit does not identify the commit that stores the active immutable installer")
    if config.get("wordpress_plugin_directory") != "stockland-erp-app":
        fail("Codespaces preview must install the existing Stockland ERP plugin directory")

    archive_path = Path(sys.argv[1]).resolve()
    expected_path = (ROOT / package["repository_path"]).resolve()
    if archive_path != expected_path:
        fail("Codespaces must verify the immutable installer at its exact in-repository path")
    if not archive_path.is_file():
        fail(f"installer file not found: {archive_path}")

    actual_size = archive_path.stat().st_size
    actual_digest = sha256(archive_path)
    if actual_size != package["recorded_size_bytes"]:
        fail(f"byte-size mismatch: expected {package['recorded_size_bytes']}, received {actual_size}")
    if actual_digest != package["expected_sha256"]:
        fail(f"SHA-256 mismatch: expected {package['expected_sha256']}, received {actual_digest}")

    sidecar = ROOT / package["repository_sidecar_path"]
    expected_sidecar = f"{package['expected_sha256']}  {Path(package['repository_path']).name}\n"
    if not sidecar.is_file() or sidecar.read_text(encoding="utf-8") != expected_sidecar:
        fail("committed SHA-256 sidecar differs from the immutable source package identity")

    try:
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() is not None:
                fail("ZIP CRC/integrity check failed")
            names = [item.filename for item in archive.infolist()]
            if len(names) != len(set(names)):
                fail("duplicate archive member names")
            roots = {PurePosixPath(name).parts[0] for name in names if name}
            plugin_root = config["wordpress_plugin_directory"]
            if roots != {plugin_root}:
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
                    or path.parts[0] != plugin_root
                    or stat.S_ISLNK(mode)
                ):
                    fail(f"unsafe archive member: {name!r}")
                if not item.is_dir():
                    content[str(path.relative_to(plugin_root))] = archive.read(item)

            manifest_raw = content.get("RELEASE_MANIFEST.json")
            if manifest_raw is None:
                fail("RELEASE_MANIFEST.json is absent")
            manifest = json.loads(manifest_raw)
            if manifest.get("application", {}).get("version") != "16.2.18":
                fail("embedded application version is not 16.2.18")
            lineage = manifest.get("source_lineage", {})
            if not isinstance(lineage, dict):
                fail("embedded original release lineage is missing or malformed")
            inventory = manifest.get("file_inventory", {})
            if inventory.get("count") != config["manifest_file_count"]:
                fail("embedded manifest inventory count differs from the active installer pin")
            listed_items = inventory.get("files")
            if not isinstance(listed_items, list):
                fail("manifest file inventory is malformed")
            expected = {}
            for item in listed_items:
                path = item.get("path")
                checksum = item.get("sha256")
                if not isinstance(path, str) or not isinstance(checksum, str) or path in expected:
                    fail("manifest contains invalid or duplicate file entries")
                expected[path] = checksum
            actual = {
                name: hashlib.sha256(data).hexdigest()
                for name, data in content.items()
                if name != "RELEASE_MANIFEST.json"
            }
            if len(actual) != config["manifest_file_count"]:
                fail(f"archive has {len(actual)} payload files; expected {config['manifest_file_count']}")
            if actual != expected:
                missing = sorted(set(expected) - set(actual))[:5]
                extra = sorted(set(actual) - set(expected))[:5]
                changed = sorted(name for name in set(actual) & set(expected) if actual[name] != expected[name])[:5]
                fail(f"per-file manifest mismatch; missing={missing}, extra={extra}, changed={changed}")

            entry = content.get(config["main_plugin_file"])
            if entry is None:
                fail("main plugin entry file is missing")
            text = entry.decode("utf-8")
            header = re.search(r"^\s*\*\s*Version:\s*([0-9.]+)", text, re.M)
            constant = re.search(r"define\(\s*'STOCKLAND_VERSION',\s*'([0-9.]+)'", text)
            if not header or not constant or header.group(1) != "16.2.18" or constant.group(1) != "16.2.18":
                fail("plugin header and STOCKLAND_VERSION constant do not both equal 16.2.18")
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError, UnicodeDecodeError, KeyError) as exc:
        fail(str(exc))

    print(
        "PASS active repository immutable Stockland ERP 16.2.18 installer: "
        f"sha256={actual_digest} bytes={actual_size} "
        f"manifest_files={config['manifest_file_count']} "
        f"source_repository={config['source_repository']} "
        f"source_commit={config['source_commit']}"
    )


if __name__ == "__main__":
    main()
