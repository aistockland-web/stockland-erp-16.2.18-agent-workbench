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

    # The canonical 16.2.18 activator creates wholesale_sales without variant_id,
    # while the wholesale REST insert records immutable Product Master identity.
    # Repair the generated plugin, and gate operational routes (not setup/admin).
    activator_file = plugin_out / "includes/class-stockland-activator.php"
    if not activator_file.is_file():
        raise BuildError("The canonical Stockland activator is missing.")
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
            throw new RuntimeException( 'Wholesale sales table is unavailable for Product Master variant identity migration.' );
        }
        if ( ! self::table_exists_static( $products_table ) ) {
            throw new RuntimeException( 'Product Master table is unavailable for wholesale variant identity migration.' );
        }

        $variant_column = $wpdb->get_var(
            $wpdb->prepare( 'SHOW COLUMNS FROM %i LIKE %s', $sales_table, 'variant_id' )
        );
        if ( ! $variant_column ) {
            if ( '' !== (string) $wpdb->last_error ) {
                throw new RuntimeException( 'Could not inspect wholesale_sales.variant_id: ' . $wpdb->last_error );
            }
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

        $variant_index = (int) $wpdb->get_var(
            $wpdb->prepare(
                'SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND INDEX_NAME=%s',
                DB_NAME,
                $sales_table,
                'variant_id'
            )
        );
        if ( 0 >= $variant_index ) {
            if ( '' !== (string) $wpdb->last_error ) {
                throw new RuntimeException( 'Could not inspect wholesale_sales.variant_id index: ' . $wpdb->last_error );
            }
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

        $product_variant_column = $wpdb->get_var(
            $wpdb->prepare( 'SHOW COLUMNS FROM %i LIKE %s', $products_table, 'variant_id' )
        );
        if ( ! $product_variant_column ) {
            throw new RuntimeException( 'Product Master variant_id column is unavailable for wholesale backfill.' );
        }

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

        $verified_column = $wpdb->get_var(
            $wpdb->prepare( 'SHOW COLUMNS FROM %i LIKE %s', $sales_table, 'variant_id' )
        );
        $verified_index = (int) $wpdb->get_var(
            $wpdb->prepare(
                'SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND INDEX_NAME=%s',
                DB_NAME,
                $sales_table,
                'variant_id'
            )
        );
        if ( ! $verified_column || 0 >= $verified_index || '' !== (string) $wpdb->last_error ) {
            throw new RuntimeException( 'Wholesale variant identity schema did not pass post-migration verification: ' . $wpdb->last_error );
        }

        update_option( $migration_option, '1', false );
    }
'''
    if "public static function upgrade_wholesale_sales_variant_identity()" not in activator_text:
        class_close = activator_text.rfind("\n}")
        if class_close < 0:
            raise BuildError("Could not locate Stockland_Activator class terminator for wholesale variant identity migration.")
        activator_text = activator_text[:class_close] + "\n" + migration_method + activator_text[class_close:]
        activator_file.write_text(activator_text, encoding="utf-8", newline="\n")
    else:
        required_migration = (
            "stockland_wholesale_sales_variant_identity_schema",
            "ADD COLUMN %i BIGINT UNSIGNED NULL AFTER %i",
            "ADD KEY %i (%i)",
            "UPDATE %i AS ws",
        )
        if any(token not in activator_text for token in required_migration):
            raise BuildError("Existing wholesale variant identity migration is incomplete; refusing to package it.")

    entry_file = plugin_out / "stockland-inventory.php"
    entry_text = entry_file.read_text(encoding="utf-8")
    boot_anchor = """		if ( ! empty( $application_missing ) ) {
			update_option( 'stockland_application_schema_ready', 0, false );
			return;
		}

		update_option( 'stockland_application_schema_ready', 1, false );"""
    boot_gate = """		if ( ! empty( $application_missing ) ) {
			update_option( 'stockland_application_schema_ready', 0, false );
			return;
		}

		// Preserve setup/admin availability, but fail closed before operational REST routes.
		try {
			Stockland_Activator::upgrade_wholesale_sales_variant_identity();
		 } catch ( Throwable $migration_error ) {
			$application_missing[] = 'wholesale_variant_identity_upgrade_failed';
			update_option( 'stockland_application_schema_ready', 0, false );
			update_option(
				'stockland_boot_error',
				array(
				    'message' => 'Wholesale schema migration failed: ' . $migration_error->getMessage(),
				    'time'    => current_time( 'mysql' ),
				),
				false
			);
			Stockland_Runtime_Diagnostics::log_error( 'Stockland wholesale schema migration failed: ' . $migration_error->getMessage() );
			return;
		}

		update_option( 'stockland_application_schema_ready', 1, false );"""

    if entry_text.count(boot_anchor) != 1:
        if "Stockland_Activator::upgrade_wholesale_sales_variant_identity();" not in entry_text or "wholesale schema migration failed" not in entry_text:
            raise BuildError("Could not verify the unique fail-closed operational route gate for wholesale variant migration.")
    else:
        entry_text = entry_text.replace(boot_anchor, boot_gate)
        entry_file.write_text(entry_text, encoding="utf-8", newline="\n")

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
        "\t\tif ( ! preg_match( '/^\\d{1,10}(?:\\.\\d{1,2})?$/D', $quantity_raw ) || (float) $quantity_raw <= 0 ) {\n"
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
        ("Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $q,", "Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $quantity_raw,"),
        ("'quantity'           => $q,", "'quantity'           => $quantity_raw,"),
    )
    for old_text, new_text in exact_quantity_replacements:
        if wholesale_text.count(old_text) != 1:
            raise BuildError("A wholesale precision-sensitive calculation or persistence anchor changed: " + old_text)
        wholesale_text = wholesale_text.replace(old_text, new_text)
    variant_identity_anchor = "'variant_id'         => (int) $prod['variant_id'],"
    if wholesale_text.count(variant_identity_anchor) != 1:
        raise BuildError("The canonical wholesale sale must preserve Product Master variant identity.")
    wholesale_controller.write_text(wholesale_text, encoding="utf-8")

    # Wholesale must be a real Customer Master / AR workflow. Keep the canonical
    # source immutable and add invoice/payment subledger, derived settlement status,
    # and idempotent request replay in this deterministic installer overlay.
    def wholesale_replace_once(source_text, old_text, new_text, label):
        if source_text.count(old_text) != 1:
            raise BuildError("Wholesale integration anchor changed (" + label + "); refusing to patch.")
        return source_text.replace(old_text, new_text)

    customer_anchor = """\t\tif ( ! $prod || ( $prod['product_type'] ?? 'SIMPLE' ) === 'STYLE' ) {
\t\t\treturn new WP_Error( 'invalid', 'Select a stockable variant/SKU.', array( 'status' => 400 ) );
\t\t}
\t\ttry {"""
    customer_patch = """\t\tif ( ! $prod || ( $prod['product_type'] ?? 'SIMPLE' ) === 'STYLE' ) {
\t\t\treturn new WP_Error( 'invalid', 'Select a stockable variant/SKU.', array( 'status' => 400 ) );
\t\t}
\t\tglobal $wpdb;
\t\t$customer_id = absint( $p['customer_id'] ?? 0 );
\t\tif ( ! $customer_id ) {
\t\t\treturn new WP_Error( 'wholesale_customer_required', 'Select an active Customer Master record. Free-text customers cannot create an Accounts Receivable balance.', array( 'status' => 400 ) );
\t\t}
\t\t$customer_row = Stockland_DB::read_row(
\t\t\t$wpdb->prepare( 'SELECT id,customer_name FROM %i WHERE id=%d', Stockland_DB::table( 'customers' ), $customer_id ),
\t\t\tARRAY_A
\t\t);
\t\tif ( ! is_array( $customer_row ) ) {
\t\t\treturn new WP_Error( 'wholesale_customer_not_found', 'The selected Customer Master record does not exist.', array( 'status' => 404 ) );
\t\t}
\t\t$customer = sanitize_text_field( (string) $customer_row['customer_name'] );
\t\ttry {"""
    wholesale_text = wholesale_replace_once(wholesale_text, customer_anchor, customer_patch, "active Customer Master lookup")

    idempotency_anchor = """\t\t$lock = Stockland_DB::acquire_day_lock( $wh, $date );
\t\tif ( ! $lock['ok'] ) {
\t\t\treturn new WP_Error( 'busy', 'Another warehouse operation is being processed for this date. Please retry.', array( 'status' => 409 ) );
\t\t}
\t\tglobal $wpdb;
\t\tif ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
\t\t\tStockland_DB::release_day_lock( $lock );
\t\t\treturn new WP_Error( 'transaction_failed', 'Could not start the wholesale transaction.', array( 'status' => 500 ) );}"""
    idempotency_patch = """\t\t$request_key = sanitize_text_field( (string) ( $p['request_key'] ?? '' ) );
\t\tif ( ! preg_match( '/^[A-Za-z0-9._:-]{16,80}$/D', $request_key ) ) {
\t\t\treturn new WP_Error( 'wholesale_request_key_required', 'A stable request_key is required so a retried wholesale request cannot post twice.', array( 'status' => 400 ) );
\t\t}
\t\t$fingerprint_payload = $p;
\t\tksort( $fingerprint_payload );
\t\t$request_fingerprint = hash( 'sha256', wp_json_encode( $fingerprint_payload ) );
\t\t$idempotency_option = 'stockland_wh_req_' . hash( 'sha256', $request_key );
\t\t$request_lock = Stockland_DB::acquire_named_lock( 'wholesale_request_' . $request_key, 10 );
\t\tif ( ! $request_lock['ok'] ) {
\t\t\treturn new WP_Error( 'wholesale_request_busy', 'This wholesale request is already being processed. Retry with the same request_key.', array( 'status' => 409 ) );
\t\t}
\t\t$stored_marker_raw = $wpdb->get_var( $wpdb->prepare( 'SELECT option_value FROM %i WHERE option_name=%s', $wpdb->options, $idempotency_option ) );
\t\tif ( '' !== (string) $wpdb->last_error ) {
\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\treturn new WP_Error( 'wholesale_idempotency_unavailable', 'Could not verify the wholesale request replay marker. No transaction was started.', array( 'status' => 503 ) );
\t\t}
\t\tif ( null !== $stored_marker_raw ) {
\t\t\t$stored_marker = json_decode( (string) $stored_marker_raw, true );
\t\t\tif ( ! is_array( $stored_marker ) || ! hash_equals( (string) ( $stored_marker['fingerprint'] ?? '' ), $request_fingerprint ) ) {
\t\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\t\treturn new WP_Error( 'wholesale_request_key_conflict', 'This request_key was already used with different sale details. Generate a new key for a new sale.', array( 'status' => 409 ) );
\t\t\t}
\t\t\t$existing_sale = Stockland_DB::read_row(
\t\t\t\t$wpdb->prepare( 'SELECT sale_id,sales_value,net_sales_excl_vat,vat_amount,payment_status FROM %i WHERE sale_id=%s LIMIT 1', Stockland_DB::table( 'wholesale_sales' ), (string) ( $stored_marker['sale_id'] ?? '' ) ),
\t\t\t\tARRAY_A
\t\t\t);
\t\t\t$existing_invoice = Stockland_DB::read_row(
\t\t\t\t$wpdb->prepare( 'SELECT id,total_amount FROM %i WHERE id=%d AND source_type=%s AND source_id=%s LIMIT 1', Stockland_DB::table( 'customer_invoices' ), absint( $stored_marker['invoice_id'] ?? 0 ), 'WHOLESALE_SALE', (string) ( $stored_marker['sale_id'] ?? '' ) ),
\t\t\t\tARRAY_A
\t\t\t);
\t\t\tif ( ! is_array( $existing_sale ) || ! is_array( $existing_invoice ) ) {
\t\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\t\treturn new WP_Error( 'wholesale_replay_integrity_failed', 'The prior request marker exists but its posted sale/invoice pair cannot be verified. Stop and reconcile before retrying.', array( 'status' => 500 ) );
\t\t\t}
\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\treturn rest_ensure_response(
\t\t\t\tarray(
\t\t\t\t\t'sale_id' => (string) $existing_sale['sale_id'],
\t\t\t\t\t'invoice_id' => (int) $existing_invoice['id'],
\t\t\t\t\t'payment_id' => absint( $stored_marker['payment_id'] ?? 0 ),
\t\t\t\t\t'total' => $existing_sale['sales_value'],
\t\t\t\t\t'net' => $existing_sale['net_sales_excl_vat'],
\t\t\t\t\t'vat' => $existing_sale['vat_amount'],
\t\t\t\t\t'payment_status' => (string) $existing_sale['payment_status'],
\t\t\t\t\t'replayed' => true,
\t\t\t\t)
\t\t\t);
\t\t}
\t\t$lock = Stockland_DB::acquire_day_lock( $wh, $date );
\t\tif ( ! $lock['ok'] ) {
\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\treturn new WP_Error( 'busy', 'Another warehouse operation is being processed for this date. Please retry.', array( 'status' => 409 ) );
\t\t}
\t\tif ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
\t\t\tStockland_DB::release_day_lock( $lock );
\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\treturn new WP_Error( 'transaction_failed', 'Could not start the wholesale transaction.', array( 'status' => 500 ) );
\t\t}"""
    wholesale_text = wholesale_replace_once(wholesale_text, idempotency_anchor, idempotency_patch, "request-key locking and replay")

    financial_anchor = """\t\t\t} $cogs = Stockland_Money::multiply( $quantity_raw, $prod['purchase_cost'] );
\t\t\t$id     = Stockland_Sequence::next( 'WHO-', $date );"""
    financial_patch = """\t\t\t} $cogs = Stockland_Money::multiply( $quantity_raw, $prod['purchase_cost'] );
\t\t\t// A wholesale sale records an AR invoice. Collections follow the
\t\t\t// existing Management-submitted / independent Owner-approved workflow.
\t\t\t$payment_id = 0;
\t\t\t$payment_status = 'UNPAID';
\t\t\t$id     = Stockland_Sequence::next( 'WHO-', $date );"""
    wholesale_text = wholesale_replace_once(wholesale_text, financial_anchor, financial_patch, "wholesale AR remains unpaid until independent payment approval")

    sale_status_anchor = """\t\t\t\t\t'payment_status'     => sanitize_text_field( $p['payment_status'] ?? 'Unpaid' ),"""
    sale_status_patch = """\t\t\t\t\t'payment_status'     => 'UNPAID',"""
    wholesale_text = wholesale_replace_once(wholesale_text, sale_status_anchor, sale_status_patch, "stored settlement state")

    ledger_invoice_anchor = """\t\t\tif ( false === Stockland_Ledger::record( $wh, $sku, 'WHOLESALE_SALE', -$quantity_raw, 'wholesale_sale', $id, $date, get_current_user_id(), $id ) ) {
\t\t\t\tthrow new Exception( 'Ledger post failed.' );
\t\t\t}
\t\t\t// Wholesale is an authoritative business order. It must have the same"""
    ledger_invoice_patch = """\t\t\tif ( false === Stockland_Ledger::record( $wh, $sku, 'WHOLESALE_SALE', -$quantity_raw, 'wholesale_sale', $id, $date, get_current_user_id(), $id ) ) {
\t\t\t\tthrow new Exception( 'Ledger post failed.' );
\t\t\t}
\t\t\t// Link every wholesale receivable to the existing Customer Master / AR
\t\t\t// subledger. The sale itself already posts the inventory movement; this
\t\t\t// invoice header/item must never create a second stock movement or COGS journal.
\t\t\t$invoice_number = Stockland_Sequence::next( 'INV-', $date );
\t\t\tif ( false === Stockland_DB::insert_record(
\t\t\t\tStockland_DB::table( 'customer_invoices' ),
\t\t\t\tarray(
\t\t\t\t\t'invoice_number' => $invoice_number,
\t\t\t\t\t'customer_id' => $customer_id,
\t\t\t\t\t'invoice_date' => $date,
\t\t\t\t\t'due_date' => $date,
\t\t\t\t\t'location_id' => $wh,
\t\t\t\t\t'subtotal' => $net,
\t\t\t\t\t'tax_amount' => $vat,
\t\t\t\t\t'total_amount' => $gross,
\t\t\t\t\t'status' => 'POSTED',
\t\t\t\t\t'notes' => 'Wholesale sale ' . $id,
\t\t\t\t\t'source_type' => 'WHOLESALE_SALE',
\t\t\t\t\t'source_id' => $id,
\t\t\t\t\t'created_by' => get_current_user_id(),
\t\t\t\t)
\t\t\t) ) {
\t\t\t\tthrow new Exception( 'Wholesale customer invoice header failed.' );
\t\t\t}
\t\t\t$invoice_id = (int) $wpdb->insert_id;
\t\t\tif ( false === Stockland_DB::insert_record(
\t\t\t\tStockland_DB::table( 'invoice_items' ),
\t\t\t\tarray(
\t\t\t\t\t'invoice_id' => $invoice_id,
\t\t\t\t\t'sku' => $sku,
\t\t\t\t\t'description' => (string) $prod['product_name'],
\t\t\t\t\t'quantity' => $quantity_raw,
\t\t\t\t\t'unit_price' => $price,
\t\t\t\t\t'tax_rate' => $rate,
\t\t\t\t\t'line_subtotal' => $net,
\t\t\t\t\t'line_tax' => $vat,
\t\t\t\t\t'line_total' => $gross,
\t\t\t\t)
\t\t\t) ) {
\t\t\t\tthrow new Exception( 'Wholesale customer invoice line failed.' );
\t\t\t}
\t\t\t// Wholesale is an authoritative business order. It must have the same"""
    wholesale_text = wholesale_replace_once(wholesale_text, ledger_invoice_anchor, ledger_invoice_patch, "Customer AR invoice header/line")

    journal_anchor = """\t\t\t$payment_status = strtoupper( sanitize_text_field( $p['payment_status'] ?? 'UNPAID' ) );
\t\t\tif ( ! in_array( $payment_status, array( 'PAID', 'UNPAID', 'PARTIAL' ), true ) ) {
\t\t\t\tthrow new Exception( 'Invalid wholesale payment status.' );
\t\t\t}
\t\t\t$debit_account = 'PAID' === $payment_status ? '1000' : '1100';"""
    journal_patch = """\t\t\t// The sale journal always recognizes the full Customer Master receivable.
\t\t\t// An actual collection is a separate, allocated PAYMENT journal below.
\t\t\t$debit_account = '1100';"""
    wholesale_text = wholesale_replace_once(wholesale_text, journal_anchor, journal_patch, "AR settlement journal")

    customer_line_anchor = """\t\t\t\t\t\t'location_id'  => $wh,
\t\t\t\t\t\t'memo'         => 'Wholesale sale proceeds / receivable',"""
    customer_line_patch = """\t\t\t\t\t\t'location_id'  => $wh,
\t\t\t\t\t\t'customer_id'  => $customer_id,
\t\t\t\t\t\t'memo'         => 'Wholesale sale proceeds / receivable',"""
    wholesale_text = wholesale_replace_once(wholesale_text, customer_line_anchor, customer_line_patch, "customer subledger GL dimension")

    payment_anchor = """\t\t\tif ( ! $jid ) {
\t\t\t\tthrow new Exception( 'Wholesale PLEDGER/GL journal failed. The order was rolled back and no partial stock post was allowed.' );
\t\t\t}
\t\t\tif ( ! Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $quantity_raw, null, $price, $audit_reason, $id ) ) {"""
    payment_patch = """\t\t\tif ( ! $jid ) {
\t\t\t\tthrow new Exception( 'Wholesale PLEDGER/GL journal failed. The order was rolled back and no partial stock post was allowed.' );
\t\t\t}
\t\t\t// No receipt is posted here: the Owner cannot self-approve a Finance
\t\t\t// payment. Management submits collections through Accounting -> Payments.
\t\t\t$payment_id = 0;
\t\t\tif ( ! Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $quantity_raw, null, $price, $audit_reason, $id ) ) {"""
    wholesale_text = wholesale_replace_once(wholesale_text, payment_anchor, payment_patch, "preserve the independent Finance payment approval workflow")

    marker_anchor = """\t\t\tif ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
\t\t\t\tthrow new Exception( 'Wholesale sale commit failed.' );
\t\t\t}
\t\t\tStockland_DB::release_day_lock( $lock );
\t\t\treturn rest_ensure_response(
\t\t\t\tarray(
\t\t\t\t\t'sale_id' => $id,
\t\t\t\t\t'total'   => $gross,
\t\t\t\t\t'net'     => $net,
\t\t\t\t\t'vat'     => $vat,
\t\t\t\t)
\t\t\t);
\t\t} catch ( Throwable $e ) {
\t\t\tStockland_DB::execute_query( 'ROLLBACK' );
\t\t\tStockland_DB::release_day_lock( $lock );
\t\t\treturn new WP_Error( 'wholesale_failed', $e->getMessage(), array( 'status' => 409 ) );}"""
    marker_patch = """\t\t\t$marker = array(
\t\t\t\t'fingerprint' => $request_fingerprint,
\t\t\t\t'sale_id' => $id,
\t\t\t\t'invoice_id' => $invoice_id,
\t\t\t\t'payment_id' => $payment_id,
\t\t\t);
\t\t\tif ( false === $wpdb->insert(
\t\t\t\t$wpdb->options,
\t\t\t\tarray( 'option_name' => $idempotency_option, 'option_value' => wp_json_encode( $marker ), 'autoload' => 'no' ),
\t\t\t\tarray( '%s', '%s', '%s' )
\t\t\t) ) {
\t\t\t\tthrow new Exception( 'Wholesale idempotency marker could not be committed; the transaction will roll back.' );
\t\t\t}
\t\t\tif ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
\t\t\t\tthrow new Exception( 'Wholesale sale commit failed.' );
\t\t\t}
\t\t\tStockland_DB::release_day_lock( $lock );
\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\treturn rest_ensure_response(
\t\t\t\tarray(
\t\t\t\t\t'sale_id' => $id,
\t\t\t\t\t'invoice_id' => $invoice_id,
\t\t\t\t\t'invoice_number' => $invoice_number,
\t\t\t\t\t'payment_id' => $payment_id,
\t\t\t\t\t'payment_status' => $payment_status,
\t\t\t\t\t'outstanding_amount' => $gross,
\t\t\t\t\t'total'   => $gross,
\t\t\t\t\t'net'     => $net,
\t\t\t\t\t'vat'     => $vat,
\t\t\t\t\t'replayed' => false,
\t\t\t\t)
\t\t\t);
\t\t} catch ( Throwable $e ) {
\t\t\tStockland_DB::execute_query( 'ROLLBACK' );
\t\t\tStockland_DB::release_day_lock( $lock );
\t\t\tStockland_DB::release_named_lock( $request_lock );
\t\t\treturn new WP_Error( 'wholesale_failed', $e->getMessage(), array( 'status' => 409 ) );}"""
    wholesale_text = wholesale_replace_once(wholesale_text, marker_anchor, marker_patch, "atomic idempotency marker commit/release")

    wholesale_controller.write_text(wholesale_text, encoding="utf-8")

    # Align the Owner UI with the Customer Master, invoice, collection and
    # idempotency contract implemented above.
    app_asset = plugin_out / "assets/app.js"
    if not app_asset.is_file():
        raise BuildError("The canonical ERP app bundle is missing.")
    app_text = app_asset.read_text(encoding="utf-8")

    def app_replace_once(old_text, new_text, label):
        nonlocal app_text
        if app_text.count(old_text) != 1:
            raise BuildError("Wholesale UI integration anchor changed (" + label + "); refusing to patch.")
        app_text = app_text.replace(old_text, new_text)

    app_replace_once(
        "finance:null,financeLoaded:false,unreadNotifications:0",
        "finance:null,financeLoaded:false,financeLoading:false,unreadNotifications:0",
        "finance loading state"
    )
    app_replace_once(
        "async function loadFinance(force){\nconst viewAtStart=state.view;\ntry{",
        "async function loadFinance(force){\nconst viewAtStart=state.view;\nstate.financeLoading=true;\ntry{",
        "finance bootstrap start"
    )
    app_replace_once(
        "state.financeLoaded=true;\nif(force||(viewAtStart==='finance'&&state.view==='finance'))render();\n}catch(e){toast(e.message,true)}",
        "state.financeLoaded=true;state.financeLoading=false;\nif(force||(viewAtStart==='finance'&&state.view==='finance')||(viewAtStart==='wholesale'&&state.view==='wholesale'))render();\n}catch(e){state.financeLoading=false;toast(e.message,true)}",
        "finance bootstrap completion"
    )
    app_replace_once(
        "const seed=state.wholesalePrefill||{};",
        """const seed=state.wholesalePrefill||{},f=state.finance||{};
const customers=(Array.isArray(f.customer_rows)?f.customer_rows:[]).filter(x=>x&&Number(x.id)>0);
const customerOptions=customers.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.customer_name||('Customer #'+x.id))+' · '+esc(x.customer_code||'')+' · AR '+money(x.balance||0)+'</option>').join('');""",
        "Customer Master form data"
    )
    app_replace_once(
        """'<div class="sl-panel"><div class="sl-block-head"><div><div class="sl-eyebrow">OWNER-AUTHORIZED TRANSACTION</div><h3>Complete a wholesale sale</h3><small>Only the Owner may submit. Server recalculates protected surplus at submission.</small></div><button class="sl-btn sl-btn-sm" type="button" data-view="dashboard">Back to Owner dashboard</button></div><form id="whForm" class="sl-form"><div class="sl-field"><label>Customer</label><input name="customer" maxlength="190" required></div>""",
        """'<div class="sl-panel"><div class="sl-block-head"><div><div class="sl-eyebrow">OWNER-AUTHORIZED TRANSACTION</div><h3>Complete a wholesale sale</h3><small>Only the Owner may submit. Every sale creates a Customer Master-linked AR invoice; actual collections are posted and allocated in the same transaction.</small></div><button class="sl-btn sl-btn-sm" type="button" data-view="dashboard">Back to Owner dashboard</button></div><form id="whForm" class="sl-form"><input type="hidden" name="request_key" value="'+esc(newRequestKey())+'"><div class="sl-field"><label>Customer Master account</label><select name="customer_id" required><option value="">Select a Customer Master account…</option>'+customerOptions+'</select></div>""",
        "Customer Master field"
    )
    app_replace_once(
        """<div class="sl-field"><label>Sale quantity</label><input name="quantity" type="number" min="1" step="1" value="'+esc(seed.quantity||'')+'" required></div>""",
        """<div class="sl-field"><label>Sale quantity</label><input name="quantity" type="number" min="0.01" step="0.01" inputmode="decimal" value="'+esc(seed.quantity||'')+'" required></div>""",
        "wholesale decimal quantity input"
    )
    app_replace_once(
        """<div class="sl-field"><label>Payment status</label><select name="payment_status"><option>Paid</option><option selected>Unpaid</option><option>Partial</option></select></div>""",
        """<div class="sl-field"><label>Settlement</label><div class="sl-notice">The sale creates a Customer Master-linked Accounts Receivable invoice. Record collections in Accounting → Payments; Management submits and a different Stockland Owner approves them before the receivable is reduced.</div></div>""",
        "real payment amount/method inputs"
    )
    render_anchor = "if(state.view==='dashboard'&&state.boot.user?.role==='owner'&&state.boot.user?.capabilities?.wholesale)loadWholesaleSurplusAdvice(false);"
    if app_text.count(render_anchor) != 1:
        raise BuildError("Wholesale Customer Master finance bootstrap render anchor changed.")
    app_text = app_text.replace(render_anchor, render_anchor + "\nif(state.view==='wholesale'&&!state.financeLoaded&&!state.financeLoading)loadFinance(true);")

    app_replace_once(
        """ const d=Object.fromEntries(fd),sku=String(d.sku||'').trim(),quantity=Number(d.quantity);
 if(!sku||!Number.isFinite(quantity)||quantity<=0)throw new Error('Select a live Product Master SKU and enter a positive sale quantity.');""",
        r""" const d=Object.fromEntries(fd),sku=String(d.sku||'').trim(),quantityRaw=String(d.quantity||'').trim(),quantity=Number(quantityRaw);
 const customer=(Array.isArray(state.finance?.customer_rows)?state.finance.customer_rows:[]).find(x=>Number(x.id)===Number(d.customer_id));
 if(!customer)throw new Error('Select an existing Customer Master account. Free-text customers cannot create an Accounts Receivable balance.');
 if(!sku||!Number.isFinite(quantity)||quantity<=0||!/^\d{1,10}(?:\.\d{1,2})?$/.test(quantityRaw))throw new Error('Select a live Product Master SKU and enter a positive quantity with no more than two decimal places.');""",
        "Customer Master submit validation"
    )
    app_replace_once(
        """ const payload={...d,sku,quantity,advisory_surplus_qty:safe};
 if(String(d.price??'').trim()!==''){payload.price=Number(d.price)}else{delete payload.price}""",
        """ const payload={customer_id:Number(customer.id),customer:String(customer.customer_name||''),request_key:String(d.request_key||newRequestKey()),sku,quantity:quantityRaw,advisory_surplus_qty:safe};
 if(String(d.price??'').trim()!==''){payload.price=String(d.price).trim()}else{delete payload.price}""",
        "Customer Master and payment submission payload"
    )
    app_replace_once(
        """const saved=await api('/wholesale',{method:'POST',body:JSON.stringify(payload)});state.wholesalePrefill=null;state.wholesaleAdvice=null;successMessage='Wholesale sale '+String(saved.sale_id||'')+' completed and posted through the existing order, stock ledger, accounting and audit workflow.';""",
        """const saved=await api('/wholesale',{method:'POST',body:JSON.stringify(payload)});state.wholesalePrefill=null;state.wholesaleAdvice=null;state.financeLoaded=false;successMessage='Wholesale sale '+String(saved.sale_id||'')+' posted. Customer AR invoice '+String(saved.invoice_number||saved.invoice_id||'')+' remains UNPAID with outstanding '+money(saved.outstanding_amount||0)+'. '+(saved.replayed?'The original posted transaction was returned; no duplicate sale was created.':'To record a collection, use Accounting → Payments; Management submits it for independent Owner approval.');""",
        "invoice/payment success response"
    )
    app_asset.write_text(app_text, encoding="utf-8")

    # Keep the existing Management -> independent Owner payment maker-checker
    # workflow. After its decision, sync linked wholesale sale status from posted
    # AR allocations; pending/rejected payments never reduce the wholesale balance.
    accounting_controller = plugin_out / "includes/rest/class-rest-accounting.php"
    if not accounting_controller.is_file():
        raise BuildError("The canonical accounting REST controller is missing.")
    accounting_text = accounting_controller.read_text(encoding="utf-8")
    payment_decision_anchor = """\t\t\tif ( ! Stockland_Audit::log( get_current_user_id(), null, 'APPROVE' === $action ? 'FINANCE_PAYMENT_APPROVE' : 'FINANCE_PAYMENT_REJECT', null, $amount, 'PENDING', $next, 'REJECT' === $action ? $note : 'Owner approved; GL journal ' . $journal, 'PAY' . $id ) ) {"""
    payment_decision_patch = """\t\t\tif ( 'CUSTOMER' === $type ) {
\t\t\t\t$ar_allocations = Stockland_DB::read_results(
\t\t\t\t\t$wpdb->prepare( "SELECT invoice_id FROM %i WHERE payment_id=%d AND invoice_type='AR' ORDER BY invoice_id", Stockland_DB::table( 'payment_allocations' ), $id ),
\t\t\t\t\tARRAY_A
\t\t\t\t);
\t\t\t\tforeach ( (array) $ar_allocations as $ar_allocation ) {
\t\t\t\t\t$invoice = Stockland_DB::read_row(
\t\t\t\t\t\t$wpdb->prepare( "SELECT id,total_amount,source_type,source_id,customer_id FROM %i WHERE id=%d AND customer_id=%d AND status='POSTED' FOR UPDATE", Stockland_DB::table( 'customer_invoices' ), absint( $ar_allocation['invoice_id'] ?? 0 ), $cid ),
\t\t\t\t\t\tARRAY_A
\t\t\t\t\t);
\t\t\t\t\tif ( ! is_array( $invoice ) || 'WHOLESALE_SALE' !== (string) $invoice['source_type'] || '' === (string) $invoice['source_id'] ) {
\t\t\t\t\t\tcontinue;
\t\t\t\t\t}
\t\t\t\t\t$posted_allocated = Stockland_DB::read_var(
\t\t\t\t\t\t$wpdb->prepare( "SELECT COALESCE(SUM(a.amount),0) FROM %i a INNER JOIN %i p ON p.id=a.payment_id WHERE a.invoice_type='AR' AND a.invoice_id=%d AND p.payment_type='CUSTOMER' AND p.status='POSTED'", Stockland_DB::table( 'payment_allocations' ), $pt, (int) $invoice['id'] )
\t\t\t\t\t);
\t\t\t\t\t$total_minor = Stockland_Money::minor( $invoice['total_amount'] );
\t\t\t\t\t$paid_minor = Stockland_Money::minor( $posted_allocated );
\t\t\t\t\t$wholesale_payment_status = $paid_minor <= 0 ? 'UNPAID' : ( $paid_minor >= $total_minor ? 'PAID' : 'PARTIAL' );
\t\t\t\t\tif ( false === Stockland_DB::update_record(
\t\t\t\t\t\tStockland_DB::table( 'wholesale_sales' ),
\t\t\t\t\t\tarray( 'payment_status' => $wholesale_payment_status ),
\t\t\t\t\t\tarray( 'sale_id' => (string) $invoice['source_id'] )
\t\t\t\t\t) ) {
\t\t\t\t\t\tthrow new Exception( 'Wholesale settlement status could not be synchronized from approved AR allocations.' );
\t\t\t\t\t}
\t\t\t\t}
\t\t\t}
\t\t\tif ( ! Stockland_Audit::log( get_current_user_id(), null, 'APPROVE' === $action ? 'FINANCE_PAYMENT_APPROVE' : 'FINANCE_PAYMENT_REJECT', null, $amount, 'PENDING', $next, 'REJECT' === $action ? $note : 'Owner approved; GL journal ' . $journal, 'PAY' . $id ) ) {"""
    if accounting_text.count(payment_decision_anchor) != 1:
        raise BuildError("Wholesale payment settlement sync anchor changed; refusing to alter canonical finance approval.")
    accounting_text = accounting_text.replace(payment_decision_anchor, payment_decision_patch)

    # Customer receipts must use the same Management-only maker authority as
    # supplier payments. A Stockland Owner can approve them, but cannot create
    # their own payment and then bypass the independent maker/checker separation.
    customer_payment_anchor = "if ( 'CUSTOMER' === $type && ! $cid ) {"
    if accounting_text.count(customer_payment_anchor) != 2:
        raise BuildError("Customer payment authority anchor changed; refusing to alter the Finance maker/checker boundary.")
    customer_payment_guard = """    if ( 'CUSTOMER' === $type && ! Stockland_Authority::can_prepare_finance( 'stockland_manage_payments' ) ) {
        return new WP_Error( 'forbidden', 'Customer receipts are Management-entered and require separate Owner approval.', array( 'status' => 403 ) );
    }
    if ( 'CUSTOMER' === $type && ! $cid ) {"""
    accounting_text = accounting_text.replace(customer_payment_anchor, customer_payment_guard, 1)
    accounting_controller.write_text(accounting_text, encoding="utf-8")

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
        "assets/agent-panel.js": plugin_out / "assets/agent-panel.js",
        "assets/agent-panel.css": plugin_out / "assets/agent-panel.css",
        "assets/admin-agent.js": plugin_out / "assets/admin-agent.js",
        "assets/admin-agent.css": plugin_out / "assets/admin-agent.css",
    }
    native_brand_file = plugin_out / "includes/class-stockland-brand.php"
    native_brand_text = native_brand_file.read_text(encoding="utf-8") if native_brand_file.is_file() else ""
    native_brand = "class Stockland_Brand" in native_brand_text
    if not native_brand:
        overlay["class-stockland-branding.php"] = plugin_out / "includes/class-stockland-branding.php"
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
    if not native_brand and branding_include not in bootstrap_text:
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

    # Keep the canonical ERP's native branding service as the single source of truth.
    # Only older canonical snapshots without Stockland_Brand receive the compatibility adapter.
    rest_app = plugin_out / "includes/rest/class-rest-app.php"
    if not rest_app.is_file():
        raise BuildError("The canonical ERP REST application controller is missing.")
    rest_text = rest_app.read_text(encoding="utf-8")
    if native_brand:
        native_rest_contract = (
            "'/app/brand/logo'",
            "Stockland_Brand::store_logo(",
            "Stockland_Brand::save_setting(",
            "Stockland_Brand::logo_url()",
            "Stockland_Brand::name()",
            "Stockland_Audit::log(",
            "current_user_can( 'stockland_manage_settings' )",
            "function brand_logo_reset(",
        )
        if any(marker not in rest_text for marker in native_rest_contract):
            raise BuildError("The canonical native Stockland_Brand REST/settings implementation is incomplete.")
        if "Stockland_Branding::" in rest_text or "'/app/branding/logo'" in rest_text:
            raise BuildError("A duplicate legacy ERP branding REST API is present in a native-brand source.")
    else:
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
    owner_reference = config.get("owner_protected_reference", {})
    upgrade_readme = f"""# Stockland ERP 16.2.18 integrated agent/technology upgrade

This is an additive plugin upgrade for the existing Stockland ERP 16.2.18 application. It installs into the existing `stockland-erp-app` plugin directory; it is not a second ERP, a new core version, or a replacement Master Installer.

## Exact source and build identity

The build creates a fresh Master Installer from the exact Owner-designated canonical ERP delivery checkout, then applies this workbench's deterministic agent/technology overlay. The values below are generated from this build's actual inputs and Git checkout; they are not copied from a previous package.

- Canonical source repository: `aistockland-web/Erp-version-16.1.89`
- Canonical source branch: `{source_branch}`
- Canonical source commit: `{source_commit}`
- Fresh source Master Installer SHA-256: `{source_hash_before}`
- Fresh source Master Installer size: `{source_zip.stat().st_size}` bytes
- Source build identity: `{source_build_id}`
- Workbench overlay repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Workbench overlay branch: `{branch}`
- Workbench overlay commit: `{commit}`
- Integrated upgrade ZIP SHA-256: recorded in the build receipt and adjacent .sha256 sidecar after ZIP creation; it is deliberately not embedded in its own ZIP.

The build verifies the generated source ZIP before and after overlay processing. The package manifest records the same source and overlay identities and a SHA-256 inventory of packaged files.

## Separate immutable Owner reference

The Owner-protected installer is retained independently as a reference and rollback identity. It is not the freshly generated source ZIP used above and is never rewritten by this build.

- Owner reference artifact ID: `{owner_reference.get("artifact_id", "NOT RECORDED")}`
- Owner reference source workflow run: `{owner_reference.get("workflow_run_id", "NOT RECORDED")}`
- Owner reference inner installer SHA-256: `{owner_reference.get("inner_installer_sha256", "NOT RECORDED")}`
- Owner reference outer artifact SHA-256: `{owner_reference.get("outer_artifact_sha256", "NOT RECORDED")}`
- Immutable reference flag: `{str(bool(owner_reference.get("immutable", False))).lower()}`

The historical in-workbench installer snapshot is retained separately and is not an active build input. Never substitute its checksum for the generated source or the Owner reference.

## Included technology and agent components

- The existing ERP plugin and domain services remain the single business system of record.
- The Developer Agent runs controlled engineering tasks in isolated branches and prepares reviewable upgrade packages.
- Five baseline operational specialist profiles are supplied: Product Master, Warehouse/Inventory, Retail/POS, Procurement/Receiving, and Management Intelligence. The v2 registry is intersected with the PHP executable allow-list and existing Stockland role/location permissions.
- Operational agent actions remain bounded to the packaged A0/A1 capability policy. Agents do not independently approve or post business transactions. Daily POS release remains the Branch Manager's sole release authority.
- The first-party PHP worker uses the ERP-owned MySQL queue, leases, retries/backoff and idempotency controls; a request-driven fallback remains available. No external queue service, scheduler, second ERP or second business database is required.
- Provider adapters are server-configured and disabled until the Owner explicitly configures them. Provider credentials are not bundled.
- The package includes authenticated multimodal request intake, a persistent conversation archive, explicitly opt-in user-scoped encrypted personal memory, privacy-minimized Owner observability, and authenticated read-only MCP tools.
- The private document library encrypts original files outside the web root and encrypts extracted search chunks in the ERP database. It provides permission-scoped keyword retrieval and supported PDF/Office/text extraction. OCR is optional and requires local Poppler/Tesseract; unavailable OCR is reported as `NEEDS_OCR`. Vector/semantic retrieval, embeddings and RAG are not included.
- Installation-local ERP/business identity and validated logo settings are included. The Management Intelligence layout correction is presentation-only.
- An idempotent legacy wholesale-sales migration adds/indexes `variant_id`, backfills it from Product Master by SKU, verifies the repaired schema, and keeps operational REST routes closed while repair fails. The wholesale sale insert retains the Product Master variant ID.

The embedded manifest and SBOM enumerate the actual packaged files and components. The registry does not create unimplemented garment-role capabilities merely by declaring a profile.

## Verification and known acceptance boundaries

The integrated CI workflow verifies the package on PHP 8.3 and 8.4, with disposable MariaDB 10.11 and MySQL 8.0 install/upgrade lanes, static/security contracts, packaged PHP lint, integration/business E2E, archive CRC and SHA-256 receipts.

The current CI workflow does not perform interactive Codespaces verification or a real browser-driven UI smoke with screenshots. Those remain separate acceptance steps. Per-capability timeout enforcement, vector/RAG search, additional cloud-provider adapters and OAuth lifecycle, shared curated memory, distributed tracing/host metrics/external alerting, and measured numerical production-capacity certification are not claimed as completed here.

The build receipt status is `BUILD_CREATED_NOT_RELEASE_ACCEPTED`. CI success is evidence for this exact package and tested commit; it is not a live production installation, formal release, database migration approval, Owner business acceptance or permission to replace the protected Owner reference.
"""
    write_text(plugin_out / README_NAME, upgrade_readme)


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
            archive_path("includes/class-stockland-agent-observability.php"),
            archive_path("includes/class-stockland-agent-registry-store.php"),
            archive_path("includes/providers.json"),
            archive_path("includes/class-stockland-server-automation.php"),
            archive_path("includes/cli/stockland-erp-worker.php"),
            archive_path("includes/class-stockland-developer-agent-admin.php"),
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
        if native_brand:
            required.add(archive_path("includes/class-stockland-brand.php"))
        else:
            required.add(archive_path("includes/class-stockland-branding.php"))
        missing = sorted(required - names)
        if missing:
            raise BuildError(f"Integrated upgrade archive is missing required components: {missing}")
        unexpected_root_files = sorted(name for name in names if not name.startswith(PLUGIN_FOLDER + "/"))
        if unexpected_root_files:
            raise BuildError(f"Integrated upgrade archive has files outside the existing plugin directory: {unexpected_root_files}")
        packaged_entry = built.read(archive_path(EXPECTED_PLUGIN)).decode("utf-8", errors="replace")
        automation_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';"
        branding_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-branding.php';"
        if gateway_include not in packaged_entry or developer_include not in packaged_entry or automation_include not in packaged_entry:
            raise BuildError("Packaged bootstrap does not load both agent planes and native automation.")
        packaged_rest_app = built.read(archive_path("includes/rest/class-rest-app.php")).decode("utf-8", errors="replace")
        if native_brand:
            if branding_include in packaged_entry:
                raise BuildError("A duplicate legacy branding adapter was loaded over the canonical Stockland_Brand service.")
            packaged_branding = built.read(archive_path("includes/class-stockland-brand.php")).decode("utf-8", errors="replace")
            for marker in ("class Stockland_Brand", "function name()", "function short_name()", "function tagline()", "function logo_url()", "function store_logo(", "MAX_LOGO_BYTES"):
                if marker not in packaged_branding:
                    raise BuildError("Canonical installation branding contract is missing: " + marker)
            for marker in ("'/app/brand/logo'", "Stockland_Brand::store_logo(", "Stockland_Brand::logo_url()", "Stockland_Brand::name()", "Stockland_Audit::log("):
                if marker not in packaged_rest_app:
                    raise BuildError("Packaged canonical branding API is incomplete: " + marker)
        else:
            if branding_include not in packaged_entry:
                raise BuildError("Packaged bootstrap omits the legacy installation branding adapter.")
            packaged_branding = built.read(archive_path("includes/class-stockland-branding.php")).decode("utf-8", errors="replace")
            for marker in ("class Stockland_Branding", "function erp_name()", "function company_name()", "function logo_url()", "function upload_logo(", "stockland_manage_settings", "Stockland_Settings::update"):
                if marker not in packaged_branding:
                    raise BuildError("Packaged installation branding contract is missing: " + marker)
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
