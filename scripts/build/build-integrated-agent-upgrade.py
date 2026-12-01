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


MANAGEMENT_INTELLIGENCE_UI_CSS = r"""/* Stockland ERP 16.2.18 — Management Intelligence responsive workspace. */
#stockland-app .sl-management-intelligence{min-width:0;width:100%}
#stockland-app .sl-management-intelligence .sl-dashboard-workspace-grid{grid-template-columns:minmax(0,1fr) minmax(275px,320px);gap:14px;align-items:start}
#stockland-app .sl-management-intelligence .sl-dashboard-main,
#stockland-app .sl-management-intelligence .sl-dashboard-side{min-width:0;align-content:start}
#stockland-app .sl-management-intelligence .sl-dashboard-chart-grid{grid-template-columns:minmax(0,1.2fr) minmax(0,.92fr);gap:12px;align-items:stretch}
#stockland-app .sl-management-intelligence .sl-dashboard-quick-grid{grid-template-columns:minmax(0,1fr);gap:8px;padding:12px}
#stockland-app .sl-management-intelligence .sl-dashboard-action{grid-template-columns:32px minmax(0,1fr) 12px;min-height:70px;align-items:center;gap:9px;padding:11px}
#stockland-app .sl-management-intelligence .sl-dashboard-action .sl-control-arrow{display:block;align-self:center;color:#8297ad;font-size:15px}
#stockland-app .sl-management-intelligence .sl-dashboard-action b{font-size:10px;line-height:1.35}
#stockland-app .sl-management-intelligence .sl-dashboard-action small{font-size:9px;line-height:1.4}
#stockland-app .sl-management-intelligence .sl-dashboard-side>.sl-dashboard-card{min-width:0;height:auto}
#stockland-app .sl-management-intelligence #slMiSocial{min-width:0}
#stockland-app .sl-management-intelligence #slMiSocialBody{min-width:0;padding:14px}
#stockland-app .sl-management-intelligence #slMiSocialBody .sl-hrlc-social-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
#stockland-app .sl-management-intelligence #slMiSocialBody .sl-hrlc-social-card{min-width:0;overflow-wrap:anywhere}
@media(max-width:1199.98px){
 #stockland-app .sl-management-intelligence .sl-dashboard-workspace-grid{grid-template-columns:minmax(0,1fr);gap:12px}
 #stockland-app .sl-management-intelligence .sl-dashboard-side{grid-template-columns:repeat(2,minmax(0,1fr));align-items:start}
 #stockland-app .sl-management-intelligence .sl-dashboard-quick-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:767px){
 #stockland-app .sl-management-intelligence .sl-dashboard-workspace-grid{grid-template-columns:minmax(0,1fr)}
 #stockland-app .sl-management-intelligence .sl-dashboard-side{grid-template-columns:minmax(0,1fr)}
 #stockland-app .sl-management-intelligence .sl-dashboard-chart-grid{grid-template-columns:minmax(0,1fr)}
 #stockland-app .sl-management-intelligence .sl-dashboard-chart-grid>.sl-dashboard-card{height:auto;min-width:0}
 #stockland-app .sl-management-intelligence .sl-dashboard-quick-grid{grid-template-columns:minmax(0,1fr);padding:10px}
 #stockland-app .sl-management-intelligence .sl-dashboard-action{min-height:64px}
 #stockland-app .sl-management-intelligence .sl-dashboard-head-actions{justify-content:flex-start}
 #stockland-app .sl-management-intelligence #slDashboardTransactions .sl-responsive-cards{min-width:0!important;width:100%!important}
 #stockland-app .sl-management-intelligence #slMiSocialBody{padding:10px}
 #stockland-app .sl-management-intelligence #slMiSocialBody .sl-hrlc-social-grid{grid-template-columns:minmax(0,1fr)}
}
@media(max-width:390px){
 #stockland-app .sl-management-intelligence>.sl-dashboard-kpis{grid-template-columns:minmax(0,1fr)}
 #stockland-app .sl-management-intelligence .sl-dashboard-action{grid-template-columns:30px minmax(0,1fr) 10px;padding:9px}
 #stockland-app .sl-management-intelligence .sl-dashboard-kpi-card{min-width:0}
}"""


def normalize_css(source: str) -> str:
    """Match Stockland's established deterministic 16.2.x CSS bundle normalizer."""
    value = re.sub(r"/\*[\s\S]*?\*/", " ", source)
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(r"\s*([{}:;,])\s*", r"\1", value)
    return value.replace(";}", "}")


def apply_management_intelligence_presentation(plugin_root: Path) -> dict:
    """Apply the isolated Management Intelligence layout correction to the copied plugin only."""
    assets = plugin_root / "assets"
    css_root = assets / "css"
    module_manifest_path = css_root / "modules.json"
    module_path = css_root / "14-table-holders-legacy-colors.css"
    app_css_path = assets / "app.css"
    min_css_path = assets / "app.min.css"
    if not all(path.is_file() for path in (module_manifest_path, module_path, app_css_path, min_css_path)):
        raise BuildError("Management Intelligence presentation patch requires the complete ordered CSS source bundle.")

    module_manifest = read_json(module_manifest_path)
    modules = module_manifest.get("modules")
    if module_manifest.get("release") != "16.2.18" or not isinstance(modules, list):
        raise BuildError("Management Intelligence presentation patch requires the 16.2.18 ordered CSS module manifest.")
    module_names = [str(name) for name in modules]
    if module_names.count("14-table-holders-legacy-colors.css") != 1:
        raise BuildError("The expected final CSS source module must be present exactly once.")

    module_text = module_path.read_text(encoding="utf-8")
    marker = "/* Stockland ERP 16.2.18 — Management Intelligence responsive workspace. */"
    if marker in module_text:
        raise BuildError("Management Intelligence presentation patch marker already exists; refusing a duplicate application.")
    module_text = module_text.rstrip() + "\n\n" + MANAGEMENT_INTELLIGENCE_UI_CSS.strip() + "\n"
    write_text(module_path, module_text)

    ordered_chunks = []
    for name in module_names:
        path = css_root / name
        if not path.is_file():
            raise BuildError(f"CSS manifest references a missing source module: {name}")
        ordered_chunks.append(path.read_text(encoding="utf-8").strip())
    app_css = "\n\n".join(ordered_chunks) + "\n"
    app_min_css = normalize_css(app_css)
    write_text(app_css_path, app_css)
    write_text(min_css_path, app_min_css)

    if app_css_path.read_text(encoding="utf-8") != app_css:
        raise BuildError("Management Intelligence CSS rebuild did not persist app.css exactly.")
    if min_css_path.read_text(encoding="utf-8") != normalize_css(app_css):
        raise BuildError("Management Intelligence CSS rebuild did not preserve app.min.css normalization.")
    return {
        "status": "PASS",
        "scope": "presentation_only",
        "changed_source_module": "assets/css/14-table-holders-legacy-colors.css",
        "compiled_css": "assets/app.css",
        "minified_css": "assets/app.min.css",
        "ordered_module_count": len(module_names),
        "marker": marker,
    }





def build_sbom(root: Path) -> dict:
    packages = []
    lockfiles = [
        (
            "device-kit",
            root / "package-lock.json",
            "agent-runtime/build-dependencies/device-kit/package-lock.json",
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
        "notice": "Generated from the exact device-kit npm lockfile resolved for this build. License obligations still require review against upstream package metadata and bundled THIRD-PARTY-NOTICES.",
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
        "class-stockland-agent-provider-interface.php": plugin_out / "includes/class-stockland-agent-provider-interface.php",
        "class-stockland-agent-provider-config.php": plugin_out / "includes/class-stockland-agent-provider-config.php",
        "class-stockland-agent-attachment-intake.php": plugin_out / "includes/class-stockland-agent-attachment-intake.php",
        "class-stockland-agent-openai-provider.php": plugin_out / "includes/class-stockland-agent-openai-provider.php",
        "class-stockland-agent-ollama-provider.php": plugin_out / "includes/class-stockland-agent-ollama-provider.php",
        "class-stockland-agent-conversation-store.php": plugin_out / "includes/class-stockland-agent-conversation-store.php",
        "class-stockland-agent-registry-store.php": plugin_out / "includes/class-stockland-agent-registry-store.php",
        "class-stockland-server-automation.php": plugin_out / "includes/class-stockland-server-automation.php",
        "class-stockland-capacity.php": plugin_out / "includes/class-stockland-capacity.php",
        "class-stockland-developer-agent-admin.php": plugin_out / "includes/class-stockland-developer-agent-admin.php",
        "assets/agent-panel.js": plugin_out / "assets/agent-panel.js",
        "assets/agent-panel.css": plugin_out / "assets/agent-panel.css",
        "assets/admin-agent.js": plugin_out / "assets/admin-agent.js",
        "assets/admin-agent.css": plugin_out / "assets/admin-agent.css",
    }
    for source_rel, destination in overlay.items():
        copy_required(bridge / source_rel, destination)
    worker_source = bridge / "stockland-worker.php"
    worker_destination = plugin_out / "includes/cli/stockland-worker.php"
    worker_destination.parent.mkdir(parents=True, exist_ok=True)
    copy_required(worker_source, worker_destination)
    deployment_root = plugin_out / "deployment"
    deployment_files = {
        "systemd/README.md": ROOT / "deploy/systemd/README.md",
        "systemd/stockland-erp-worker.service": ROOT / "deploy/systemd/stockland-erp-worker.service",
        "systemd/install-worker.sh": ROOT / "deploy/systemd/install-worker.sh",
        "systemd/uninstall-worker.sh": ROOT / "deploy/systemd/uninstall-worker.sh",
        "php/stockland-fpm-pool.conf.example": ROOT / "deploy/php/stockland-fpm-pool.conf.example",
        "docs/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md": ROOT / "docs/operations/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md",
    }
    for relative, source in deployment_files.items():
        destination = deployment_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy_required(source, destination)
    deployment_root = plugin_out / "deployment"
    deployment_files = {
        "systemd/README.md": ROOT / "deploy/systemd/README.md",
        "systemd/stockland-erp-worker.service": ROOT / "deploy/systemd/stockland-erp-worker.service",
        "systemd/install-worker.sh": ROOT / "deploy/systemd/install-worker.sh",
        "systemd/uninstall-worker.sh": ROOT / "deploy/systemd/uninstall-worker.sh",
        "php/stockland-fpm-pool.conf.example": ROOT / "deploy/php/stockland-fpm-pool.conf.example",
        "docs/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md": ROOT / "docs/operations/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md",
    }
    for relative, source in deployment_files.items():
        destination = deployment_root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        copy_required(source, destination)
    copy_required(
        ROOT / "config/capabilities.json",
        plugin_out / "includes/capabilities.json",
    )
    copy_required(
        ROOT / "config/capability-contract.schema.json",
        plugin_out / "includes/capability-contract.schema.json",
    )
    copy_required(
        ROOT / "config/operational-agent.schema.json",
        plugin_out / "includes/operational-agent.schema.json",
    )
    copy_required(
        ROOT / "config/operational-agent-defaults.json",
        plugin_out / "includes/operational-agent-defaults.json",
    )
    copy_required(
        ROOT / "config/operational-agent-registry.v2.schema.json",
        plugin_out / "includes/operational-agent-registry.v2.schema.json",
    )
    copy_required(
        ROOT / "config/providers.json",
        plugin_out / "includes/providers.json",
    )
    copy_required(
        ROOT / "build/stockland-device-kit.min.js",
        plugin_out / "assets/stockland-device-kit.min.js",
    )
    notices = bridge / "assets/vendor/THIRD-PARTY-NOTICES.txt"
    if notices.is_file():
        copy_required(notices, plugin_out / "assets/vendor/THIRD-PARTY-NOTICES.txt")

    import_controller = plugin_out / "includes/rest/class-rest-import-v16.php"
    import_text = import_controller.read_text(encoding="utf-8")
    if "const DAILY_CHUNK   = 50;" not in import_text or "const PRODUCT_CHUNK = 100;" not in import_text:
        raise BuildError("The immutable 16.2.18 shared-host import chunks must remain 50 Daily POS / 100 Product Master rows.")

    daily_stage_anchor = "\t\t\t// Upload never counts as approval and must not mark the device CONNECTED."
    if import_text.count(daily_stage_anchor) != 1:
        raise BuildError("Daily POS staging event anchor changed; inspect the exact 16.2.18 importer.")
    import_text = import_text.replace(
        daily_stage_anchor,
        "\t\t\tStockland_Server_Automation::record_event( 'daily_pos_staged', array( 'job_id' => $job_id, 'location_id' => $branch, 'status' => $job_status, 'import_type' => 'DAILY_SALES' ) );\n" + daily_stage_anchor,
    )

    product_stage_anchor = "Product Master preview commit failed.' );\n\t\t\t}return rest_ensure_response("
    if import_text.count(product_stage_anchor) != 1:
        raise BuildError("Product Master staging event anchor changed; inspect the exact 16.2.18 importer.")
    import_text = import_text.replace(
        product_stage_anchor,
        "Product Master preview commit failed.' );\n\t\t\t}\n\t\t\tStockland_Server_Automation::record_event( 'product_master_staged', array( 'job_id' => $job_id, 'status' => $errors ? 'ERROR' : 'PREVIEW', 'import_type' => 'PRODUCT_MASTER' ) );\n\t\t\treturn rest_ensure_response(",
    )

    daily_start = import_text.find("public function daily_commit(")
    daily_end = import_text.find("public function daily_edit_row(", daily_start + 1)
    if daily_start < 0 or daily_end < 0:
        raise BuildError("Could not isolate the existing Daily POS final-release method.")
    daily_method = import_text[daily_start:daily_end]
    daily_commit_anchor = "\t\t\t$source_sync_ok = true;"
    if daily_method.count(daily_commit_anchor) != 2:
        raise BuildError("The two verified Daily POS commit branches changed; inspect before installing event hooks.")
    daily_method = daily_method.replace(
        daily_commit_anchor,
        "\t\t\tif ( 'POSTED' === (string) ( $verify['status'] ?? '' ) ) { Stockland_Server_Automation::record_event( 'daily_pos_released', array( 'job_id' => $id, 'location_id' => absint( $job['branch_location_id'] ), 'status' => 'POSTED', 'import_type' => 'DAILY_SALES' ) ); }\n" + daily_commit_anchor,
    )
    import_text = import_text[:daily_start] + daily_method + import_text[daily_end:]

    product_commit_anchor = "Product Master import commit failed.' );\n\t\t\t}delete_transient( $lock_key );"
    if import_text.count(product_commit_anchor) != 1:
        raise BuildError("Product Master commit event anchor changed; inspect the exact 16.2.18 importer.")
    import_text = import_text.replace(
        product_commit_anchor,
        "Product Master import commit failed.' );\n\t\t\t}\n\t\t\tif ( 'POSTED' === (string) $status ) { Stockland_Server_Automation::record_event( 'product_master_imported', array( 'job_id' => $job_id, 'status' => 'POSTED', 'import_type' => 'PRODUCT_MASTER' ) ); }\n\t\t\tdelete_transient( $lock_key );",
    )
    write_text(import_controller, import_text)

    management_intelligence_ui = apply_management_intelligence_presentation(plugin_out)

    # Preserve the exact root device-kit dependency resolution inside the upgrade.
    device_build_dependencies = plugin_out / "agent-runtime/build-dependencies/device-kit"
    copy_required(ROOT / "package.json", device_build_dependencies / "package.json")
    copy_required(ROOT / "package-lock.json", device_build_dependencies / "package-lock.json")

    # Load both agent planes from the same existing WordPress plugin.
    bootstrap = plugin_out / EXPECTED_PLUGIN
    bootstrap_text = bootstrap.read_text(encoding="utf-8")
    gateway_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-gateway.php';"
    developer_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-developer-agent-admin.php';"
    automation_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';"
    if gateway_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(
            bootstrap_anchor,
            bootstrap_anchor + "\n" + gateway_include + "\n" + developer_include + "\n" + automation_include,
        )
    elif developer_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(
            gateway_include, gateway_include + "\n" + developer_include,
        )
    if automation_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(developer_include, developer_include + "\n" + automation_include)
    if gateway_include not in bootstrap_text or developer_include not in bootstrap_text or automation_include not in bootstrap_text:
        raise BuildError("Could not deterministically register both ERP agent planes and native PHP automation.")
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
            "same-host-supervised-php-cli-worker-with-durable-mysql-queue",
            "native-wordpress-cron-and-request-fallbacks",
            "full-standard-and-compact-erp-capacity-profiles",
            "local-no-cloud-key-ollama-provider-adapter",
            "native-php-internal-import-event-triggers-and-signed-hmac-trigger",
            "bounded-memory-and-import-chunk-controls",
            "agent-configuration-room",
            "admin-developer-agent-control-surface",
            "replaceable-openai-responses-and-local-ollama-provider-adapters",
            "camera-barcode-qr-device-kit",
            "replaceable-operational-agent-registry-v2-import-diff-rollback",
            "management-intelligence-responsive-presentation-overlay",
            "typed-versioned-permission-aware-capability-registry",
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
            "server_automation": "SAME_HOST_SYSTEMD_PHP_CLI_WORKER_WITH_DURABLE_MYSQL_QUEUE",
            "same_host_worker_installable": True,
            "worker_supervision": "systemd",
            "external_scheduler_required_for_quiet_site": False,
            "local_worker_must_be_installed_for_quiet_site_execution": True,
            "unattended_without_any_http_request": True,
            "autonomous_clock_without_a_real_php_process": False,
            "secrets_included": False,
        },
        "hosting_model": {
            "target": "SELF_MANAGED_LINUX_WORDPRESS_PHP_MYSQL_SERVER",
            "execution": "LOCAL_SYSTEMD_PHP_CLI_WORKER_WITH_WP_CRON_AND_REQUEST_FALLBACK",
            "browser_scheduler": False,
            "wp_cron_loopback_dependency": False,
            "external_cron_or_n8n_dependency": False,
            "same_host_systemd_worker": True,
            "capacity_profile_default": "full",
            "daily_pos_chunk_rows": 5000,
            "product_master_chunk_rows": 10000,
            "maximum_import_rows": 1000000,
            "maximum_upload_bytes": 536870912,
            "agent_business_posting": False,
        },
        "file_inventory": inventory(plugin_out),
        "notice": "New additive upgrade identity. It is not byte-identical to, and does not replace, the immutable Owner source installer.",
    }
    write_text(plugin_out / MANIFEST_NAME, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    write_text(plugin_out / SBOM_NAME, json.dumps(build_sbom(ROOT), indent=2, sort_keys=True) + "\n")
    write_text(
        plugin_out / OWNER_CONFIG_NAME,
        "# Owner configuration — Stockland ERP 16.2.18 full-capacity agent runtime\n\nThis is an additive upgrade to the immutable Stockland ERP 16.2.18 source installer. WordPress/PHP/MySQL remains the business system of record. Queue state, leases and idempotency records remain in the same ERP database.\n\n## Server-side execution\n\n- A PHP CLI worker runs on the same Linux host as WordPress and MySQL. It loads the existing wp-load.php and drains the durable MySQL queue.\n- systemd supervises the worker and restarts it after failures. Install it with deployment/systemd/install-worker.sh; uninstalling it does not delete queued work.\n- WordPress Cron and ordinary PHP requests remain fallback execution paths, not the primary unattended scheduler.\n- Jobs have unique idempotency keys, atomic claims, expiring leases, bounded payloads, retry/backoff, completion records and dead-letter state.\n- Four ERP import events are queued only after their existing transaction: Daily POS staged, Daily POS released only after verified POSTED, Product Master staged and Product Master imported only after POSTED. Event listeners run through trusted PHP hooks; they do not approve or post business data.\n- Only source-registered PHP handlers can execute. JSON profiles and model output cannot register executable code.\n\n## Full capacity profile\n\nThe default full profile uses 5,000 Daily POS rows and 10,000 Product Master rows per chunk, up to 1,000,000 import rows and 512 MiB per upload, up to 50 queue jobs and a 30-second tick budget. The CLI worker requests memory_limit=-1 and no execution timeout. The physical host, OS/cgroup and database remain the real resource limits.\n\n## Provider independence\n\nOpenAI Responses is optional and requires Owner-managed server-side credentials. The local ollama_local adapter uses an OpenAI-compatible endpoint on 127.0.0.1:11434, requires no cloud API key and cannot connect to public or remote addresses. Text and function calling are supported by the local adapter. Image input is opt-in through STOCKLAND_OLLAMA_VISION_ENABLED=1 and must be validated against the selected model. Document, spreadsheet, audio, voice and video are not advertised by the local adapter.\n\nThe Ollama engine is MIT licensed; each model weight's license and usage terms are separate. Provider adapters can be replaced through the PHP interface without rewriting Stockland domain services.\n\n## Business authority\n\nDaily POS remains released only by the assigned Branch Manager. Product Master and Receiving remain separate workflows. Operational tools remain limited to implemented A0/A1 read, preview and proposal capabilities. No provider secret is included.\n",
    )
    write_text(
        plugin_out / ROLLBACK_NAME,
        "# Rollback — Stockland ERP 16.2.18 integrated agent/runtime upgrade\n\nThis additive plugin update preserves the ERP product identity 16.2.18 and does not modify the immutable Master Installer source archive.\n\n## Before installation\n1. Back up the current plugin directory and database, including options, conversation, registry and automation queue tables.\n2. Record the current plugin manifest/checksum, PHP/database versions and worker service state.\n3. Verify the upgrade ZIP checksum, embedded manifest, SBOM and immutable source installer SHA.\n4. Confirm the restore path before applying the update.\n\n## Rollback\n1. Stop the same-host worker first: sudo systemctl disable --now stockland-erp-worker.service.\n2. Restore the previous stockland-erp-app plugin directory.\n3. Restore the paired database backup only if required by the recovery plan; do not overwrite legitimate later business transactions.\n4. Verify setup state, schema, audit chain, branch/location scope, POS, inventory and financial health.\n5. Confirm the previous plugin checksum.\n6. If the old plugin is restored, remove the new service with deployment/systemd/uninstall-worker.sh. The service removal does not delete queue records.\n\nNo external queue, Oracle, n8n, Cloudflare or second database must be removed.\n",
    )
    write_text(
        plugin_out / README_NAME,
        "# Stockland ERP 16.2.18 integrated agent and full-capacity runtime\n\nThis is an additive plugin upgrade for the existing Stockland ERP 16.2.18 application. It is not a replacement Master Installer and does not alter the protected source ZIP.\n\n## Immutable base identity\n\n- In-repository Master Installer SHA-256: 22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6.\n- ERP delivery lineage: commit 471bfc55a4100b2b3fe330de305c50e3f3941515.\n- The builder validates the source SHA before and after producing the additive overlay.\n\n## Included runtime\n\n- ERP-native operational assistant gateway, versioned capability contracts, configurable agent registry v2 and persistent per-user conversation archive.\n- Replaceable provider interface, optional OpenAI Responses adapter and same-host local Ollama adapter.\n- Validated request-scoped document/image/audio/video intake; each provider advertises only its implemented modality support.\n- Durable MySQL automation queue, idempotent jobs, expiring leases, exponential retries, dead-letter state, signed trigger replay protection and post-commit ERP event dispatch.\n- Same-host PHP CLI worker plus systemd service/install/uninstall files. The worker is the primary unattended execution process. WordPress Cron and ordinary ERP PHP requests remain fallbacks.\n- Full/standard/compact capacity profiles, Management Intelligence presentation update and camera/barcode/QR assets.\n\n## Capacity and same-host worker\n\nThe default full profile uses 5,000 Daily POS rows and 10,000 Product Master rows per chunk; the import ceiling is 1,000,000 rows and 512 MiB. The CLI worker can request unlimited PHP memory (memory_limit=-1); the OS and physical hardware remain the real resource limits. The PHP-FPM pool example starts at 1 GiB per request and must be scaled to the actual host and worker count.\n\nTo install the systemd worker after the plugin is installed, use deployment/systemd/README.md and deployment/systemd/install-worker.sh. Without this worker, WP-Cron and request fallbacks do not guarantee scheduled execution while the site is idle.\n\n## Provider options\n\nThe local Ollama adapter can run without a cloud API key at http://127.0.0.1:11434/v1/responses. It is optional and disabled until the Owner configures the provider and installed model. Ollama's engine license is MIT; each selected model has its own license and usage terms. The cloud adapter remains replaceable and is not required by the ERP.\n\n## Business authority and scope\n\nWordPress/PHP/MySQL remains the system of record. Operational tools are limited to the currently registered Stockland A0/A1 capabilities. The Agent Configuration Room can import, preview, replace and roll back named profiles, but it cannot invent missing business services. The assigned Branch Manager remains the final and sole Daily POS release approver. Daily POS, Product Master and Receiving remain separate workflows.\n\nNo agent or worker has generic SQL/CRUD access, and no agent can bypass Stockland role/location checks, audit or maker/checker controls. The model provider is not active until configured with a supported local model or server-side provider credentials.\n",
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
            archive_path("includes/class-stockland-agent-provider-interface.php"),
            archive_path("includes/class-stockland-agent-provider-config.php"),
            archive_path("includes/class-stockland-agent-attachment-intake.php"),
            archive_path("includes/class-stockland-agent-openai-provider.php"),
            archive_path("includes/class-stockland-agent-ollama-provider.php"),
            archive_path("includes/class-stockland-agent-conversation-store.php"),
            archive_path("includes/class-stockland-agent-registry-store.php"),
            archive_path("includes/operational-agent-registry.v2.schema.json"),
            archive_path("includes/providers.json"),
            archive_path("includes/class-stockland-server-automation.php"),
            archive_path("includes/class-stockland-capacity.php"),
            archive_path("includes/cli/stockland-worker.php"),
            archive_path("deployment/systemd/README.md"),
            archive_path("deployment/systemd/stockland-erp-worker.service"),
            archive_path("deployment/systemd/install-worker.sh"),
            archive_path("deployment/systemd/uninstall-worker.sh"),
            archive_path("deployment/php/stockland-fpm-pool.conf.example"),
            archive_path("deployment/docs/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md"),
            archive_path("deployment/systemd/README.md"),
            archive_path("deployment/systemd/stockland-erp-worker.service"),
            archive_path("deployment/systemd/install-worker.sh"),
            archive_path("deployment/systemd/uninstall-worker.sh"),
            archive_path("deployment/php/stockland-fpm-pool.conf.example"),
            archive_path("includes/class-stockland-developer-agent-admin.php"),
            archive_path("assets/agent-panel.js"),
            archive_path("assets/admin-agent.js"),
            archive_path("assets/stockland-device-kit.min.js"),
            archive_path("includes/operational-agent.schema.json"),
            archive_path("includes/capabilities.json"),
            archive_path("includes/capability-contract.schema.json"),
            archive_path("includes/operational-agent-defaults.json"),
            archive_path(MANIFEST_NAME),
            archive_path(README_NAME),
            archive_path(SBOM_NAME),
            archive_path(OWNER_CONFIG_NAME),
            archive_path(ROLLBACK_NAME),
        }
        missing = sorted(required - names)
        if missing:
            raise BuildError(f"Integrated upgrade archive is missing required components: {missing}")
        unexpected_root_files = sorted(name for name in names if not name.startswith(PLUGIN_FOLDER + "/"))
        if unexpected_root_files:
            raise BuildError(f"Integrated upgrade archive has files outside the existing plugin directory: {unexpected_root_files}")
        packaged_entry = built.read(archive_path(EXPECTED_PLUGIN)).decode("utf-8", errors="replace")
        automation_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';"
        if gateway_include not in packaged_entry or developer_include not in packaged_entry or automation_include not in packaged_entry:
            raise BuildError("Packaged bootstrap does not load both agent planes and native PHP automation.")
        packaged_automation = built.read(archive_path("includes/class-stockland-server-automation.php")).decode("utf-8", errors="replace")
        for marker in ("WORDPRESS_MYSQL_DURABLE_QUEUE", "enqueue_task(", "claim_job(", "finish_job(", "verify_signed_trigger"):
            if marker not in packaged_automation:
                raise BuildError("Packaged durable automation contract is missing: " + marker)
        packaged_worker = built.read(archive_path("includes/cli/stockland-worker.php")).decode("utf-8", errors="replace")
        if "SUPERVISED_PHP_CLI_WORKER" not in packaged_worker or "STOCKLAND_WP_ROOT" not in packaged_worker:
            raise BuildError("Packaged same-host supervised PHP CLI worker is missing its runtime contract.")
        packaged_ollama = built.read(archive_path("includes/class-stockland-agent-ollama-provider.php")).decode("utf-8", errors="replace")
        if "Stockland_Agent_Ollama_Responses_Provider" not in packaged_ollama:
            raise BuildError("Packaged local Ollama provider adapter is missing.")
        installer_service = built.read(archive_path("deployment/systemd/install-worker.sh")).decode("utf-8", errors="replace")
        if "systemctl enable --now stockland-erp-worker.service" not in installer_service:
            raise BuildError("Packaged same-host worker installer does not enable the service.")
        packaged_unit = built.read(archive_path("deployment/systemd/stockland-erp-worker.service")).decode("utf-8", errors="replace")
        if "Restart=always" not in packaged_unit or "stockland-worker.php --daemon" not in packaged_unit:
            raise BuildError("Packaged systemd unit does not supervise the durable PHP worker.")
        packaged_fpm = built.read(archive_path("deployment/php/stockland-fpm-pool.conf.example")).decode("utf-8", errors="replace")
        if "memory_limit" not in packaged_fpm or "upload_max_filesize" not in packaged_fpm:
            raise BuildError("Packaged PHP-FPM capacity example is incomplete.")
        packaged_capacity = built.read(archive_path("includes/class-stockland-capacity.php")).decode("utf-8", errors="replace")
        if "const DEFAULT = 'full';" not in packaged_capacity or "512 * 1024 * 1024" not in packaged_capacity:
            raise BuildError("Packaged full-capacity ERP profile is missing or misconfigured.")
        registry_defaults = json.loads(built.read(archive_path("includes/operational-agent-defaults.json")).decode("utf-8"))
        registry_schema = json.loads(built.read(archive_path("includes/operational-agent-registry.v2.schema.json")).decode("utf-8"))
        packaged_registry_store = built.read(archive_path("includes/class-stockland-agent-registry-store.php")).decode("utf-8", errors="replace")
        packaged_admin = built.read(archive_path("includes/class-stockland-developer-agent-admin.php")).decode("utf-8", errors="replace")
        packaged_gateway_for_registry = built.read(archive_path("includes/class-stockland-agent-gateway.php")).decode("utf-8", errors="replace")
        if registry_defaults.get("schema_version") != "2.0.0" or registry_defaults.get("profiles") != []:
            raise BuildError("Operational-agent defaults must be an empty v2 registry; specialist profiles are Owner-imported.")
        if registry_schema.get("$id") != "urn:stockland:operational-agent-registry:v2":
            raise BuildError("The packaged replaceable operational-agent registry v2 schema is missing.")
        for marker in ("public static function preview(", "public static function replace(", "public static function rollback(", "public static function history()"):
            if marker not in packaged_registry_store:
                raise BuildError("The packaged agent registry lacks replacement/rollback behavior: " + marker)
        for marker in ("public function get_agent_registry()", "public function preview_agent_registry(", "public function replace_agent_registry(", "public function rollback_agent_registry("):
            if marker not in packaged_admin:
                raise BuildError("The packaged Owner Configuration Room lacks registry APIs: " + marker)
        if "class-stockland-agent-registry-store.php" not in packaged_gateway_for_registry:
            raise BuildError("The packaged Gateway does not load the Owner-replaceable agent registry.")

        packaged_modules = json.loads(built.read(archive_path("assets/css/modules.json")).decode("utf-8"))
        packaged_module_names = packaged_modules.get("modules", [])
        packaged_css_chunks = [
            built.read(archive_path("assets/css/" + name)).decode("utf-8").strip()
            for name in packaged_module_names
        ]
        packaged_app_css = "\n\n".join(packaged_css_chunks) + "\n"
        packaged_app_min_css = normalize_css(packaged_app_css)
        if built.read(archive_path("assets/app.css")).decode("utf-8") != packaged_app_css:
            raise BuildError("Packaged app.css does not match its ordered source modules.")
        if built.read(archive_path("assets/app.min.css")).decode("utf-8") != packaged_app_min_css:
            raise BuildError("Packaged app.min.css does not match deterministic source normalization.")
        mi_module = built.read(archive_path("assets/css/14-table-holders-legacy-colors.css")).decode("utf-8")
        for selector in (
            ".sl-management-intelligence .sl-dashboard-quick-grid",
            ".sl-management-intelligence .sl-dashboard-chart-grid",
            "@media(max-width:767px)",
            "@media(max-width:390px)",
        ):
            if selector not in mi_module:
                raise BuildError("Packaged Management Intelligence responsive CSS is missing: " + selector)

        if any("agent-runtime/cloudflare/" in name for name in names):
            raise BuildError("Provider-specific Cloudflare runtime must not be shipped in the InfinityFree 16.2.18 installer.")
        capability_manifest = json.loads(built.read(archive_path("includes/capabilities.json")).decode("utf-8"))
        capability_schema = json.loads(built.read(archive_path("includes/capability-contract.schema.json")).decode("utf-8"))
        if capability_manifest.get("catalogue_version") != "1.0.0" or len(capability_manifest.get("capabilities", [])) != 14:
            raise BuildError("Packaged capability registry is not the expected fourteen-capability 16.2.18 catalogue.")
        if capability_schema.get("title") != "Stockland ERP Agent Capability Contract":
            raise BuildError("Packaged capability contract schema is missing or has an unexpected identity.")
        required_contract_fields = {
            "contract_version", "domain", "description", "runtime_binding", "enabled", "action_tier",
            "scope", "permission_contract", "output_schema", "error_contract", "autonomy",
            "transaction_contract", "idempotency", "retry_contract", "timeout_contract",
            "rate_limit_contract", "audit_contract", "test_vectors", "compatibility", "rollback", "contract_status",
        }
        names_seen = set()
        for capability in capability_manifest["capabilities"]:
            name = capability.get("name")
            if not isinstance(name, str) or name in names_seen:
                raise BuildError("Capability registry contains a duplicate or invalid capability name.")
            names_seen.add(name)
            if not required_contract_fields.issubset(capability):
                raise BuildError("Capability registry entry is missing a required contract field: " + str(name))
            if capability.get("permission_contract", {}).get("client_can_override") is not False or capability.get("permission_contract", {}).get("model_can_supply_identity_or_branch") is not False:
                raise BuildError("Capability registry permits an untrusted caller to supply authority: " + name)
            if capability.get("autonomy", {}).get("material_business_commit") is not False:
                raise BuildError("Current A0/A1 capability unexpectedly permits business posting: " + name)
            if capability.get("timeout_contract", {}).get("readiness") != "GAP_RECORDED_NOT_CLOSED":
                raise BuildError("Capability timeout readiness is misrepresented: " + name)
        packaged_gateway = built.read(archive_path("includes/class-stockland-agent-gateway.php")).decode("utf-8", errors="replace")
        for marker in ("private function capability_registry()", "private function registered_capability_names()", "private function capability_input_matches_schema( $name, $arguments )", "private function capability_output_matches_schema( $name, $data )"):
            if marker not in packaged_gateway:
                raise BuildError("Packaged Gateway does not implement the required registry contract: " + marker)
        expected_capabilities = {
            "stockland_product_search",
            "stockland_inventory_get_stock",
            "stockland_pos_list_import_jobs",
            "stockland_pos_get_import_job",
            "stockland_management_dashboard",
            "stockland_agent_prepare_workflow_brief",
            "stockland_pos_preview_daily_sales",
            "stockland_supplier_search",
            "stockland_purchase_orders_list",
            "stockland_purchase_order_get",
            "stockland_purchase_order_prepare_create",
            "stockland_purchase_order_prepare_submit",
            "stockland_purchase_order_prepare_approve",
            "stockland_purchase_order_prepare_receive",
        }
        if names_seen != expected_capabilities:
            raise BuildError("Capability registry has missing or unapproved 16.2.18 capability names.")
        preview_contract = next(
            item for item in capability_manifest["capabilities"]
            if item.get("name") == "stockland_pos_preview_daily_sales"
        )
        if preview_contract.get("runtime_binding") != "ui_action":
            raise BuildError("Daily POS preview must remain a UI action, not a model-callable tool.")
        packaged_mi_css = built.read(archive_path("assets/css/14-table-holders-legacy-colors.css")).decode("utf-8", errors="replace")
        for marker in (
            "Stockland ERP 16.2.18 — Management Intelligence responsive workspace.",
            ".sl-management-intelligence .sl-dashboard-workspace-grid",
            ".sl-management-intelligence .sl-dashboard-chart-grid",
            "@media(max-width:767px)",
        ):
            if marker not in packaged_mi_css:
                raise BuildError("Packaged Management Intelligence presentation fix is missing: " + marker)

        packaged_frontend = built.read(archive_path("includes/class-stockland-frontend.php")).decode("utf-8", errors="replace")
        if hook not in packaged_frontend:
            raise BuildError("Packaged standalone ERP frontend does not mount the Admin workbench.")

    output_hash = sha256_file(output_zip)
    sidecar = output_dir / (OUTPUT_NAME + ".sha256")
    write_text(sidecar, f"{output_hash}  {OUTPUT_NAME}\n")
    receipt = {
        "status": "BUILD_CREATED_NOT_RELEASE_ACCEPTED",
        "server_automation": "NATIVE_WORDPRESS_CRON_REQUEST_FALLBACK_DURABLE_MYSQL_QUEUE",
        "external_scheduler_dependency": False,
        "external_scheduler_optional_for_quiet_host": True,
        "autonomous_schedule_without_any_request_or_trigger": False,
        "persistent_conversation_store": "PASS",
        "replaceable_agent_registry_v2": "PASS",
        "provider_adapter_contract": "PASS",
        "durable_native_automation_queue": "PASS",
        "multimodal_media_capture": "BROWSER_CAPTURE_AND_PROVIDER_ADAPTER_TESTS_REQUIRED",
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
        "management_intelligence_ui": "PASS",
        "capability_registry": "PASS",
        "production_install_or_deployment": "NOT RUN",
        "live_provider_activation": "NOT RUN",
        "real_device_acceptance": "NOT RUN",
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
