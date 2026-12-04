#!/usr/bin/env python3
"""Verify the exact committed Stockland ERP 16.2.18 distribution ZIP before release acceptance."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

PRODUCT = "Stockland Ethiopia ERP"
VERSION = "16.2.18"
PLUGIN_ROOT = "stockland-erp-app"
INPUT_REPOSITORY = "aistockland-web/stockland-erp-16.2.18-agent-workbench"
INPUT_BRANCH = "main"
INPUT_PATH = "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"
WORKBENCH_REPOSITORY = "aistockland-web/stockland-erp-16.2.18-agent-workbench"
ROOT = Path(__file__).resolve().parents[2]


class VerificationError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(archive: zipfile.ZipFile, name: str) -> dict:
    try:
        value = json.loads(archive.read(name))
    except (KeyError, json.JSONDecodeError) as exc:
        raise VerificationError(f"Required valid JSON is missing: {name}") from exc
    if not isinstance(value, dict):
        raise VerificationError(f"Manifest must be a JSON object: {name}")
    return value


def verify_inventory(archive: zipfile.ZipFile, prefix: str, rows: object, label: str) -> int:
    if not isinstance(rows, list):
        raise VerificationError(f"{label} file inventory is not a list")
    checked = 0
    for row in rows:
        if not isinstance(row, dict):
            raise VerificationError(f"{label} contains an invalid inventory row")
        relative = str(row.get("path", ""))
        candidate = PurePosixPath(relative)
        if (
            not relative
            or candidate.is_absolute()
            or "\\" in relative
            or any(part in ("", ".", "..") for part in candidate.parts)
        ):
            raise VerificationError(f"{label} contains an unsafe path: {relative!r}")
        member = f"{prefix}/{relative}"
        try:
            data = archive.read(member)
        except KeyError as exc:
            raise VerificationError(f"{label} member is missing: {member}") from exc
        expected_bytes = row.get("bytes")
        expected_hash = str(row.get("sha256", "")).lower()
        if not isinstance(expected_bytes, int) or len(expected_hash) != 64:
            raise VerificationError(f"{label} has invalid byte/hash metadata for {relative}")
        if len(data) != expected_bytes:
            raise VerificationError(f"{label} byte count mismatch for {relative}")
        actual_hash = hashlib.sha256(data).hexdigest()
        if not re.fullmatch(r"[a-f0-9]{64}", expected_hash) or actual_hash != expected_hash:
            raise VerificationError(f"{label} SHA-256 mismatch for {relative}")
        checked += 1
    return checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--checksum", type=Path, required=True)
    parser.add_argument("--source-installer", type=Path, required=True)
    parser.add_argument("--readme", type=Path, required=True)
    parser.add_argument("--expected-source-commit", required=True, help="Git commit that stores the immutable repository installer")
    parser.add_argument("--expected-source-branch", required=True, help="Repository branch that owns the immutable installer")
    parser.add_argument("--expected-source-installer-sha256", required=True)
    parser.add_argument("--workbench-commit", required=True)
    parser.add_argument("--receipt-out", type=Path, required=True)
    args = parser.parse_args()

    archive_path = args.archive.resolve()
    if not archive_path.is_file():
        raise VerificationError(f"Committed distribution archive is missing: {archive_path}")
    expected_archive_hash = args.checksum.read_text(encoding="utf-8").split()[0].lower()
    if not re.fullmatch(r"[a-f0-9]{64}", expected_archive_hash):
        raise VerificationError("Committed distribution checksum sidecar is malformed")
    actual_archive_hash = sha256_file(archive_path)
    if actual_archive_hash != expected_archive_hash:
        raise VerificationError(
            f"Committed distribution SHA-256 mismatch: sidecar={expected_archive_hash}, actual={actual_archive_hash}"
        )

    source_config_path = ROOT / "config/source-package.json"
    source_config = json.loads(source_config_path.read_text(encoding="utf-8"))
    configured_path = str(source_config.get("repository_path", ""))
    if configured_path != INPUT_PATH or str(source_config.get("input_repository", "")) != INPUT_REPOSITORY:
        raise VerificationError("Source-package configuration does not identify the immutable in-repository installer")
    if args.expected_source_branch != INPUT_BRANCH or source_config.get("input_branch") != INPUT_BRANCH:
        raise VerificationError("Integrated build input must come from the main branch")
    if str(source_config.get("expected_sha256", "")).lower() != args.expected_source_installer_sha256.lower():
        raise VerificationError("Workflow source checksum differs from the committed source-package configuration")
    source_installer_path = args.source_installer.resolve()
    configured_source_path = (ROOT / configured_path).resolve()
    if source_installer_path != configured_source_path or not source_installer_path.is_file():
        raise VerificationError(f"Build did not use the exact configured immutable source installer: {source_installer_path}")
    if args.expected_source_branch != INPUT_BRANCH:
        raise VerificationError("Immutable ERP installer must be owned by the main branch.")
    try:
        source_revision = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", INPUT_PATH],
            cwd=ROOT, check=True, text=True, capture_output=True, timeout=10,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise VerificationError(f"Could not identify the Git commit containing the immutable installer: {exc}") from exc
    if source_revision.stdout.strip().lower() != args.expected_source_commit.lower():
        raise VerificationError("Recorded source commit does not contain the exact immutable installer.")
    generated_source_installer_hash = sha256_file(source_installer_path)
    if generated_source_installer_hash != args.expected_source_installer_sha256.lower():
        raise VerificationError("Immutable in-repository source installer does not match its configured SHA-256")
    source_sidecar = ROOT / str(source_config.get("repository_sidecar_path", ""))
    if not source_sidecar.is_file():
        raise VerificationError("Immutable source installer checksum sidecar is missing")
    sidecar_fields = source_sidecar.read_text(encoding="utf-8").split()
    if not sidecar_fields or sidecar_fields[0].lower() != generated_source_installer_hash:
        raise VerificationError("Immutable source installer sidecar does not match the source ZIP SHA-256")
    if isinstance(source_config.get("recorded_size_bytes"), int) and source_installer_path.stat().st_size != source_config["recorded_size_bytes"]:
        raise VerificationError("Immutable source installer byte count differs from source-package.json")
    with zipfile.ZipFile(source_installer_path, "r") as source_package:
        source_bad_member = source_package.testzip()
        if source_bad_member is not None:
            raise VerificationError(f"Fresh canonical source installer CRC failure: {source_bad_member}")
        source_release_name = f"{PLUGIN_ROOT}/RELEASE_MANIFEST.json"
        source_release_bytes = source_package.read(source_release_name)
        source_release = read_json(source_package, source_release_name)
        if source_release.get("application", {}).get("version") != VERSION:
            raise VerificationError("Fresh canonical source installer manifest is not version 16.2.18")
        original_release_lineage = source_release.get("source_lineage", {})
        if not isinstance(original_release_lineage, dict):
            raise VerificationError("Immutable ERP installer source_lineage metadata is missing or invalid")
        source_inventory_count = verify_inventory(
            source_package, PLUGIN_ROOT, source_release.get("file_inventory", {}).get("files"),
            "Fresh canonical source installer manifest"
        )

    with zipfile.ZipFile(archive_path, "r") as package:
        names = package.namelist()
        if len(names) != len(set(names)):
            raise VerificationError("Committed distribution contains duplicate ZIP entries")
        for name in names:
            candidate = PurePosixPath(name)
            if candidate.is_absolute() or "\\" in name or any(part in ("", ".", "..") for part in candidate.parts):
                raise VerificationError(f"Unsafe ZIP path in committed distribution: {name!r}")
        bad_member = package.testzip()
        if bad_member is not None:
            raise VerificationError(f"ZIP CRC failure in committed distribution: {bad_member}")

        entry = f"{PLUGIN_ROOT}/stockland-inventory.php"
        if entry not in names:
            raise VerificationError("Stockland 16.2.18 plugin entry point is missing")
        release_name = f"{PLUGIN_ROOT}/RELEASE_MANIFEST.json"
        release_bytes = package.read(release_name)
        release = read_json(package, release_name)
        agent = read_json(package, f"{PLUGIN_ROOT}/AGENT_TECHNOLOGY_UPGRADE_MANIFEST.json")

        if release_bytes != source_release_bytes:
            raise VerificationError("Distribution's embedded ERP source manifest differs from the freshly rebuilt canonical source manifest")
        if release.get("application", {}).get("version") != VERSION:
            raise VerificationError("Embedded ERP release manifest is not version 16.2.18")
        if release.get("application", {}).get("plugin_entrypoint") != "stockland-inventory.php":
            raise VerificationError("Embedded ERP release manifest has an unexpected plugin entry point")
        if release.get("source_lineage", {}) != original_release_lineage:
            raise VerificationError("Embedded ERP original release lineage was changed from the immutable source installer")

        if agent.get("product") != PRODUCT or agent.get("plugin_version") != VERSION:
            raise VerificationError("Integrated agent manifest does not identify Stockland ERP 16.2.18")
        source = agent.get("source", {})
        if source.get("input_repository") != INPUT_REPOSITORY:
            raise VerificationError("Integrated agent manifest identifies the wrong installer input repository")
        if source.get("input_path") != INPUT_PATH:
            raise VerificationError("Integrated agent manifest identifies the wrong installer input path")
        if source.get("input_branch") != INPUT_BRANCH or source.get("input_branch") != args.expected_source_branch:
            raise VerificationError("Integrated agent manifest identifies the wrong immutable input branch")
        if str(source.get("input_commit", "")).lower() != args.expected_source_commit.lower():
            raise VerificationError("Integrated agent manifest input commit differs from the commit that stores the immutable installer")
        packaged_source_installer_hash = str(source.get("inner_installer_sha256", "")).lower()
        if packaged_source_installer_hash != generated_source_installer_hash:
            raise VerificationError("Integrated agent manifest installer SHA-256 differs from the exact repository ZIP")
        if source.get("original_release_lineage") != original_release_lineage:
            raise VerificationError("Integrated agent manifest does not preserve the original embedded release lineage")
        if source.get("original_release_manifest_sha256") != hashlib.sha256(source_release_bytes).hexdigest():
            raise VerificationError("Integrated agent manifest original release-manifest SHA-256 is incorrect")
        if source.get("immutable_input") is not True:
            raise VerificationError("Integrated agent manifest does not preserve the immutable source input")

        overlay = agent.get("overlay", {})
        if overlay.get("repository") != WORKBENCH_REPOSITORY:
            raise VerificationError("Integrated agent manifest identifies the wrong workbench repository")
        overlay_commit = str(overlay.get("commit", "")).lower()
        if not re.fullmatch(r"[a-f0-9]{40}", overlay_commit):
            raise VerificationError("Integrated agent manifest has no valid full workbench commit")

        agent_count = verify_inventory(
            package, PLUGIN_ROOT, agent.get("file_inventory"), "Agent technology manifest"
        )

    readme = args.readme.read_text(encoding="utf-8")
    archive_readme_match = re.search(r"^Archive SHA-256: ([a-f0-9]{64})$", readme, re.MULTILINE)
    if not archive_readme_match or archive_readme_match.group(1) != expected_archive_hash:
        raise VerificationError("Distribution README does not publish the exact archive SHA-256")
    for label, expected_value in (
        ("ERP base installer repository", INPUT_REPOSITORY),
        ("ERP base installer path", INPUT_PATH),
        ("ERP base installer branch", INPUT_BRANCH),
        ("ERP base installer commit", args.expected_source_commit.lower()),
        ("ERP base installer SHA-256", generated_source_installer_hash),
    ):
        match = re.search(r"^" + re.escape(label) + r": (.+)$", readme, re.MULTILINE)
        if not match or match.group(1).strip() != expected_value:
            raise VerificationError(f"Distribution README does not identify the exact {label}")
    code_match = re.search(r"^Workbench code source commit: ([a-f0-9]{40})$", readme, re.MULTILINE)
    branch_match = re.search(r"^Workbench code source branch: ([A-Za-z0-9_./-]+)$", readme, re.MULTILINE)
    if not code_match or not branch_match:
        raise VerificationError("Distribution README does not identify the exact workbench code source branch and commit")
    workbench_code_commit = code_match.group(1)
    if workbench_code_commit != overlay_commit:
        raise VerificationError("Distribution README workbench code commit differs from its embedded agent manifest")
    if branch_match.group(1) != str(overlay.get("branch", "")):
        raise VerificationError("Distribution README workbench code branch differs from its embedded agent manifest")

    try:
        overlay_ancestry = subprocess.run(
            ["git", "merge-base", "--is-ancestor", overlay_commit, args.workbench_commit],
            check=False, capture_output=True, text=True, timeout=15,
        )
        code_ancestry = subprocess.run(
            ["git", "merge-base", "--is-ancestor", workbench_code_commit, args.workbench_commit],
            check=False, capture_output=True, text=True, timeout=15,
        )
        source_diff = subprocess.run(
            ["git", "diff", "--quiet", workbench_code_commit, args.workbench_commit, "--",
             "integration", "config", "agent", "runtime", "scripts/build", "intake"],
            check=False, capture_output=True, text=True, timeout=30,
        )
        immutable_input_diff = subprocess.run(
            ["git", "diff", "--quiet", args.expected_source_commit, args.workbench_commit, "--",
             INPUT_PATH, source_config.get("repository_sidecar_path", INPUT_PATH + ".sha256")],
            check=False, capture_output=True, text=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise VerificationError(f"Could not verify workbench source provenance: {exc}") from exc
    if overlay_ancestry.returncode != 0:
        raise VerificationError("Embedded workbench packaging commit is not an ancestor of the tested workbench commit")
    if code_ancestry.returncode != 0:
        raise VerificationError("Distribution's workbench code source commit is not an ancestor of the tested commit")
    if source_diff.returncode == 1:
        raise VerificationError("Packaged workbench source inputs changed after the code source commit; rebuild the distribution ZIP")
    if source_diff.returncode != 0:
        raise VerificationError("Could not compare packaged workbench source inputs against the tested commit")

    if source_diff.returncode == 1:
        raise VerificationError("Packaged workbench source inputs changed after the code source commit; rebuild the distribution ZIP")
    if source_diff.returncode != 0:
        raise VerificationError("Could not compare packaged workbench source inputs against the tested commit")
    if immutable_input_diff.returncode == 1:
        raise VerificationError("The immutable ERP installer ZIP or checksum sidecar changed after its recorded source commit.")
    if immutable_input_diff.returncode != 0:
        raise VerificationError("Could not verify that the immutable ERP installer and checksum sidecar remain unchanged.")

    receipt = {
        "schema_version": "1.0.0",
        "product": PRODUCT,
        "product_version": VERSION,
        "distribution_artifact": archive_path.name,
        "distribution_sha256": actual_archive_hash,
        "distribution_bytes": archive_path.stat().st_size,
        "zip_crc": "PASS",
        "embedded_erp_manifest": "PASS",
        "embedded_agent_manifest": "PASS",
        "canonical_source_file_hashes_verified": source_inventory_count,
        "integrated_distribution_file_hashes_verified": agent_count,
        "source_installer_sha256_recorded_in_distribution": packaged_source_installer_hash,
        "source_installer_sha256_regenerated_during_verification": generated_source_installer_hash,
        "source_archive_container_hash_match": packaged_source_installer_hash == generated_source_installer_hash,
        "source_payload_manifest_identity": "PASS",
        "source_input_repository": INPUT_REPOSITORY,
        "source_input_path": INPUT_PATH,
        "source_input_branch": INPUT_BRANCH,
        "source_input_commit": args.expected_source_commit.lower(),
        "source_input_installer_sha256": args.expected_source_installer_sha256.lower(),
        "original_embedded_release_lineage": original_release_lineage,
        "workbench_repository": WORKBENCH_REPOSITORY,
        "workbench_code_source_commit": workbench_code_commit,
        "workbench_build_commit": overlay_commit,
        "workbench_tested_commit": args.workbench_commit.lower(),
        "workbench_build_commit_is_ancestor": True,
        "production_installation_or_deployment": "NOT RUN",
    }
    args.receipt_out.parent.mkdir(parents=True, exist_ok=True)
    args.receipt_out.write_text(json.dumps(receipt, indent=2) + chr(10), encoding="utf-8")
    print("COMMITTED STOCKLAND 16.2.18 DISTRIBUTION VERIFICATION PASS")
    print(json.dumps(receipt, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except VerificationError as exc:
        print(f"COMMITTED DISTRIBUTION VERIFICATION FAIL: {exc}", file=sys.stderr)
        raise SystemExit(1)
