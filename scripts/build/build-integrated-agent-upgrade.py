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
    parser.add_argument("--expected-sha256", required=True, help="Exact source ZIP SHA-256 generated from this canonical checkout")
    parser.add_argument("--source-build-id", help="Deterministic source build identity for the exact canonical ERP checkout")
    parser.add_argument("--source-repository-commit", required=True, help="Full 40-character canonical ERP source commit")
    parser.add_argument("--source-repository-branch", required=True, help="Canonical ERP source branch")
    parser.add_argument("--erp-overlay-source-dir", type=Path, required=True, help="Separate exact ERP source checkout for selected additive code improvements")
    parser.add_argument("--output", type=Path, default=ROOT / "build/integrated-output")
    args = parser.parse_args()

    config = read_json(ROOT / "config/source-package.json")
    source_zip = args.installer.resolve()
    output_dir = args.output.resolve()
    expected = str(args.expected_sha256 or "").lower()
    source_commit = str(args.source_repository_commit).lower()
    source_branch = str(args.source_repository_branch)
    if not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise BuildError("A valid exact-checkout source installer SHA-256 is required.")
    if not re.fullmatch(r"[a-f0-9]{40}", source_commit):
        raise BuildError("A full canonical ERP source commit SHA is required.")
    if source_branch != "delivery/stockland-full-erp-completion-2026-11-11":
        raise BuildError("Integrated package source must come from the Owner-designated canonical delivery branch.")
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
    manifest_source_commit = str(manifest_source.get("source_lineage", {}).get("canonical_source_commit", "")).lower()
    if not hmac.compare_digest(manifest_source_commit, source_commit):
        raise BuildError("The embedded ERP source manifest commit does not match the requested canonical checkout commit.")
    bootstrap_anchor = "require_once STOCKLAND_PLUGIN_DIR . 'includes/rest/class-rest-sop-library.php';"
    if header.count(bootstrap_anchor) != 1:
        raise BuildError("Expected 16.2.18 bootstrap include anchor must occur exactly once.")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    plugin_out = output_dir / "stockland-erp-agent"
    plugin_out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(plugin_source, plugin_out)

    # Apply only the explicitly selected files from the separately pinned ERP
    # source improvement commit. The installer ZIP above remains the immutable
    # 16.2.18 base; this is an additive, hash-verified source overlay.
    erp_overlay_config = config.get("erp_source_overlay", {})
    erp_overlay_repository = str(erp_overlay_config.get("repository", ""))
    erp_overlay_branch = str(erp_overlay_config.get("branch", ""))
    erp_overlay_commit = str(erp_overlay_config.get("commit", "")).lower()
    erp_overlay_baseline = str(erp_overlay_config.get("baseline_commit", "")).lower()
    erp_overlay_source_dir = args.erp_overlay_source_dir.resolve()
    if erp_overlay_repository != "aistockland-web/Erp-version-16.1.89":
        raise BuildError("Selected ERP source overlay repository does not match the pinned source package configuration.")
    if erp_overlay_branch != source_branch or erp_overlay_baseline != source_commit:
        raise BuildError("Selected ERP source overlay is not based on the exact installer-embedded canonical source commit.")
    if not re.fullmatch(r"[a-f0-9]{40}", erp_overlay_commit):
        raise BuildError("Selected ERP source overlay must pin a full immutable commit SHA.")
    overlay_head_result = subprocess.run(
        ["git", "-C", str(erp_overlay_source_dir), "rev-parse", "HEAD"],
        text=True, capture_output=True, check=False, timeout=15,
    )
    if overlay_head_result.returncode != 0 or overlay_head_result.stdout.strip().lower() != erp_overlay_commit:
        raise BuildError("ERP source overlay checkout does not match the exact pinned source commit.")
    erp_overlay_files = erp_overlay_config.get("files", [])
    if not isinstance(erp_overlay_files, list) or not erp_overlay_files:
        raise BuildError("Selected ERP source overlay file manifest is missing.")
    applied_erp_overlay_files = []
    seen_overlay_targets = set()
    for item in erp_overlay_files:
        if not isinstance(item, dict):
            raise BuildError("Selected ERP source overlay contains an invalid file record.")
        source_rel = str(item.get("source_path", ""))
        target_rel = str(item.get("target_path", ""))
        expected_blob = str(item.get("git_blob_sha1", "")).lower()
        if not safe_archive_name(source_rel) or not source_rel.startswith("src/stockland-erp-app/"):
            raise BuildError("Selected ERP source overlay source path is unsafe or outside the ERP plugin.")
        if not safe_archive_name(target_rel) or target_rel in seen_overlay_targets:
            raise BuildError("Selected ERP source overlay destination is unsafe or duplicated.")
        if not re.fullmatch(r"[a-f0-9]{40}", expected_blob):
            raise BuildError("Selected ERP source overlay is missing a valid Git blob SHA-1.")
        seen_overlay_targets.add(target_rel)
        overlay_candidate = erp_overlay_source_dir / source_rel
        overlay_cursor = erp_overlay_source_dir
        for part in PurePosixPath(source_rel).parts:
            overlay_cursor = overlay_cursor / part
            if overlay_cursor.is_symlink():
                raise BuildError("Selected ERP source overlay path contains a symbolic link: " + source_rel)
        if not overlay_candidate.is_file():
            raise BuildError("Selected ERP source overlay file is missing: " + source_rel)
        overlay_source = overlay_candidate.resolve()
        if erp_overlay_source_dir not in overlay_source.parents:
            raise BuildError("Selected ERP source overlay file escapes its checkout: " + source_rel)
        blob = overlay_source.read_bytes()
        actual_blob = hashlib.sha1(b"blob " + str(len(blob)).encode("ascii") + b"\0" + blob).hexdigest()
        if not hmac.compare_digest(expected_blob, actual_blob):
            raise BuildError("Selected ERP source overlay Git blob SHA mismatch: " + source_rel)
        destination = plugin_out / target_rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(overlay_source, destination)
        applied_erp_overlay_files.append({
            "source_path": source_rel,
            "target_path": target_rel,
            "git_blob_sha1": actual_blob,
        })
    if len(applied_erp_overlay_files) != len(erp_overlay_files):
        raise BuildError("Not all selected ERP source overlay files were applied.")

    # Migrate legacy 16.2.18 wholesale sales to the variant-aware schema.
    # The old installer schema omitted variant_id although the REST controller
    # inserts it. This idempotent boot-time migration protects existing installs.
    activator_file = plugin_out / "includes/class-stockland-activator.php"
    activator_text = activator_file.read_text(encoding="utf-8")
    migration_method = r'''
    public static function upgrade_wholesale_sales_variant_identity() {
        global $wpdb;

        $migration_option = 'stockland_wholesale_sales_variant_identity_schema';
        if ( '1' === (string) get_option( $migration_option, '' ) ) {
            return;
        }

        $sales_table    = $wpdb->prefix . 'stock_wholesale_sales';
        $products_table = $wpdb->prefix . 'stock_products';
        if ( ! self::table_exists_static( $sales_table ) ) {
            return;
        }

        $variant_column = $wpdb->get_var(
            $wpdb->prepare( 'SHOW COLUMNS FROM %i LIKE %s', $sales_table, 'variant_id' )
        );
        if ( ! $variant_column ) {
            $result = $wpdb->query(
                $wpdb->prepare(
                    'ALTER TABLE %i ADD COLUMN %i BIGINT UNSIGNED NULL AFTER %i',
                    $sales_table,
                    'variant_id',
                    'sku'
                )
            );
            if ( false === $result ) {
                throw new RuntimeException( 'Could not add wholesale_sales.variant_id: ' . $wpdb->last_error );
            }
        }

        $variant_index = $wpdb->get_var(
            $wpdb->prepare( 'SHOW INDEX FROM %i WHERE Key_name = %s', $sales_table, 'variant_id' )
        );
        if ( ! $variant_index ) {
            $result = $wpdb->query(
                $wpdb->prepare(
                    'ALTER TABLE %i ADD KEY %i (%i)',
                    $sales_table,
                    'variant_id',
                    'variant_id'
                )
            );
            if ( false === $result ) {
                throw new RuntimeException( 'Could not add wholesale_sales.variant_id index: ' . $wpdb->last_error );
            }
        }

        if ( self::table_exists_static( $products_table ) ) {
            $product_variant_column = $wpdb->get_var(
                $wpdb->prepare( 'SHOW COLUMNS FROM %i LIKE %s', $products_table, 'variant_id' )
            );
            if ( $product_variant_column ) {
                $result = $wpdb->query(
                    $wpdb->prepare(
                        'UPDATE %i AS ws
                         INNER JOIN %i AS p ON p.sku = ws.sku
                         SET ws.variant_id = p.variant_id
                         WHERE ws.variant_id IS NULL AND p.variant_id IS NOT NULL',
                        $sales_table,
                        $products_table
                    )
                );
                if ( false === $result ) {
                    throw new RuntimeException( 'Could not backfill wholesale_sales.variant_id: ' . $wpdb->last_error );
                }
            }
        }

        update_option( $migration_option, '1', false );
    }
'''
    if "public static function upgrade_wholesale_sales_variant_identity()" not in activator_text:
        class_close = activator_text.rfind("\n}")
        if class_close < 0:
            raise BuildError("Could not locate the Stockland_Activator class terminator for the wholesale schema migration.")
        activator_text = activator_text[:class_close] + "\n" + migration_method + activator_text[class_close:]
        activator_file.write_text(activator_text, encoding="utf-8", newline="\n")
    elif "stock_wholesale_sales" not in activator_text or "stockland_wholesale_sales_variant_identity_schema" not in activator_text:
        raise BuildError("Existing wholesale variant identity migration method does not match the required schema contract.")

    entry_file = plugin_out / "stockland-inventory.php"
    entry_text = entry_file.read_text(encoding="utf-8")
    boot_call = "Stockland_Activator::upgrade_wholesale_sales_variant_identity();"
    if boot_call not in entry_text:
        function_start = entry_text.find("function stockland_init_plugin")
        if function_start < 0:
            raise BuildError("Could not locate stockland_init_plugin() for the wholesale schema migration.")
        function_open = entry_text.find("{", function_start)
        if function_open < 0:
            raise BuildError("Could not locate stockland_init_plugin() opening brace.")
        boot_block = """
    // Keep legacy installs schema-compatible before any wholesale REST route is registered.
    try {
        Stockland_Activator::upgrade_wholesale_sales_variant_identity();
    } catch ( Throwable $migration_error ) {
        error_log( 'Stockland wholesale schema migration failed: ' . $migration_error->getMessage() );
        return;
    }
"""
        entry_text = entry_text[:function_open + 1] + boot_block + entry_text[function_open + 1:]
        entry_file.write_text(entry_text, encoding="utf-8", newline="\n")
    elif "wholesale schema migration failed" not in entry_text:
        raise BuildError("Existing wholesale migration boot call is not fail-closed.")

    # The wholesale order, stock ledger and financial values all persist two-decimal
    # quantities. Reject over-precision before any transaction starts, and retain the
    # validated decimal string for exact monetary arithmetic and DECIMAL storage.
    wholesale_controller = plugin_out / "includes/rest/class-rest-wholesale.php"
    if not wholesale_controller.is_file():
        raise BuildError("The canonical wholesale controller is missing.")
    wholesale_text = wholesale_controller.read_text(encoding="utf-8")
    quantity_anchor = "$q        = (float) ( $p['quantity'] ?? 0 );"
    quantity_patch = (
        "$quantity_input = $p['quantity'] ?? null;\n"
        "\t\t$quantity_raw = ( is_string( $quantity_input ) || is_int( $quantity_input ) || is_float( $quantity_input ) ) ? trim( (string) $quantity_input ) : '';\n"
        "\t\tif ( ! preg_match( '/^\d{1,10}(?:\.\d{1,2})?$/D', $quantity_raw ) || (float) $quantity_raw <= 0 ) {\n"
        "\t\t\treturn new WP_Error( 'invalid_quantity', 'Wholesale quantity must be a positive decimal with no more than two fractional digits.', array( 'status' => 400 ) );\n"
        "\t\t}\n"
        "\t\t$q        = (float) $quantity_raw;"
    )
    if wholesale_text.count(quantity_anchor) != 1:
        raise BuildError("The wholesale quantity validation anchor changed; refusing to patch the canonical controller.")
    wholesale_text = wholesale_text.replace(quantity_anchor, quantity_patch)
    exact_quantity_replacements = (
        ("Stockland_Money::multiply( $q, $price )", "Stockland_Money::multiply( $quantity_raw, $price )"),
        ("Stockland_Money::multiply( $q, $prod['purchase_cost'] )", "Stockland_Money::multiply( $quantity_raw, $prod['purchase_cost'] )"),
        ("'WHOLESALE_SALE', -$q, 'wholesale_sale'", "'WHOLESALE_SALE', -$quantity_raw, 'wholesale_sale'"),
        ("'quantity'           => $q,", "'quantity'           => $quantity_raw,"),
    )
    for old_text, new_text in exact_quantity_replacements:
        if wholesale_text.count(old_text) != 1:
            raise BuildError("A wholesale precision-sensitive calculation or persistence anchor changed: " + old_text)
        wholesale_text = wholesale_text.replace(old_text, new_text)
    wholesale_controller.write_text(wholesale_text, encoding="utf-8")

    bridge = ROOT / "integration/stockland-agent-bridge"
    overlay = {
        "class-stockland-agent-gateway.php": plugin_out / "includes/class-stockland-agent-gateway.php",
        "class-stockland-agent-provider-interface.php": plugin_out / "includes/class-stockland-agent-provider-interface.php",
        "class-stockland-agent-provider-config.php": plugin_out / "includes/class-stockland-agent-provider-config.php",
        "class-stockland-agent-attachment-intake.php": plugin_out / "includes/class-stockland-agent-attachment-intake.php",
        "class-stockland-agent-openai-provider.php": plugin_out / "includes/class-stockland-agent-openai-provider.php",
        "class-stockland-agent-ollama-provider.php": plugin_out / "includes/class-stockland-agent-ollama-provider.php",
        "class-stockland-agent-conversation-store.php": plugin_out / "includes/class-stockland-agent-conversation-store.php",
        "class-stockland-agent-memory-store.php": plugin_out / "includes/class-stockland-agent-memory-store.php",
        "class-stockland-agent-document-library.php": plugin_out / "includes/class-stockland-agent-document-library.php",
        "class-stockland-agent-observability.php": plugin_out / "includes/class-stockland-agent-observability.php",
        "class-stockland-agent-registry-store.php": plugin_out / "includes/class-stockland-agent-registry-store.php",
        "class-stockland-server-automation.php": plugin_out / "includes/class-stockland-server-automation.php",
        "cli/stockland-erp-worker.php": plugin_out / "includes/cli/stockland-erp-worker.php",
        "class-stockland-developer-agent-admin.php": plugin_out / "includes/class-stockland-developer-agent-admin.php",
        "class-stockland-branding.php": plugin_out / "includes/class-stockland-branding.php",
        "assets/agent-panel.js": plugin_out / "assets/agent-panel.js",
        "assets/agent-panel.css": plugin_out / "assets/agent-panel.css",
        "assets/admin-agent.js": plugin_out / "assets/admin-agent.js",
        "assets/admin-agent.css": plugin_out / "assets/admin-agent.css",
    }
    for source_rel, destination in overlay.items():
        copy_required(bridge / source_rel, destination)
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
        ROOT / "docs/operations/agent-runtime-security-and-operations.md",
        plugin_out / "docs/agent-runtime-security-and-operations.md",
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
    branding_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-branding.php';"
    settings_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-settings.php';"
    if bootstrap_text.count(settings_include) != 1:
        raise BuildError("The existing settings bootstrap include anchor is missing or ambiguous.")
    if branding_include not in bootstrap_text:
        bootstrap_text = bootstrap_text.replace(settings_include, settings_include + "\n\t\t" + branding_include)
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

    # Add audited, installation-local white-label identity to the existing ERP APIs.
    rest_app = plugin_out / "includes/rest/class-rest-app.php"
    if not rest_app.is_file():
        raise BuildError("The canonical ERP REST application controller is missing.")
    rest_text = rest_app.read_text(encoding="utf-8")
    allowed_settings_anchor = "$allowed = array( 'vat_rate', 'vat_basis', 'business_name', 'tagline', 'branch_reorder_alert_level'"
    if rest_text.count(allowed_settings_anchor) != 1:
        raise BuildError("The canonical settings allow-list anchor changed; refusing to patch branding settings.")
    rest_text = rest_text.replace(
        allowed_settings_anchor,
        "$allowed = array( 'vat_rate', 'vat_basis', 'erp_display_name', 'business_name', 'tagline', 'branch_reorder_alert_level'",
    )
    rest_settings = {
        "'business_name'               => Stockland_DB::get_setting( 'business_name', 'Stockland Ethiopia' ),":
            "'erp_display_name'            => Stockland_Branding::erp_name(),\n\t\t\t\t\t'business_name'               => Stockland_Branding::company_name(),",
        "'tagline'                     => Stockland_DB::get_setting( 'tagline', 'Brand Apparel — Central Warehouse & Branch Retail' ),":
            "'tagline'                     => Stockland_Branding::tagline(),",
        "'brand_logo'                  => STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg',":
            "'brand_logo'                  => Stockland_Branding::logo_url(),",
        "'brand_logo_source'           => 'WordPress Media Library asset supplied by Stockland',":
            "'brand_logo_source'           => 'Installation-local WordPress Media Library logo or packaged default',",
        "'name'        => 'Stockland Ethiopia',":
            "'name'        => Stockland_Branding::company_name(),",
        "'tagline'     => 'Global Brands. Local Access.',":
            "'tagline'     => Stockland_Branding::tagline(),",
        "'description' => 'Addis Ababa retailer and distributor of export-quality American and European brand-name apparel sourced through Ethiopia’s apparel and industrial-park supply chain, serving retail customers, wholesale buyers and online resellers.',":
            "'description' => 'Installation identity and presentation settings for this ERP workspace.',",
    }
    for old_text, new_text in rest_settings.items():
        if rest_text.count(old_text) != 1:
            raise BuildError("A Stockland-specific bootstrap branding anchor changed or is ambiguous: " + old_text[:90])
        rest_text = rest_text.replace(old_text, new_text)
    write_text(rest_app, rest_text)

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

    # Apply exact-anchor white-label changes to the extracted installable product copy.
    from white_label_overlay import apply_white_label_overlay
    apply_white_label_overlay(plugin_out)

    branch = os.environ.get("GITHUB_HEAD_REF") or os.environ.get("GITHUB_REF_NAME") or git_value(["branch", "--show-current"])
    commit = os.environ.get("STOCKLAND_OVERLAY_HEAD_SHA") or os.environ.get("GITHUB_SHA") or git_value(["rev-parse", "HEAD"])
    source_build_id = args.source_build_id or ("canonical-delivery-" + source_commit)
    payload = {
        "schema_version": "1.0.0",
        "product": "Stockland Ethiopia ERP",
        "plugin_version": "16.2.18",
        "package_type": "installable_wordpress_plugin_upgrade",
        "upgrade_name": "Stockland integrated agent and technology upgrade",
        "source": {
            "artifact_repository": "aistockland-web/Erp-version-16.1.89",
            "source_build_id": source_build_id,
            "source_artifact_id": None,
            "canonical_source_branch": source_branch,
            "canonical_source_commit": source_commit,
            "inner_installer_sha256": source_hash_before,
            "inner_installer_bytes": source_zip.stat().st_size,
            "immutable_input": True,
            "owner_protected_reference": config.get("owner_protected_reference", {}),
            "selected_erp_source_overlay": {
                "repository": erp_overlay_repository,
                "branch": erp_overlay_branch,
                "commit": erp_overlay_commit,
                "baseline_commit": erp_overlay_baseline,
                "applied_file_count": len(applied_erp_overlay_files),
                "files": applied_erp_overlay_files,
            },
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
            "explicit-encrypted-user-controlled-agent-memory",
            "privacy-minimized-owner-agent-observability",
            "stateless-mcp-read-only-tools-bound-to-erp-user-role",
            "first-party-php-durable-queue-worker",
            "native-php-internal-import-event-triggers",
            "runtime-derived-bounded-execution-budgets",
            "agent-configuration-room",
            "admin-developer-agent-control-surface",
            "openai-responses-provider-adapter-disabled-until-owner-configuration",
            "camera-barcode-qr-device-kit",
            "versioned-operational-agent-defaults-and-json-schema",
            "management-intelligence-responsive-presentation-overlay",
            "typed-versioned-permission-aware-capability-registry",
            "editable-installation-company-and-ERP-identity-with-audited-logo-upload",
            "workload-derived-provider-neutral-environment-requirements",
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
            "server_automation": "ERP_OWNED_MYSQL_QUEUE_WITH_FIRST_PARTY_PHP_WORKER_AND_REQUEST_FALLBACK",
            "external_scheduler_required": False,
            "first_party_worker_can_process_without_interactive_web_requests": True,
            "secrets_included": False,
        },
        "hosting_model": {
            "target": "STOCKLAND_STANDALONE_WORDPRESS_PHP_MYSQL",
            "execution": "ERP_OWNED_DURABLE_QUEUE_WITH_SUPERVISED_FIRST_PARTY_PHP_WORKER",
            "browser_scheduler": False,
            "wp_cron_loopback_dependency": False,
            "external_scheduler_dependency": False,
            "external_business_database_dependency": False,
            "provider_specific_runtime_in_installer": False,
            "agent_business_posting": False,
        },
        "file_inventory": inventory(plugin_out),
        "notice": "New additive upgrade identity. It is not byte-identical to, and does not replace, the immutable Owner source installer.",
    }
    write_text(plugin_out / MANIFEST_NAME, json.dumps(payload, indent=2, sort_keys=True) + "\n")
    write_text(plugin_out / SBOM_NAME, json.dumps(build_sbom(ROOT), indent=2, sort_keys=True) + "\n")
    write_text(
        plugin_out / OWNER_CONFIG_NAME,
        """# Stockland ERP 16.2.18 — installation and environment configuration

This integrated upgrade runs in the existing Stockland WordPress/PHP application and its single authoritative MySQL/MariaDB database. It adds the ERP-owned durable queue worker, installation-local branding, and the integrated agent capabilities. It is a single ERP product, not a second application or data store.

## First-party background execution
- The durable queue, leases, retry state and idempotency metadata are stored in the ERP database.
- The first-party PHP CLI worker command is `wp stockland-automation-worker --idle-sleep=2`. A bounded one-shot operation is `wp stockland-automation-run`.
- The worker loads this same WordPress installation and invokes registered handlers through existing Stockland domain services. It uses the existing atomic queue claims, leases, retry/backoff and transaction/idempotency controls.
- A customer's operating-system process supervisor keeps the ERP's own worker running. No third-party scheduler, queue service, second ERP or second business database is required.
- The request-driven due-work tick remains a safe fallback when no worker is running. Normal interactive ERP actions remain available when the worker is stopped.
- Queue resource budgets are derived from the active PHP runtime and measured operation costs. They do not define a separate reduced edition or fixed host-provider tier.
- The worker cannot release Daily POS, approve its own actions or bypass current role/location scope, maker/checker, audit, inventory or financial authority.

## Product-owned environment and capacity
The application, authoritative database, worker compute, file/document storage, backups and monitoring are provisioned from Stockland ERP workload measurements. Measure concurrent ERP sessions, PHP RSS/latency, database working set and lock waits, Product Master import, POS peak periods, warehouse movements, finance close, payroll batches, management reports, document growth, queue age and restore time. Numeric production CPU/RAM/storage sizing is published only after exact-package baseline, expected-peak, burst, soak, database contention, regression and backup/restore benchmarks. No vendor VM catalogue or external application sets ERP capacity.

## Installation-local branding
Each installation may change its ERP display name, company/organization name, tagline and uploaded logo from authorized ERP Settings. The initial Stockland identity is a replaceable default. A logo is content-verified, raster-only and stored in this installation's WordPress Media Library; its attachment reference is persisted through audited ERP settings. Branding does not alter product version, internal code namespaces, database prefixes, REST namespaces or installer provenance. This is per-installation white-labelling, not multi-tenant database isolation.

## Agent configuration and business authority
- The ERP-native Agent Gateway and specialist panel are part of this plugin. Optional model and connector adapters remain disabled until the Owner configures protected server-side credentials, allowed HTTPS destinations, privacy/retention and evaluations.
- The Developer Agent performs source edits in a bounded isolated engineering runner; it has no production data or business-system credentials. The Admin page remains the user's control surface.
- Operational agents use only registered, typed and role/location-scoped capabilities through existing Stockland services.
- Daily POS, Product Master and Receiving/New Arrival remain separate workflows. The assigned Branch Manager remains the final and sole Daily POS release authority.
- No agent or worker may approve or post POS, receipts, inventory movement, transfers, adjustments, journals, payroll, payments or payouts outside the existing ERP authorities.
- No secrets or provider credentials are bundled.

## Installation and verification
Review the exact integrated upgrade SHA-256, embedded manifest, SBOM, Owner configuration, rollback instructions, PHP compatibility and disposable 16.2.18 installation/upgrade results before installation. CI package verification is not live production deployment or Owner business acceptance.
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

This is an additive WordPress plugin upgrade built on the Owner-verified, immutable Stockland ERP 16.2.18 Master Installer. It retains the Stockland ERP product identity 16.2.18 and installs into the existing `stockland-erp-app` plugin directory. It is not a replacement Master Installer and does not rewrite or modify the protected source ZIP.

## Master Installer status — 1 December 2026

- Protected Master Installer source SHA-256: `75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da`.
- Source ERP delivery commit: `471bfc55a4100b2b3fe330de305c50e3f3941515`.
- The original Master Installer file is used as read-only build input. Its ZIP bytes and SHA-256 are checked before and after the overlay build.
- This additive package carries the integrated agent/technology components and the presentation-only Management Intelligence UI correction. Install it only as the separately identified integrated upgrade, following the Owner's normal backup, acceptance and rollback controls.

## Management Intelligence presentation correction

The upgrade includes a narrowly scoped responsive layout correction for the existing Management Intelligence workspace: desktop decision actions are arranged for readable use, the sales trend/category cards retain a balanced two-panel layout, and tablet/phone layouts stack without changing the ERP shell or unrelated workspaces.

The correction is presentation-only. It does not change dashboard metric calculations, report source queries, role permissions, REST routes, database tables, financial logic, approvals or transaction behavior. The 14 ordered Stockland CSS source modules are rebuilt into `assets/app.css` and the deterministic `assets/app.min.css` bundle. The exact package checks CSS source/build/minified parity.

## Typed capability registry

The package includes a versioned contract catalogue for the seven currently implemented bounded agent capabilities. It records each existing capability's domain, role and location scope, permission requirements, autonomy tier, input/output schema, error codes, transaction ownership, idempotency, retry, timeout, rate-limit, audit, test, compatibility and disable/rollback behavior.

The registry does not invent additional garment-role operations. Those capabilities remain unavailable until their owning ERP domain services, permissions, tests and acceptance evidence exist. The runtime intersects the registry with the hard-coded PHP tool allow-list; a JSON entry cannot create an arbitrary executable route. Per-capability timeout enforcement and live ERP negative/cross-location/concurrency/failure E2E are explicitly not complete.

## Existing business authority

WordPress/PHP/MySQL remains the Stockland business system of record, authorization authority, stock/financial ledger and audit chain. Operational agent tools are limited to the currently registered A0/A1 reads, previews and non-posting drafts. The assigned Branch Manager remains the final and sole Daily POS release approver. Daily POS, Product Master and Receiving/New Arrival remain distinct workflows.

The ERP owns its durable MySQL queue and first-party PHP CLI worker. The worker is part of the installed plugin, uses the same WordPress configuration and Stockland domain services, and can run continuously under a customer-controlled operating-system process supervisor. The request-driven tick remains a safe fallback. No external scheduler, queue service, second ERP or business database is required. The installed package does not contain provider-specific deployment templates.

## Installation and verification

Review the exact integrated upgrade SHA-256, embedded manifest, SBOM, Owner configuration, rollback instructions, PHP compatibility and disposable 16.2.18 installation/upgrade test results before installation. CI package verification is not live production deployment or Owner business acceptance.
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
            archive_path("includes/class-stockland-agent-provider-interface.php"),
            archive_path("includes/class-stockland-agent-provider-config.php"),
            archive_path("includes/class-stockland-agent-attachment-intake.php"),
            archive_path("includes/class-stockland-agent-openai-provider.php"),
            archive_path("includes/class-stockland-agent-ollama-provider.php"),
            archive_path("includes/class-stockland-agent-memory-store.php"),
            archive_path("includes/class-stockland-agent-document-library.php"),
            archive_path("includes/rest/class-rest-sop-library.php"),
            archive_path("resources/erp-sops/manifest.json"),
            archive_path("includes/class-stockland-agent-observability.php"),
            archive_path("includes/class-stockland-agent-registry-store.php"),
            archive_path("includes/providers.json"),
            archive_path("includes/class-stockland-server-automation.php"),
            archive_path("includes/cli/stockland-erp-worker.php"),
            archive_path("includes/class-stockland-developer-agent-admin.php"),
            archive_path("includes/class-stockland-branding.php"),
            archive_path("assets/agent-panel.js"),
            archive_path("assets/admin-agent.js"),
            archive_path("assets/stockland-device-kit.min.js"),
            archive_path("includes/operational-agent.schema.json"),
            archive_path("includes/capabilities.json"),
            archive_path("includes/capability-contract.schema.json"),
            archive_path("includes/operational-agent-defaults.json"),
            archive_path("includes/operational-agent-registry.v2.schema.json"),
            archive_path("docs/agent-runtime-security-and-operations.md"),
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
        branding_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-branding.php';"
        if gateway_include not in packaged_entry or developer_include not in packaged_entry or automation_include not in packaged_entry or branding_include not in packaged_entry:
            raise BuildError("Packaged bootstrap does not load both agent planes, native automation and installation branding.")
        packaged_branding = built.read(archive_path("includes/class-stockland-branding.php")).decode("utf-8", errors="replace")
        for marker in ("class Stockland_Branding", "function erp_name()", "function company_name()", "function logo_url()", "function upload_logo(", "stockland_manage_settings", "Stockland_Settings::update"):
            if marker not in packaged_branding:
                raise BuildError("Packaged installation branding contract is missing: " + marker)
        packaged_rest_app = built.read(archive_path("includes/rest/class-rest-app.php")).decode("utf-8", errors="replace")
        if "'erp_display_name'" not in packaged_rest_app or "Stockland_Branding::company_name()" not in packaged_rest_app or "Stockland_Branding::logo_url()" not in packaged_rest_app:
            raise BuildError("Packaged ERP bootstrap/settings API does not use installation-local branding.")
        packaged_worker = built.read(archive_path("includes/cli/stockland-erp-worker.php")).decode("utf-8", errors="replace")
        for marker in ("PHP_SAPI", "STOCKLAND_WP_PATH", "wp-load.php", "Stockland_Server_Automation::cli_worker"):
            if marker not in packaged_worker:
                raise BuildError("Packaged first-party PHP CLI worker entry point is missing: " + marker)
        packaged_automation = built.read(archive_path("includes/class-stockland-server-automation.php")).decode("utf-8", errors="replace")
        if (
            "private static function has_due_work" not in packaged_automation
            or "public static function request_tick" not in packaged_automation
            or "ERP_OWNED_DURABLE_MYSQL_QUEUE" not in packaged_automation
            or "public static function cli_worker" not in packaged_automation
            or "public static function worker_step" not in packaged_automation
            or "external_scheduler_required' => false" not in packaged_automation
        ):
            raise BuildError("Packaged ERP-owned durable queue and first-party worker contract is missing.")
        if "Stockland_Capacity" in packaged_automation or archive_path("includes/class-stockland-capacity.php") in names:
            raise BuildError("Historical fixed-capacity profiles must not be loaded or included in the integrated ERP package.")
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

        if any(name.startswith("agent-runtime/") for name in names):
            raise BuildError("External runtime directories are not part of the Stockland ERP 16.2.18 product installer.")
        capability_manifest = json.loads(built.read(archive_path("includes/capabilities.json")).decode("utf-8"))
        capability_schema = json.loads(built.read(archive_path("includes/capability-contract.schema.json")).decode("utf-8"))
        if capability_manifest.get("catalogue_version") != "1.0.0" or len(capability_manifest.get("capabilities", [])) != 15:
            raise BuildError("Packaged capability registry is not the expected fifteen-capability 16.2.18 catalogue.")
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
        packaged_sop_library = built.read(archive_path("includes/rest/class-rest-sop-library.php")).decode("utf-8", errors="replace")
        for marker in ("class Stockland_REST_SOP_Library", "/hr/sops", "ERP_SOP_REVISION_PUBLISHED"):
            if marker not in packaged_sop_library:
                raise BuildError("Packaged SOP document management service is missing: " + marker)
        try:
            packaged_sop_manifest = json.loads(built.read(archive_path("resources/erp-sops/manifest.json")).decode("utf-8"))
        except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BuildError("Packaged Owner-approved SOP manifest is missing or invalid: " + str(exc)) from exc
        if packaged_sop_manifest.get("status") != "APPROVED" or len(packaged_sop_manifest.get("documents", [])) != 24:
            raise BuildError("Packaged Owner-approved SOP manifest must contain exactly 24 APPROVED procedures.")
        packaged_activator = built.read(archive_path("includes/class-stockland-activator.php")).decode("utf-8", errors="replace")
        packaged_plugin_entry = built.read(archive_path("stockland-inventory.php")).decode("utf-8", errors="replace")
        if "public static function upgrade_wholesale_sales_variant_identity()" not in packaged_activator:
            raise BuildError("Packaged activator is missing the wholesale variant identity schema migration.")
        if "Stockland_Activator::upgrade_wholesale_sales_variant_identity();" not in packaged_plugin_entry:
            raise BuildError("Packaged plugin bootstrap does not run the wholesale variant identity schema migration.")
        packaged_document_library = built.read(archive_path("includes/class-stockland-agent-document-library.php")).decode("utf-8", errors="replace")
        for marker in ("aes-256-gcm", "agent_document_index", "context_for_user", "search_for_user", "DOCUMENT_ROOT"):
            if marker not in packaged_document_library:
                raise BuildError("Packaged private document intelligence service is missing: " + marker)
        packaged_gateway = built.read(archive_path("includes/class-stockland-agent-gateway.php")).decode("utf-8", errors="replace")
        packaged_memory = built.read(archive_path("includes/class-stockland-agent-memory-store.php")).decode("utf-8", errors="replace")
        packaged_observability = built.read(archive_path("includes/class-stockland-agent-observability.php")).decode("utf-8", errors="replace")
        for marker in ("aes-256-gcm", "MAX_ITEMS", "MAX_NOTE_CHARS", "set_enabled", "delete_all_for_user", "context_for_user"):
            if marker not in packaged_memory:
                raise BuildError("Packaged encrypted, explicit user memory contract is missing: " + marker)
        for marker in ("RETENTION_DAYS", "stored_payloads", "duration_ms", "function summary"):
            if marker not in packaged_observability:
                raise BuildError("Packaged privacy-minimized telemetry contract is missing: " + marker)
        for marker in ("class-stockland-agent-memory-store.php", "class-stockland-agent-document-library.php", "class-stockland-agent-observability.php", "MCP_PROTOCOL_VERSION", "mcp_endpoint", "Stockland_Agent_Memory_Store::context_for_user", "Stockland_Agent_Document_Library::context_for_user", "Stockland_Agent_Observability::record"):
            if marker not in packaged_gateway:
                raise BuildError("Packaged Agent gateway is missing a connected memory/MCP/observability feature: " + marker)
        for marker in ("'/memory'", "'/observability'", "'/mcp'", "'/documents'"):
            if marker not in packaged_gateway:
                raise BuildError("Packaged Agent REST route is missing: " + marker)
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
            "stockland_document_search",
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
        "server_automation": "ERP_OWNED_MYSQL_QUEUE_WITH_FIRST_PARTY_PHP_WORKER_AND_REQUEST_FALLBACK",
        "external_scheduler_dependency": False,
        "first_party_worker_can_run_without_interactive_request": True,
        "plugin_version": "16.2.18",
        "source_installer_sha256": source_hash_before,
        "source_build_id": source_build_id,
        "source_artifact_id": None,
        "source_repository": "aistockland-web/Erp-version-16.1.89",
        "source_repository_branch": source_branch,
        "source_repository_commit": source_commit,
        "erp_source_overlay_repository": erp_overlay_repository,
        "erp_source_overlay_branch": erp_overlay_branch,
        "erp_source_overlay_commit": erp_overlay_commit,
        "erp_source_overlay_file_count": len(applied_erp_overlay_files),
        "owner_protected_reference": config.get("owner_protected_reference", {}),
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
        "wholesale_variant_identity_schema_migration": "PASS",
        "selected_erp_source_overlay": "PASS",
        "sop_document_management": "PASS",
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
