#!/usr/bin/env python3
"""Build one additive, installable Stockland ERP 16.2.18 agent-native plugin upgrade.

The Owner-verified source ZIP is immutable input. The builder never writes to it.
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_NAME = "AGENT_TECHNOLOGY_UPGRADE_MANIFEST.json"
README_NAME = "AGENT_TECHNOLOGY_UPGRADE_README.md"
SBOM_NAME = "AGENT_TECHNOLOGY_SBOM.json"
OWNER_CONFIG_NAME = "AGENT_TECHNOLOGY_OWNER_CONFIGURATION.md"
ROLLBACK_NAME = "AGENT_TECHNOLOGY_ROLLBACK.md"
OUTPUT_NAME = "STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
EXPECTED_PLUGIN = "stockland-inventory.php"
PLUGIN_FOLDER = "stockland-erp-app"


class BuildError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BuildError(f"Cannot read valid JSON configuration {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise BuildError(f"Configuration must be one JSON object: {path}")
    return value


def safe_archive_name(name: str) -> bool:
    candidate = PurePosixPath(name)
    return (
        bool(name)
        and not candidate.is_absolute()
        and not re.match(r"^[A-Za-z]:", name)
        and "\\" not in name
        and all(part not in ("", ".", "..") for part in candidate.parts)
    )


def validate_archive(archive: zipfile.ZipFile) -> None:
    names: set[str] = set()
    for item in archive.infolist():
        if not safe_archive_name(item.filename):
            raise BuildError(f"Unsafe ZIP path rejected: {item.filename!r}")
        normalized = item.filename.rstrip("/")
        if normalized in names:
            raise BuildError(f"Duplicate ZIP entry rejected: {normalized}")
        names.add(normalized)
        unix_mode = (item.external_attr >> 16) & 0o170000
        if unix_mode == stat.S_IFLNK:
            raise BuildError(f"Symbolic link in source archive is not allowed: {item.filename}")
    bad_member = archive.testzip()
    if bad_member is not None:
        raise BuildError(f"Source ZIP CRC verification failed at {bad_member}")


def find_plugin_entry(extracted: Path) -> Path:
    matches = [item for item in extracted.rglob(EXPECTED_PLUGIN) if item.is_file()]
    if len(matches) != 1:
        raise BuildError(
            f"Expected exactly one {EXPECTED_PLUGIN}; found {len(matches)}."
        )
    return matches[0]


def copy_required(source: Path, destination: Path) -> None:
    if not source.is_file():
        raise BuildError(f"Required integrated component is missing: {source.relative_to(ROOT)}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def git_value(args: list[str], fallback: str = "unavailable") -> str:
    try:
        result = subprocess.run(
            ["git", *args], cwd=ROOT, check=True, text=True,
            capture_output=True, timeout=10,
        )
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return fallback
    return result.stdout.strip() or fallback


def inventory(root: Path) -> list[dict]:
    rows = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix()
        if relative == MANIFEST_NAME:
            continue
        rows.append({
            "path": relative,
            "bytes": path.stat().st_size,
            "sha256": sha256_file(path),
        })
    return rows


def write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8", newline="\n")



def build_sbom(root: Path, runtime_root: Path) -> dict:
    packages = []
    lockfiles = [
        (
            "device-kit",
            root / "package-lock.json",
            "agent-runtime/build-dependencies/device-kit/package-lock.json",
        ),
        (
            "cloudflare-companion",
            runtime_root / "package-lock.json",
            "agent-runtime/cloudflare/stockland-agent-runtime/package-lock.json",
        ),
    ]
    lockfile_records = []
    for component, lockfile, packaged_path in lockfiles:
        if not lockfile.is_file():
            raise BuildError(f"Required dependency lockfile is missing: {lockfile.relative_to(ROOT)}")
        lockfile_records.append({
            "component": component,
            "packaged_path": packaged_path,
            "sha256": sha256_file(lockfile),
        })
        lock = read_json(lockfile)
        for package_path, package in sorted(lock.get("packages", {}).items()):
            if not package_path or not isinstance(package, dict):
                continue
            name = package.get("name")
            version = package.get("version")
            if not isinstance(name, str) or not isinstance(version, str):
                continue
            license_value = package.get("license")
            if isinstance(license_value, dict):
                license_value = license_value.get("type")
            packages.append({
                "component": component,
                "name": name,
                "version": version,
                "license": license_value if isinstance(license_value, str) else "UNSPECIFIED_IN_LOCKFILE",
                "resolved": package.get("resolved") if isinstance(package.get("resolved"), str) else None,
                "integrity": package.get("integrity") if isinstance(package.get("integrity"), str) else None,
            })
    packages.sort(key=lambda item: (item["component"], item["name"], item["version"]))
    return {
        "schema": "Stockland Integrated Agent Upgrade SBOM",
        "schema_version": "1.0.0",
        "product": "Stockland Ethiopia ERP",
        "product_version": "16.2.18",
        "format": "CycloneDX-inspired package inventory; not a conformance claim",
        "source_lockfiles": lockfile_records,
        "package_count": len(packages),
        "packages": packages,
        "notice": "Generated from the exact device-kit and companion-runtime npm lockfiles resolved for this build. License obligations still require review against upstream package metadata and bundled THIRD-PARTY-NOTICES.",
    }


def zip_plugin(plugin_root: Path, destination: Path) -> None:
    # Stable ZIP metadata makes identical source/overlay commits reproducible.
    fixed_time = (2026, 11, 30, 0, 0, 0)
    with zipfile.ZipFile(
        destination, "w", compression=zipfile.ZIP_DEFLATED,
        compresslevel=9, strict_timestamps=True,
    ) as archive:
        for source in sorted(item for item in plugin_root.rglob("*") if item.is_file()):
            relative = PLUGIN_FOLDER + "/" + source.relative_to(plugin_root).as_posix()
            info = zipfile.ZipInfo(relative, date_time=fixed_time)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.create_system = 3
            archive.writestr(info, source.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path, required=True, help="Immutable source installer ZIP")
    parser.add_argument("--expected-sha256", help="Exact source ZIP SHA-256; overrides config only for this invocation")
    parser.add_argument("--source-artifact-id", help="Owner reference GitHub Actions artifact ID")
    parser.add_argument("--output", type=Path, default=ROOT / "build/integrated-output")
    args = parser.parse_args()

    config = read_json(ROOT / "config/source-package.json")
    source_zip = args.installer.resolve()
    output_dir = args.output.resolve()
    expected = (args.expected_sha256 or config.get("expected_sha256") or "").lower()
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise BuildError("A valid pinned source SHA-256 is required.")
    if not source_zip.is_file():
        raise BuildError(f"Source installer does not exist: {source_zip}")
    if source_zip == output_dir or output_dir in source_zip.parents:
        raise BuildError("Output directory cannot contain or replace the protected source ZIP.")

    source_hash_before = sha256_file(source_zip)
    if not hmac.compare_digest(expected, source_hash_before):
        raise BuildError(
            f"Source SHA-256 mismatch. Expected {expected}; received {source_hash_before}. Refusing build."
        )
    recorded_size = config.get("recorded_size_bytes")
    if args.expected_sha256 is None and isinstance(recorded_size, int) and source_zip.stat().st_size != recorded_size:
        raise BuildError(
            f"Source size mismatch. Expected {recorded_size}; received {source_zip.stat().st_size}."
        )

    build_root = ROOT / "build/integrated-work"
    if build_root.exists():
        shutil.rmtree(build_root)
    extracted = build_root / "source"
    extracted.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(source_zip, "r") as source_archive:
        validate_archive(source_archive)
        source_archive.extractall(extracted)

    entry = find_plugin_entry(extracted)
    plugin_source = entry.parent
    if plugin_source.name != PLUGIN_FOLDER:
        raise BuildError(f"Unexpected source plugin folder {plugin_source.name!r}; expected {PLUGIN_FOLDER!r}.")
    header = entry.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"^\s*\*\s*Version:\s*16\.2\.18\s*$", header, re.MULTILINE):
        raise BuildError("Source plugin header is not exactly 16.2.18.")
    if "define( 'STOCKLAND_REST_NAMESPACE', 'stockland/v16' );" not in header:
        raise BuildError("Expected Stockland REST namespace anchor is missing.")
    source_manifest = plugin_source / "RELEASE_MANIFEST.json"
    manifest_source = read_json(source_manifest)
    if manifest_source.get("application", {}).get("version") != "16.2.18":
        raise BuildError("Embedded source release manifest is not for 16.2.18.")
    bootstrap_anchor = "require_once STOCKLAND_PLUGIN_DIR . 'includes/rest/class-rest-sop-library.php';"
    if header.count(bootstrap_anchor) != 1:
        raise BuildError("Expected 16.2.18 bootstrap include anchor must occur exactly once.")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    plugin_out = output_dir / "stockland-erp-agent"
    plugin_out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(plugin_source, plugin_out)

    bridge = ROOT / "integration/stockland-agent-bridge"
    overlay = {
        "class-stockland-agent-gateway.php": plugin_out / "includes/class-stockland-agent-gateway.php",
        "class-stockland-agent-openai-provider.php": plugin_out / "includes/class-stockland-agent-openai-provider.php",
        "class-stockland-agent-readonly-bridge.php": plugin_out / "includes/class-stockland-agent-readonly-bridge.php",
        "class-stockland-developer-agent-admin.php": plugin_out / "includes/class-stockland-developer-agent-admin.php",
        "assets/agent-panel.js": plugin_out / "assets/agent-panel.js",
        "assets/agent-panel.css": plugin_out / "assets/agent-panel.css",
        "assets/admin-agent.js": plugin_out / "assets/admin-agent.js",
        "assets/admin-agent.css": plugin_out / "assets/admin-agent.css",
    }
    for source_rel, destination in overlay.items():
        copy_required(bridge / source_rel, destination)
    copy_required(
        ROOT / "config/operational-agent.schema.json",
        plugin_out / "includes/operational-agent.schema.json",
    )
    copy_required(
        ROOT / "config/operational-agent-defaults.json",
        plugin_out / "includes/operational-agent-defaults.json",
    )
    copy_required(
        ROOT / "build/stockland-device-kit.min.js",
        plugin_out / "assets/stockland-device-kit.min.js",
    )
    notices = bridge / "assets/vendor/THIRD-PARTY-NOTICES.txt"
    if notices.is_file():
        copy_required(notices, plugin_out / "assets/vendor/THIRD-PARTY-NOTICES.txt")

    # Ship the inactive remote orchestration source in the same upgrade, without provisioning it.
    runtime_source = ROOT / "runtime/cloudflare/stockland-agent-runtime"
    runtime_required = [
        "src/index.js", "src/security.js", "src/retention.js", "src/workflow.js",
        "migrations/0001_agent_execution.sql", "migrations/0002_agent_execution_retention.sql",
        "wrangler.jsonc", "package.json", "package-lock.json", "README.md",
        "SOURCE_PROVENANCE.json", "contracts/document-intake.v1.json",
    ]
    for relative in runtime_required:
        if not (runtime_source / relative).is_file():
            raise BuildError(f"Required inactive runtime component is missing: {relative}")
    shutil.copytree(
        runtime_source,
        plugin_out / "agent-runtime/cloudflare/stockland-agent-runtime",
        ignore=shutil.ignore_patterns("node_modules", ".wrangler", ".dev.vars", ".env", ".env.*"),
    )

    # Preserve the exact root device-kit dependency resolution inside the upgrade.
    device_build_dependencies = plugin_out / "agent-runtime/build-dependencies/device-kit"
    copy_required(ROOT / "package.json", device_build_dependencies / "package.json")
    copy_required(ROOT / "package-lock.json", device_build_dependencies / "package-lock.json")

    # Load both agent planes from the same existing WordPress plugin.
    bootstrap = plugin_out / EXPECTED_PLUGIN
    bootstrap_text = bootstrap.read_text(encoding="utf-8")
    gateway_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-gateway.php';"
    developer_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-developer-agent-admin.php';"
    bridge_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-readonly-bridge.php';"
    if gateway_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(
            bootstrap_anchor,
            bootstrap_anchor + "\n" + gateway_include + "\n" + developer_include + "\n" + bridge_include,
        )
    elif developer_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(
            gateway_include, gateway_include + "\n" + developer_include,
        )
    if bridge_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(developer_include, developer_include + "\n" + bridge_include)
    if gateway_include not in bootstrap_text or developer_include not in bootstrap_text or bridge_include not in bootstrap_text:
        raise BuildError("Could not deterministically register both embedded agent components.")
    write_text(bootstrap, bootstrap_text)

    # Mount the Stockland Admin workbench in the existing standalone ERP shell.
    frontend = plugin_out / "includes/class-stockland-frontend.php"
    if not frontend.is_file():
        raise BuildError("The existing standalone ERP frontend file is missing.")
    frontend_text = frontend.read_text(encoding="utf-8")
    hook = "<?php do_action( 'stockland_erp_frontend_footer' ); ?>"
    if hook not in frontend_text:
        position = frontend_text.rfind("</body>")
        if position < 0:
            raise BuildError("The existing standalone ERP closing body marker is missing.")
        frontend_text = frontend_text[:position] + hook + "\n" + frontend_text[position:]
        write_text(frontend, frontend_text)

    branch = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME") or git_value(["branch", "--show-current"])
    commit = os.environ.get("STOCKLAND_OVERLAY_HEAD_SHA") or os.environ.get("GITHUB_SHA") or git_value(["rev-parse", "HEAD"])
    artifact_id = args.source_artifact_id or str(config.get("source_artifact_id", "owner-supplied-local-copy"))
    payload = {
        "schema_version": "1.0.0",
        "product": "Stockland Ethiopia ERP",
        "plugin_version": "16.2.18",
        "package_type": "installable_wordpress_plugin_upgrade",
        "upgrade_name": "Stockland integrated agent and technology upgrade",
        "source": {
            "artifact_repository": config.get("artifact_repository", "owner-supplied"),
            "artifact_id": artifact_id,
            "outer_artifact_sha256": config.get("outer_artifact_sha256"),
            "inner_installer_sha256": source_hash_before,
            "inner_installer_bytes": source_zip.stat().st_size,
            "immutable_input": True,
        },
        "overlay": {
            "repository": "aistockland-web/stockland-erp-16.2.18-agent-workbench",
            "branch": branch,
            "commit": commit,
            "build_identity": "stockland-agent-native-16.2.18",
        },
        "included_components": [
            "existing-stockland-erp-plugin-and-domain-services",
            "operational-specialist-gateway-and-role-scoped-chat-panel",
            "signed-aggregate-only-wordpress-report-read-bridge",
            "agent-configuration-room",
            "admin-developer-agent-control-surface",
            "openai-responses-provider-adapter-disabled-until-owner-configuration",
            "camera-barcode-qr-device-kit",
            "versioned-operational-agent-defaults-and-json-schema",
            "inactive-cloudflare-worker-workflow-companion-source",
            "lockfile-derived-software-bill-of-materials",
            "owner-configuration-and-rollback-guides",
        ],
        "authority": {
            "business_system_of_record": "existing Stockland WordPress/PHP/MySQL ERP",
            "daily_pos_release": "assigned Branch Manager remains final and sole business release approver",
            "pos_product_master_receiving": "separate workflows",
            "operational_agent_tiers": ["A0", "A1"],
            "generic_sql_or_crud": False,
            "business_posting_by_agent": False,
        },
        "activation": {
            "provider_enabled_by_default": False,
            "developer_runner_connected_by_default": False,
            "external_worker_deployed": False,
            "cloudflare_resources_provisioned": False,
            "secrets_included": False,
        },
        "file_inventory": inventory(plugin_out),
        "notice": "New additive upgrade identity. It is not byte-identical to, and does not replace, the immutable Owner source installer.",
    }
    write_text(plugin_out / MANIFEST_NAME, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    write_text(plugin_out / SBOM_NAME, json.dumps(build_sbom(ROOT, runtime_source), indent=2, sort_keys=True) + "\n")
    write_text(
        plugin_out / OWNER_CONFIG_NAME,
        """# Owner configuration — Stockland ERP 16.2.18 integrated agent layer

This installed upgrade is inactive for remote AI execution until the Owner configures the relevant items. Never paste a secret into this document, Git, an issue, an audit note or a chat transcript.

## Operational agent provider
- The existing Agent Gateway and specialist panel ship in the ERP plugin. The OpenAI Responses provider is disabled by default.
- Configure provider/model settings only through the supported server-side configuration contract after reviewing the provider class. Store the API key as a server-side secret, never as a WordPress option or browser setting.
- The current agent set is limited to five A0/A1 specialist profiles (General, Product Catalog, Inventory/Warehouse, Retail/Daily POS, Management) and the capabilities actually registered in the gateway. This is not a claim that finance, HR/payroll, procurement or receiving agent operations have been implemented.
- Provider execution must remain disabled until Owner-controlled model/key settings and privacy/retention review are complete. The build performs no provider API calls.

## Signed ERP report-read bridge
1. Create a dedicated WordPress service user. Do not reuse Owner, Management, Auditor, Branch Manager or a general employee account.
2. Give it an active Stockland ERP profile and a narrowly scoped branch/location assignment. Company-wide profiles are rejected by this bridge.
3. Assign the custom `stockland_use_agent_bridge` capability to that service user only. Do not add it to any existing WordPress role.
4. Create a revocable WordPress Application Password for the same user.
5. Configure the same high-entropy bridge HMAC secret separately as `STOCKLAND_AGENT_BRIDGE_SECRET` in WordPress server configuration (`wp-config.php`/environment) and `ERP_BRIDGE_HMAC_SECRET` in Cloudflare secret storage. Configure a distinct `AUTH_SECRET` for Worker ingress and store the Application Password in Worker secret storage.
6. Confirm the actual hosting path supports authenticated HTTPS server-to-server REST requests and preserves the `Authorization` header. If it does not, leave the bridge inactive; do not disable host protections.
7. Re-check official Cloudflare documentation, account inventory and free-plan resource limits before creating a separate D1 database and Workflow binding. Do not reuse the asset-only Worker `erp`.

Only `ERP_REPORT_READ` is connected. The endpoint delegates to existing Stockland dashboard analytics, applies existing user/location scope and returns aggregate-only fields. The Worker has no MySQL connection. D1 holds opaque execution metadata only. No secret, user, password, D1 database, Workflow resource or deployment is created by this installer.

## Developer Agent
- The Admin Developer Agent and Agent Configuration Room are part of the ERP user interface, but remote runner dispatch is disabled by default.
- The isolated GitHub Actions runner requires Owner-created repository-dispatch and callback secrets, with minimal repository scope. Do not use a live ERP filesystem, production DB or unrestricted token.
- Runner changes must remain repository branch commits and reviewable PRs. No in-app self-editing or direct production writes.

## Business controls
Agents cannot approve or post POS, receiving, inventory movement, transfer, adjustment, journal, payroll, payment or payout. Daily POS, Product Master and Receiving remain separate. The assigned Branch Manager is the final and sole Daily POS release approver.
""",
    )
    write_text(
        plugin_out / ROLLBACK_NAME,
        """# Rollback — Stockland ERP 16.2.18 integrated agent/technology upgrade

This package is an additive replacement of files inside the existing `stockland-erp-app` WordPress plugin directory. It preserves product identity 16.2.18. It does not run Cloudflare deployment, D1 migrations or business-data migrations.

## Before an authorized installation
1. Put the ERP in the approved maintenance window and stop concurrent releases/imports using the Owner's normal operating procedure.
2. Take a verified database backup and a byte-preserving backup of the current `wp-content/plugins/stockland-erp-app/` directory.
3. Record the current plugin file manifest/checksum, WordPress/PHP/database versions and current active plugin state.
4. Confirm the integrated package SHA-256 and matching build receipt, plus the exact source installer hash in the embedded manifest.
5. Confirm a tested restore path before applying the update.

## Rollback if health checks fail
1. Stop the upgrade process and keep the ERP out of normal use until consistency is confirmed.
2. Restore the previous `stockland-erp-app` plugin directory from the verified pre-upgrade backup, preserving the original folder name and ownership/permissions.
3. Restore the matching pre-upgrade database backup if any new Agent Configuration Room metadata or settings were saved after the upgrade. Do not restore a database snapshot over newer legitimate business operations without the Owner's recovery decision.
4. Reactivate the previous plugin through the normal WordPress/ERP administrator path and run the existing 16.2.18 setup-state, schema, audit-chain, branch/location, POS and stock/financial health checks.
5. Verify that the previous immutable installer/plugin file checksum is restored before reopening the ERP.
6. Record the incident, exact pre/post hashes and recovery result in the Owner-controlled change record.

## Remote companion
The Worker/Workflow source is included inactive. This package does not create D1/Workflow resources or apply remote migrations. If a later Owner-authorized activation exists, stop the Worker/Workflow first and preserve its opaque execution metadata under the separately approved retention/recovery plan. Do not delete metadata as a first-line rollback action.

No automated rollback or production installation is performed by the CI workflow.
""",
    )
    write_text(
        plugin_out / README_NAME,
        """# Stockland ERP 16.2.18 integrated agent/technology upgrade

This is an additive WordPress plugin upgrade built on the Owner-verified, immutable
Stockland ERP 16.2.18 source installer. It includes the operational agent panel,
Agent Configuration Room, Admin Developer Agent UI, typed gateway/provider
adapter, the signed aggregate-only ERP report-read bridge, JSON configuration and
locally bundled camera/barcode/QR device assets in the same ERP plugin.

The ERP's existing PHP/MySQL domain services, authorization, branch/location
scope, audit and ledgers remain authoritative. Operational agents are limited
to currently implemented read and non-posting draft capabilities. Daily POS,
Product Master and Receiving remain distinct. The Branch Manager remains the
final and sole Daily POS release approver.

The provider and remote Developer Agent runner are disabled until the Owner
configures their server-side credentials. No secrets are shipped. The remote
runner is an isolated engineering adapter; it does not edit a live installation.
The source-only Cloudflare Worker/Workflow companion is included in the same plugin under agent-runtime/ and remains inactive. No Cloudflare resource or production service is provisioned by this package.

Install only after the matching build receipt, checksum, compatibility matrix,
disposable installation/upgrade tests and rollback instructions have been
reviewed. Back up the target installation before applying an authorized upgrade.
""",
    )

    # Recompute inventory after adding the human-readable in-product upgrade note.
    payload["file_inventory"] = inventory(plugin_out)
    write_text(plugin_out / MANIFEST_NAME, json.dumps(payload, indent=2, sort_keys=True) + "\n")

    output_zip = output_dir / OUTPUT_NAME
    zip_plugin(plugin_out, output_zip)
    with zipfile.ZipFile(output_zip, "r") as built:
        validate_archive(built)
        names = set(built.namelist())
        def archive_path(relative: str) -> str:
            return PLUGIN_FOLDER + "/" + relative

        required = {
            archive_path(EXPECTED_PLUGIN),
            archive_path("includes/class-stockland-agent-gateway.php"),
            archive_path("includes/class-stockland-agent-openai-provider.php"),
            archive_path("includes/class-stockland-agent-readonly-bridge.php"),
            archive_path("includes/class-stockland-developer-agent-admin.php"),
            archive_path("assets/agent-panel.js"),
            archive_path("assets/admin-agent.js"),
            archive_path("assets/stockland-device-kit.min.js"),
            archive_path("includes/operational-agent.schema.json"),
            archive_path("includes/operational-agent-defaults.json"),
            archive_path(MANIFEST_NAME),
            archive_path(README_NAME),
            archive_path(SBOM_NAME),
            archive_path(OWNER_CONFIG_NAME),
            archive_path(ROLLBACK_NAME),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/src/index.js"),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/src/security.js"),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/src/workflow.js"),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/migrations/0001_agent_execution.sql"),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/migrations/0002_agent_execution_retention.sql"),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/contracts/document-intake.v1.json"),
            archive_path("agent-runtime/cloudflare/stockland-agent-runtime/SOURCE_PROVENANCE.json"),
        }
        missing = sorted(required - names)
        if missing:
            raise BuildError(f"Integrated upgrade archive is missing required components: {missing}")
        unexpected_root_files = sorted(name for name in names if not name.startswith(PLUGIN_FOLDER + "/"))
        if unexpected_root_files:
            raise BuildError(f"Integrated upgrade archive has files outside the existing plugin directory: {unexpected_root_files}")
        packaged_entry = built.read(archive_path(EXPECTED_PLUGIN)).decode("utf-8", errors="replace")
        if gateway_include not in packaged_entry or developer_include not in packaged_entry or bridge_include not in packaged_entry:
            raise BuildError("Packaged bootstrap does not load all embedded agent planes.")
        packaged_frontend = built.read(archive_path("includes/class-stockland-frontend.php")).decode("utf-8", errors="replace")
        if hook not in packaged_frontend:
            raise BuildError("Packaged standalone ERP frontend does not mount the Admin workbench.")

    output_hash = sha256_file(output_zip)
    sidecar = output_dir / (OUTPUT_NAME + ".sha256")
    write_text(sidecar, f"{output_hash}  {OUTPUT_NAME}\n")
    receipt = {
        "status": "BUILD_CREATED_NOT_RELEASE_ACCEPTED",
        "plugin_version": "16.2.18",
        "source_installer_sha256": source_hash_before,
        "source_artifact_id": artifact_id,
        "workbench_commit": commit,
        "workbench_branch": branch,
        "upgrade_zip": OUTPUT_NAME,
        "upgrade_sha256": output_hash,
        "upgrade_bytes": output_zip.stat().st_size,
        "zip_crc": "PASS",
        "embedded_manifest": "PASS",
        "required_agent_components": "PASS",
        "production_install_or_deployment": "NOT RUN",
    }
    write_text(output_dir / "STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json", json.dumps(receipt, indent=2, sort_keys=True) + "\n")

    source_hash_after = sha256_file(source_zip)
    if not hmac.compare_digest(source_hash_before, source_hash_after):
        raise BuildError("Protected source installer changed during build; investigate immediately.")

    print(json.dumps(receipt, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BuildError as exc:
        print(f"BUILD BLOCKED: {exc}", file=sys.stderr)
        raise SystemExit(3)
