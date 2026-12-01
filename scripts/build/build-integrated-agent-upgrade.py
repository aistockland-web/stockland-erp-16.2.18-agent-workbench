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
    value = re.sub(r"/\\*[\\s\\S]*?\\*/", " ", source)
    value = re.sub(r"\\s+", " ", value).strip()
    value = re.sub(r"\\s*([{}:;,])\\s*", r"\\1", value)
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
    module_text = module_text.rstrip() + "\\n\\n" + MANAGEMENT_INTELLIGENCE_UI_CSS.strip() + "\\n"
    write_text(module_path, module_text)

    ordered_chunks = []
    for name in module_names:
        path = css_root / name
        if not path.is_file():
            raise BuildError(f"CSS manifest references a missing source module: {name}")
        ordered_chunks.append(path.read_text(encoding="utf-8").strip())
    app_css = "\\n\\n".join(ordered_chunks) + "\\n"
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
        "class-stockland-agent-openai-provider.php": plugin_out / "includes/class-stockland-agent-openai-provider.php",
        "class-stockland-server-automation.php": plugin_out / "includes/class-stockland-server-automation.php",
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
            "native-php-request-driven-server-side-scheduler",
            "native-php-internal-import-event-triggers",
            "bounded-memory-and-import-chunk-controls",
            "agent-configuration-room",
            "admin-developer-agent-control-surface",
            "openai-responses-provider-adapter-disabled-until-owner-configuration",
            "camera-barcode-qr-device-kit",
            "versioned-operational-agent-defaults-and-json-schema",
            "management-intelligence-responsive-presentation-overlay",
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
            "server_automation": "PHP_REQUEST_DRIVEN_INTERNAL_ONLY",
            "external_scheduler_required": False,
            "autonomous_clock_without_a_real_request": False,
            "secrets_included": False,
        },
        "hosting_model": {
            "target": "INFINITYFREE_SHARED_HOST_PHP_MYSQL",
            "execution": "CURRENT_SERVER_SIDE_PHP_REQUEST",
            "browser_scheduler": False,
            "wp_cron_loopback_dependency": False,
            "external_cron_or_n8n_dependency": False,
            "daily_pos_chunk_rows": 50,
            "product_master_chunk_rows": 100,
            "agent_business_posting": False,
        },
        "file_inventory": inventory(plugin_out),
        "notice": "New additive upgrade identity. It is not byte-identical to, and does not replace, the immutable Owner source installer.",
    }
    write_text(plugin_out / MANIFEST_NAME, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    write_text(plugin_out / SBOM_NAME, json.dumps(build_sbom(ROOT), indent=2, sort_keys=True) + "\n")
    write_text(
        plugin_out / OWNER_CONFIG_NAME,
        """# Owner configuration — Stockland ERP 16.2.18 integrated agent layer

This integrated upgrade runs inside the existing Stockland WordPress/PHP/MySQL installation. It does not require Oracle, Docker, n8n, Cloudflare Worker/D1, a resident worker, shell loop, external cron or a second always-on application server.

## Native PHP server-side scheduler and event triggers
- The in-product scheduler evaluates due work inside a real, normal WordPress/ERP PHP request. It checks a due timestamp, takes a short MySQL-atomic lock and performs only bounded housekeeping/health-state work.
- The logical due interval is 15 minutes. It is evaluated only when a real request reaches the server. On an idle or low-traffic site, a due tick is delayed until the next real request; this is not an autonomous wall-clock daemon.
- No browser JavaScript timer, self-HTTP loopback, wp-cron.php polling, external cron URL, WP-CLI, resident shell process or provider callback is used.
- The existing PHP importer emits internal server-side events after its own transaction: Daily POS staged, Daily POS released only after verified POSTED, Product Master staged and Product Master imported only after POSTED.
- Event listeners are code-registered PHP hooks. Events carry bounded job/location/status metadata only. They do not grant permission or execute a business commit by themselves.
- The scheduler cannot release POS, commit Product Master, receive a PO, move stock, create journals or finalize payroll. Existing ERP actions, live role checks and approval chains remain authoritative.
- The request records PHP memory limit and peak usage. Housekeeping is skipped when peak usage reaches 82% of a finite PHP memory limit. It never raises memory_limit or execution-time limits.
- Shared-host importer limits remain 50 Daily POS rows and 100 Product Master rows per request. Existing resumable imports continue on a later authorized request.

## InfinityFree operating boundary
InfinityFree free hosting does not provide autonomous cron jobs and prohibits automated periodic background requests. Therefore this PHP design performs server-side work only during legitimate requests and cannot promise an exact clock-time task while the site receives no requests. It does not bypass this restriction with an external scheduler or automated loopback.

## Backups and external intake
- Oracle backup-loop files are preserved as reference material in the workbench intake only; they are not installed. This shared-host package does not claim automated daily mysqldump or off-site backup. Continue to use the Owner-approved hosting/database backup and tested restore process.
- The Gmail/n8n template is preserved as reference only. This package does not poll Gmail, download email attachments or configure n8n. Existing ERP POS import remains its own upload/staging/reconciliation/release process.
- Daily POS, Product Master and Receiving remain three separate intake purposes. No agent/trigger can bypass their established human approvals.

## Operational agent provider
- The ERP-native Agent Gateway and specialist panel are part of the same plugin. The model provider remains disabled until the Owner separately configures server-side credentials and completes privacy/retention review.
- The current operational agent set remains limited to its registered A0/A1 capabilities. Do not label Finance, HR/Payroll, Procurement, Receiving or document intake fully agent-operational without implementation and exact test evidence.
- The Admin Developer Agent uses the isolated GitHub Actions engineering runner for build/test work. GitHub Actions is not the ERP runtime scheduler and is not needed for day-to-day ERP operation.
- No secrets or provider credentials are bundled.

## Business controls
Operational agents and triggers cannot approve or post POS, receiving, inventory movement, transfers, adjustments, journals, payroll, payments or payouts. The assigned Branch Manager remains the final and sole Daily POS release approver.
""",
    )
    write_text(
        plugin_out / ROLLBACK_NAME,
        """# Rollback — Stockland ERP 16.2.18 integrated agent/technology upgrade

This package is an additive replacement of files inside the existing stockland-erp-app WordPress plugin directory. It preserves product identity 16.2.18. It introduces no external scheduler, remote worker, D1 migration or business-data migration.

## Before an authorized installation
1. Put the ERP in the approved maintenance window and stop concurrent releases/imports using the Owner's normal operating procedure.
2. Take a verified database backup and a byte-preserving backup of the current wp-content/plugins/stockland-erp-app/ directory.
3. Record the current plugin file manifest/checksum, WordPress/PHP/database versions and current active plugin state.
4. Confirm the integrated package SHA-256 and matching build receipt, plus the exact source installer hash in the embedded manifest.
5. Confirm a tested restore path before applying the update.

## Rollback if health checks fail
1. Stop the upgrade process and keep the ERP out of normal use until consistency is confirmed.
2. Restore the previous stockland-erp-app plugin directory from the verified pre-upgrade backup, preserving the original folder name and ownership/permissions.
3. Restore the matching pre-upgrade database backup if any new Agent Configuration Room metadata or settings were saved after the upgrade. Do not restore a database snapshot over newer legitimate business operations without the Owner's recovery decision.
4. Reactivate the previous plugin through the normal WordPress/ERP administrator path and run the existing 16.2.18 setup-state, schema, audit-chain, branch/location, POS and stock/financial health checks.
5. Verify that the previous immutable installer/plugin file checksum is restored before reopening the ERP.
6. Record the incident, exact pre/post hashes and recovery result in the Owner-controlled change record.

## Request-driven server automation
The PHP scheduler stores bounded schedule state and a short-lived request lock in the existing WordPress options table. It is safe to disable by restoring the previous plugin directory. Import event hooks are emitted after the existing ERP transaction and cannot roll back or authorize the committed transaction. No external service, remote queue, D1 table, or provider credential needs to be removed during rollback.

No automated rollback or production installation is performed by the CI workflow.
""",
    )
    write_text(
        plugin_out / README_NAME,
        """# Stockland ERP 16.2.18 integrated agent/technology upgrade

This additive WordPress plugin upgrade is built on the Owner-verified, immutable Stockland ERP 16.2.18 installer. It includes the ERP-native operational agent panel, Agent Configuration Room, Admin Developer Agent UI, typed gateway/provider adapter, PHP-native server scheduler and internal ERP import triggers, plus camera/barcode/QR device assets.

WordPress/PHP/MySQL remains the sole business system of record, authorization authority, stock/financial ledger and audit chain. The native scheduler evaluates a 15-minute due tick only during a real server-side ERP/WordPress request and performs bounded housekeeping. It is not a resident daemon: on a quiet site a due task runs late until the next request.

The existing PHP import controller emits internal events after successful staging or a verified commit. Those events do not authorize, release or post transactions. The assigned Branch Manager remains the final and sole Daily POS release approver. Daily POS/Product Master chunk sizes remain 50/100 rows per request.

The installer has no Oracle VM, Docker, n8n, Cloudflare Worker/D1, external cron, WP-CLI, shell loop, self-HTTP loopback or browser-timer dependency. The model provider remains disabled pending Owner configuration. Automated unattended backups and Gmail polling are not claimed by this shared-host package.

Install only after reviewing the exact build receipt, checksum, PHP compatibility, disposable 16.2.18 install/upgrade tests and rollback procedure.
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
            archive_path("includes/class-stockland-server-automation.php"),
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
        if "SERVER_SIDE_REQUEST_DRIVEN" not in packaged_automation or "stockland_server_automation_event" not in packaged_automation:
            raise BuildError("Packaged PHP server scheduler/event contract is missing.")
        packaged_modules = json.loads(built.read(archive_path("assets/css/modules.json")).decode("utf-8"))
        packaged_module_names = packaged_modules.get("modules", [])
        packaged_css_chunks = [
            built.read(archive_path("assets/css/" + name)).decode("utf-8").strip()
            for name in packaged_module_names
        ]
        packaged_app_css = "\\n\\n".join(packaged_css_chunks) + "\\n"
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
        packaged_frontend = built.read(archive_path("includes/class-stockland-frontend.php")).decode("utf-8", errors="replace")
        if hook not in packaged_frontend:
            raise BuildError("Packaged standalone ERP frontend does not mount the Admin workbench.")

    output_hash = sha256_file(output_zip)
    sidecar = output_dir / (OUTPUT_NAME + ".sha256")
    write_text(sidecar, f"{output_hash}  {OUTPUT_NAME}\n")
    receipt = {
        "status": "BUILD_CREATED_NOT_RELEASE_ACCEPTED",
        "server_automation": "PHP_REQUEST_DRIVEN_INTERNAL_ONLY",
        "external_scheduler_dependency": False,
        "autonomous_schedule_without_request": False,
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
