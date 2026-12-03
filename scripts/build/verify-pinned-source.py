#!/usr/bin/env python3
"""Verify and materialize the repository-pinned Stockland 16.2.18 installer.

The committed installer is the immutable product input. The upstream source
checkout is resolved only from its embedded lineage commit for regression
fixtures; it is never used to rebuild or replace the installer.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_BRANCH = "delivery/stockland-full-erp-completion-2026-11-11"
SOURCE_PATH = "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"


class VerificationError(RuntimeError):
    pass


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def append_values(path: str | None, values: dict[str, str]) -> None:
    if not path:
        return
    with Path(path).open("a", encoding="utf-8", newline="\n") as stream:
        for key, value in values.items():
            if "\n" in value or "\r" in value:
                raise VerificationError(f"Unsafe newline in value: {key}")
            stream.write(f"{key}={value}\n")


def verify_archive(source: Path, expected_hash: str, expected_size: int, plugin_entry: str) -> str:
    if not source.is_file():
        raise VerificationError(f"Pinned installer is missing: {source}")
    if source.stat().st_size != expected_size:
        raise VerificationError(
            f"Pinned installer size mismatch: expected {expected_size}, got {source.stat().st_size}."
        )
    actual_hash = sha256(source)
    if actual_hash != expected_hash:
        raise VerificationError(
            f"Pinned installer SHA-256 mismatch: expected {expected_hash}, got {actual_hash}."
        )

    sidecar = Path(str(source) + ".sha256")
    if not sidecar.is_file():
        raise VerificationError("Pinned installer SHA-256 sidecar is missing.")
    fields = sidecar.read_text(encoding="utf-8").strip().split()
    if len(fields) != 2 or fields[0].lower() != expected_hash or fields[1] != source.name:
        raise VerificationError("Pinned installer sidecar does not match the exact source file and configured SHA-256.")

    with zipfile.ZipFile(source, "r") as archive:
        seen: set[str] = set()
        for item in archive.infolist():
            name = item.filename
            candidate = PurePosixPath(name)
            normalized = name.rstrip("/")
            if (
                not name
                or candidate.is_absolute()
                or "\\" in name
                or re.match(r"^[A-Za-z]:", name)
                or any(part in ("", ".", "..") for part in candidate.parts)
            ):
                raise VerificationError(f"Unsafe ZIP path rejected: {name!r}")
            if normalized in seen:
                raise VerificationError(f"Duplicate ZIP member rejected: {normalized}")
            seen.add(normalized)
            unix_mode = (item.external_attr >> 16) & 0o170000
            if unix_mode == stat.S_IFLNK:
                raise VerificationError(f"Symbolic link in source archive is not allowed: {name}")
        bad_member = archive.testzip()
        if bad_member:
            raise VerificationError(f"ZIP CRC validation failed: {bad_member}")

        entries = [name for name in seen if PurePosixPath(name).name == plugin_entry]
        if len(entries) != 1:
            raise VerificationError(f"Expected exactly one {plugin_entry}; found {len(entries)}.")
        plugin_dir = PurePosixPath(entries[0]).parent
        if plugin_dir.name != "stockland-erp-app":
            raise VerificationError(f"Unexpected ERP plugin directory: {plugin_dir}")
        header = archive.read(entries[0]).decode("utf-8", errors="replace")
        if not re.search(r"^\s*\*\s*Version:\s*16\.2\.18\s*$", header, re.MULTILINE):
            raise VerificationError("Pinned installer plugin header is not exactly version 16.2.18.")
        if "define( 'STOCKLAND_REST_NAMESPACE', 'stockland/v16' );" not in header:
            raise VerificationError("Pinned installer has an unexpected Stockland REST namespace.")

        manifest_path = (plugin_dir / "RELEASE_MANIFEST.json").as_posix()
        try:
            manifest = json.loads(archive.read(manifest_path).decode("utf-8"))
        except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VerificationError(f"Embedded 16.2.18 release manifest is missing or invalid: {exc}") from exc
        source_commit = str(
            manifest.get("source_lineage", {}).get("canonical_source_commit", "")
        ).lower()
        if not re.fullmatch(r"[a-f0-9]{40}", source_commit):
            raise VerificationError("Embedded release manifest has no full canonical 40-character source commit.")
        if manifest.get("application", {}).get("version") != "16.2.18":
            raise VerificationError("Embedded release manifest is not for Stockland ERP 16.2.18.")
        return source_commit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build/source")
    parser.add_argument("--github-env", default=os.environ.get("GITHUB_ENV"))
    parser.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"))
    args = parser.parse_args()

    config_path = ROOT / "config/source-package.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise VerificationError(f"Cannot read source-package.json: {exc}") from exc

    source = ROOT / str(config.get("repository_path", SOURCE_PATH))
    expected_hash = str(config.get("expected_sha256", "")).lower()
    expected_size = config.get("recorded_size_bytes")
    plugin_entry = str(config.get("expected_main_plugin_file", "stockland-inventory.php"))
    lineage = config.get("canonical_source", {})
    source_branch = str(lineage.get("branch", ""))
    source_repository = str(lineage.get("repository", config.get("artifact_repository", "")))
    source_build_id = str(config.get("source_build_id", ""))
    if source_branch != EXPECTED_BRANCH:
        raise VerificationError(f"Unexpected pinned source lineage branch: {source_branch!r}")
    if not source_repository or not source_build_id:
        raise VerificationError("Source repository and deterministic source_build_id must be pinned in config/source-package.json.")
    if not isinstance(expected_size, int) or expected_size <= 0:
        raise VerificationError("A positive recorded_size_bytes value is required.")
    if not re.fullmatch(r"[a-f0-9]{64}", expected_hash):
        raise VerificationError("A full pinned SHA-256 is required.")

    source_commit = verify_archive(source, expected_hash, expected_size, plugin_entry)
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    output_zip = output_dir / source.name
    if source.resolve() == output_zip or output_zip in source.resolve().parents:
        raise VerificationError("Materialized source output cannot replace or contain the committed source ZIP.")
    shutil.copyfile(source, output_zip)
    if sha256(output_zip) != expected_hash:
        raise VerificationError("Materialized installer bytes differ from the committed source ZIP.")

    env_values = {
        "BASE_SOURCE_BRANCH": source_branch,
        "BASE_SOURCE_COMMIT": source_commit,
        "BASE_INSTALLER_SHA": expected_hash,
        "BASE_SOURCE_BUILD_ID": source_build_id,
    }
    append_values(args.github_env, env_values)
    append_values(
        args.github_output,
        {
            "source_commit": source_commit,
            "source_branch": source_branch,
            "installer_sha256": expected_hash,
            "ready": "true",
        },
    )
    print(json.dumps({
        "status": "PINNED_SOURCE_VERIFIED",
        "repository_path": str(config["repository_path"]),
        "source_sha256": expected_hash,
        "source_bytes": expected_size,
        "source_repository": source_repository,
        "source_branch": source_branch,
        "embedded_source_commit": source_commit,
        "materialized_path": str(output_zip.relative_to(ROOT)) if ROOT in output_zip.parents else str(output_zip),
        "owner_protected_reference_sha256": config.get("owner_protected_reference", {}).get("inner_installer_sha256"),
    }, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except VerificationError as exc:
        print(f"SOURCE VERIFICATION BLOCKED: {exc}", file=sys.stderr)
        raise SystemExit(3)
