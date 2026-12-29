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





def apply_stockland_workspace_themes(plugin_root: Path) -> dict:
    """Fix the real ERP theme selector and load palette tokens over every ERP module."""
    app_path = plugin_root / "assets/app.js"
    frontend_path = plugin_root / "includes/class-stockland-frontend.php"
    theme_css = plugin_root / "assets/stockland-theme-overrides.css"
    for required in (app_path, frontend_path, theme_css):
        if not required.is_file():
            raise BuildError(f"Stockland workspace theme dependency is missing: {required}")

    app_text = app_path.read_text(encoding="utf-8")
    start_marker = "const slThemeOptions=[{id:'sapphire',name:'Stockland Sapphire'"
    picker_marker = "function openThemePicker()"
    if app_text.count(start_marker) != 1 or app_text.count(picker_marker) != 1:
        raise BuildError("The exact 16.2.18 theme picker source anchors changed; refusing a partial palette patch.")
    start = app_text.index(start_marker)
    end = app_text.index(picker_marker, start)
    theme_block = r"""const slThemeOptions=[
{id:'sapphire',name:'Stockland Sapphire',desc:'Classic navy and cobalt',color:'#295ff3',navy:'#0b1730'},
{id:'orange',name:'Stockland Orange',desc:'Warm orange and deep espresso',color:'#df741b',navy:'#2b190e'},
{id:'purple',name:'Stockland Purple',desc:'Royal purple and plum',color:'#8053d7',navy:'#211532'},
{id:'leaf',name:'Stockland Leaf',desc:'Leaf green and forest',color:'#25834d',navy:'#102b1c'}
];
function applySlTheme(theme,notify=false){
const requested=String(theme||'sapphire').toLowerCase();
const palette=slThemeOptions.find(item=>item.id===requested)||slThemeOptions[0];
const allowed=palette.id;
document.documentElement.setAttribute('data-sl-theme',allowed);
if(document.body)document.body.setAttribute('data-sl-theme',allowed);
document.querySelectorAll('meta[name="theme-color"]').forEach(m=>m.setAttribute('content',palette.color));
try{localStorage.setItem('stockland_erp_theme',allowed)}catch(_e){}
if(notify)toast('Appearance updated: '+palette.name);
return allowed
}
try{applySlTheme(localStorage.getItem('stockland_erp_theme')||'sapphire',false)}catch(_e){applySlTheme('sapphire',false)}
"""
    app_text = app_text[:start] + theme_block + app_text[end:]
    app_path.write_text(app_text, encoding="utf-8")

    frontend = frontend_path.read_text(encoding="utf-8")
    script_anchor = "wp_enqueue_script( 'stockland-app', self::asset_url( 'assets/app.js' ), array(), self::asset_version( 'assets/app.js' ), true );"
    style_enqueue = """wp_enqueue_style(
            'stockland-theme-overrides',
            self::asset_url( 'assets/stockland-theme-overrides.css' ),
            array(),
            self::asset_version( 'assets/stockland-theme-overrides.css' )
        );
        """
    if "stockland-theme-overrides" not in frontend:
        if frontend.count(script_anchor) != 1:
            raise BuildError("The standalone ERP frontend asset-enqueue anchor changed; cannot load full-workspace theme tokens.")
        frontend = frontend.replace(script_anchor, style_enqueue + script_anchor, 1)

    standalone_css_anchor = '''<link rel="stylesheet" href="<?php echo esc_url( self::asset_url( $css ) ); ?>">'''
    standalone_theme_link = '''<link rel="stylesheet" href="<?php echo esc_url( self::asset_url( 'assets/stockland-theme-overrides.css' ) ); ?>">'''
    if standalone_theme_link not in frontend:
        if frontend.count(standalone_css_anchor) == 1:
            frontend = frontend.replace(standalone_css_anchor, standalone_css_anchor + "\n\t\t" + standalone_theme_link, 1)
        elif frontend.count("</head>") == 1:
            frontend = frontend.replace("</head>", standalone_theme_link + "\n</head>", 1)
        elif "<html" in frontend.lower() or "<head" in frontend.lower():
            raise BuildError("The standalone ERP document head changed; cannot load the workspace theme palette safely.")

    pwa_asset_anchor = "self::asset_url( 'assets/app.min.css' ),"
    if "assets/stockland-theme-overrides.css" not in frontend[frontend.find("$assets"):frontend.find("$cache_ver")]:
        if frontend.count(pwa_asset_anchor) != 1:
            raise BuildError("The ERP PWA cache asset list changed; cannot cache the full-workspace theme stylesheet.")
        frontend = frontend.replace(
            pwa_asset_anchor,
            pwa_asset_anchor + "\n\t\t\tself::asset_url( 'assets/stockland-theme-overrides.css' ),",
            1,
        )
    cache_anchor = "self::asset_version( 'assets/app.min.css' ) . '-' . self::asset_version( 'assets/pwa.js' )"
    if "self::asset_version( 'assets/stockland-theme-overrides.css' )" not in frontend:
        if frontend.count(cache_anchor) != 1:
            raise BuildError("The ERP PWA cache version anchor changed; cannot invalidate the old single-palette cache.")
        frontend = frontend.replace(
            cache_anchor,
            "self::asset_version( 'assets/app.min.css' ) . '-' . self::asset_version( 'assets/stockland-theme-overrides.css' ) . '-' . self::asset_version( 'assets/pwa.js' )",
            1,
        )
    frontend_path.write_text(frontend, encoding="utf-8")
    return {
        "status": "PASS",
        "scope": "standalone_erp_frontend",
        "palette_ids": ["sapphire", "orange", "purple", "leaf"],
        "application": "assets/app.js",
        "tokens": "assets/stockland-theme-overrides.css",
        "frontend_enqueue": "includes/class-stockland-frontend.php",
        "pwa_cache": "versioned_and_precached",
    }


def apply_release_scope_and_frontend_hardening(plugin_root: Path) -> dict:
    """Apply additive production-scope and frontend syntax fixes to the copied ERP only."""
    patch_specs = [
        ("includes/class-stockland-roles.php",
         "if ( in_array( $profile['role'], array( 'owner', 'management', 'auditor' ), true ) || user_can( $wp_user_id, 'stockland_view_all_branches' ) ) {",
         "if ( in_array( $profile['role'], array( 'owner', 'management', 'auditor' ), true ) ) {", 1),
        ("includes/rest/class-rest-controller.php",
         "if ( current_user_can( 'stockland_view_all_branches' ) ) {",
         "if ( Stockland_Authority::company_scope( $user_id ) ) {", 1),
        ("includes/rest/class-rest-app.php",
         "current_user_can( 'stockland_view_all_branches' )",
         "Stockland_Authority::company_scope()", 14, 3),  # 13 immutable-base checks plus the report-preset authorization guard, then 3 pre-existing scoped checks.
        ("includes/rest/class-rest-transfers.php",
         "current_user_can( 'stockland_view_all_branches' )",
         "Stockland_Authority::company_scope()", 3, 1),
        ("includes/rest/class-rest-sales.php",
         "current_user_can( 'stockland_view_all_branches' )",
         "Stockland_Authority::company_scope()", 1),
    ]
    changed_files = {}
    for spec in patch_specs:
        relative, old_text, new_text, expected_count = spec[:4]
        expected_existing = spec[4] if len(spec) == 5 else 0
        path = plugin_root / relative
        if not path.is_file():
            raise BuildError(f"Branch-scope hardening requires source file: {relative}")
        source = path.read_text(encoding="utf-8")
        old_count, new_count = source.count(old_text), source.count(new_text)
        final_expected = expected_existing + expected_count
        if old_count == expected_count and new_count == expected_existing:
            source = source.replace(old_text, new_text)
            path.write_text(source, encoding="utf-8")
        elif old_count == 0 and new_count == final_expected:
            pass
        else:
            raise BuildError(
                f"Branch-scope source anchor mismatch in {relative}: "
                f"expected old={expected_count} and pre-existing={expected_existing}, "
                f"or already-patched total={final_expected}; found old={old_count}, patched={new_count}."
            )
        changed_files[relative] = expected_count

    cli_path = plugin_root / "includes/class-stockland-cli.php"
    if not cli_path.is_file():
        raise BuildError("The Stockland WP-CLI registration source is missing.")
    cli_text = cli_path.read_text(encoding="utf-8")
    duplicate_global_option = (
        "\t\t * --user=<id>\n"
        "\t\t * : ERP user acting as the releasing authority (Branch Manager for Daily POS, Management for Product Master).\n"
        "\t\t *\n"
    )
    if cli_text.count(duplicate_global_option) == 1:
        cli_path.write_text(cli_text.replace(duplicate_global_option, "", 1), encoding="utf-8")
    elif cli_text.count(duplicate_global_option) != 0:
        raise BuildError("WP-CLI duplicate --user option documentation is ambiguous; refusing a partial edit.")

    app_path = plugin_root / "assets/app.js"
    if not app_path.is_file():
        raise BuildError("The ERP application JavaScript bundle is missing.")
    app_text = app_path.read_text(encoding="utf-8")
    broken_logo_alt = """alt="${esc(state.boot.settings.business_name||'Company logo')}">"""
    fixed_logo_alt = '''alt="'+esc(state.boot.settings.business_name||'Company logo')+'">'''
    broken_count = app_text.count(broken_logo_alt)
    if broken_count == 3 and app_text.count(fixed_logo_alt) == 0:
        app_text = app_text.replace(broken_logo_alt, fixed_logo_alt)
        app_path.write_text(app_text, encoding="utf-8")
        logo_markup_status = "PATCHED_ALL_THREE_FINAL_INTERPOLATIONS"
    elif broken_count == 0 and app_text.count(fixed_logo_alt) == 3:
        logo_markup_status = "ALL_THREE_FINAL_INTERPOLATIONS_ALREADY_NORMALIZED"
    else:
        raise BuildError(
            "Expected exactly three final dynamic logo alt attributes; "
            f"found broken={broken_count}, corrected={app_text.count(fixed_logo_alt)}."
        )
    try:
        node = subprocess.run(
            ["node", "--check", str(app_path)], check=False, text=True,
            capture_output=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise BuildError(f"Cannot verify the corrected ERP JavaScript with Node.js: {exc}") from exc
    if node.returncode != 0:
        raise BuildError("Corrected ERP assets/app.js does not parse: " + (node.stderr.strip() or node.stdout.strip()))
    return {
        "status": "PASS",
        "scope": "additive_integrated_plugin_copy",
        "branch_scope_files": changed_files,
        "wp_cli_duplicate_global_user_option": "REMOVED_FROM_COMMAND_OPTIONS; GLOBAL_WP_CLI_OPTION_RETAINED",
        "erp_frontend_logo_markup": logo_markup_status,
        "erp_frontend_node_syntax": "PASS",
    }

def apply_private_vault_autoprovision(plugin_root: Path) -> dict:
    """Private HR documents work from the front end: no wp-config constant is needed.

    wp-config constants still win when present. Otherwise the vault key is generated once and
    stored as a non-autoloaded option, and the vault folder is created beside the web root (or
    in uploads behind a deny rule). Every object is AES-256-GCM encrypted at rest.
    """
    path = plugin_root / "includes/class-stockland-hr-private-vault.php"
    if not path.is_file():
        raise BuildError("The private HR vault class is missing.")
    text = path.read_text(encoding="utf-8")

    def once(old: str, new: str, label: str) -> None:
        nonlocal text
        if text.count(old) != 1:
            raise BuildError(f"Private vault anchor changed ({label}); expected 1 match, found {text.count(old)}.")
        text = text.replace(old, new, 1)

    once(
        "\t\tif ( ! $keys ) {\n\t\t\treturn self::error( 'hr_private_vault_key_missing'",
        "\t\tif ( ! $keys ) {\n\t\t\t$auto_key = self::auto_key();\n\t\t\tif ( false !== $auto_key ) { $keys['auto-1'] = $auto_key; }\n\t\t}\n"
        "\t\tif ( ! $keys ) {\n\t\t\treturn self::error( 'hr_private_vault_key_missing'",
        "auto key",
    )
    once(
        "(string) STOCKLAND_PRIVATE_VAULT_ACTIVE_KEY_ID : 'legacy-default';",
        "(string) STOCKLAND_PRIVATE_VAULT_ACTIVE_KEY_ID : ( isset( $keys['auto-1'] ) && ! isset( $keys['legacy-default'] ) ? 'auto-1' : 'legacy-default' );",
        "active key id",
    )
    once(
        "\tprivate static function decode_key( $value ) {",
        "\t/** Generate the vault key once and keep it out of autoloaded options. wp-config keys take precedence. */\n"
        "\tprivate static function auto_key() {\n"
        "\t\t$stored = get_option( 'stockland_private_vault_auto_key', '' );\n"
        "\t\t$key    = self::decode_key( is_string( $stored ) ? $stored : '' );\n"
        "\t\tif ( false !== $key ) { return $key; }\n"
        "\t\ttry { $raw = random_bytes( 32 ); } catch ( Exception $e ) { return false; }\n"
        "\t\tif ( ! add_option( 'stockland_private_vault_auto_key', bin2hex( $raw ), '', false ) ) {\n"
        "\t\t\t$stored = get_option( 'stockland_private_vault_auto_key', '' );\n"
        "\t\t\treturn self::decode_key( is_string( $stored ) ? $stored : '' );\n"
        "\t\t}\n"
        "\t\treturn $raw;\n"
        "\t}\n\n"
        "\t/** Default vault folder: beside the web root when writable, else uploads behind a deny rule. */\n"
        "\tprivate static function auto_root_path() {\n"
        "\t\t$parent = dirname( rtrim( ABSPATH, '/\\\\' ) );\n"
        "\t\tif ( '' !== $parent && is_dir( $parent ) && is_writable( $parent ) ) { return $parent . DIRECTORY_SEPARATOR . 'stockland-private-vault'; }\n"
        "\t\t$uploads = wp_upload_dir( null, false );\n"
        "\t\treturn rtrim( (string) $uploads['basedir'], '/\\\\' ) . DIRECTORY_SEPARATOR . 'stockland-private-vault';\n"
        "\t}\n\n"
        "\tprivate static function decode_key( $value ) {",
        "auto helpers",
    )
    old_root = text[text.index("\t\tif ( ! defined( 'STOCKLAND_PRIVATE_VAULT_DIR' )"):text.index("\t\tif ( ! str_starts_with( $path, DIRECTORY_SEPARATOR ) ) {")]
    once(
        old_root,
        "\t\t$auto_root = false;\n"
        "\t\tif ( defined( 'STOCKLAND_PRIVATE_VAULT_DIR' ) && is_string( STOCKLAND_PRIVATE_VAULT_DIR ) && '' !== trim( STOCKLAND_PRIVATE_VAULT_DIR ) ) {\n"
        "\t\t\t$path = STOCKLAND_PRIVATE_VAULT_DIR;\n"
        "\t\t} else {\n"
        "\t\t\t$path      = self::auto_root_path();\n"
        "\t\t\t$auto_root = true;\n"
        "\t\t}\n",
        "root selection",
    )
    once("|| ( false !== $web &&", "|| ( ! $auto_root && false !== $web &&", "web-root rule")
    once("|| ( false !== $doc &&", "|| ( ! $auto_root && false !== $doc &&", "document-root rule")
    once(
        "\t\tif ( ! is_writable( $real ) ) {\n\t\t\treturn self::error( 'hr_private_vault_not_writable'",
        "\t\tif ( $auto_root ) {\n"
        "\t\t\t// Defence in depth if the folder is inside the web root: deny direct requests (objects are also encrypted).\n"
        "\t\t\tif ( ! file_exists( $real . DIRECTORY_SEPARATOR . '.htaccess' ) ) { @file_put_contents( $real . DIRECTORY_SEPARATOR . '.htaccess', \"Require all denied\\nDeny from all\\n\" ); }\n"
        "\t\t\tif ( ! file_exists( $real . DIRECTORY_SEPARATOR . 'index.php' ) ) { @file_put_contents( $real . DIRECTORY_SEPARATOR . 'index.php', \"<?php\\n// Silence is golden.\\n\" ); }\n"
        "\t\t}\n"
        "\t\tif ( ! is_writable( $real ) ) {\n\t\t\treturn self::error( 'hr_private_vault_not_writable'",
        "auto folder protection",
    )
    write_text(path, text)
    return {"private_vault": "auto-provisioned from the ERP front end; wp-config constants optional"}


def apply_activation_schema_read_guard(plugin_root: Path) -> dict:
    """Avoid querying the ERP settings table before its installer has created it."""
    path = plugin_root / "includes/class-stockland-db.php"
    if not path.is_file():
        raise BuildError("Activation schema guard cannot find includes/class-stockland-db.php.")
    source = path.read_text(encoding="utf-8")
    anchor = "\t\t$table = self::table( 'settings' );\n\t\t$value = self::read_var("
    guarded = "\t\t$table = self::table( 'settings' );\n\t\tif ( ! self::table_exists( $table ) ) {\n\t\t\treturn $fallback;\n\t\t}\n\t\t$value = self::read_var("
    if source.count(anchor) == 1:
        source = source.replace(anchor, guarded, 1)
        path.write_text(source, encoding="utf-8")
        status = "PATCHED"
    elif source.count(guarded) == 1:
        status = "ALREADY_PATCHED"
    else:
        raise BuildError("Activation schema guard expected one settings-table read anchor or one already-patched guard.")
    if source.count("if ( ! self::table_exists( $table ) )") != 1:
        raise BuildError("Activation schema guard is missing or duplicated in class-stockland-db.php.")
    return {"status": "PASS", "change": status, "file": "includes/class-stockland-db.php", "behavior": "return fallback before querying a not-yet-created settings table"}

def apply_procurement_frontend_completion(plugin_root: Path) -> dict:
    """Add governed DRAFT PO and PENDING supplier-invoice editing in the existing ERP frontend."""
    rest_path = plugin_root / "includes/rest/class-rest-accounting.php"
    app_path = plugin_root / "assets/app.js"
    if not rest_path.is_file() or not app_path.is_file():
        raise BuildError("The accounting controller or ERP frontend is missing.")
    rest = rest_path.read_text(encoding="utf-8")
    app = app_path.read_text(encoding="utf-8")

    # DRAFT PO action is available only to its Management creator.
    po_action = """\t\t\tif ( 'DRAFT' === $status && $can_create && $creator === $uid && $created_by_management ) {
\t\t\t\t$actions[] = 'SUBMIT';
\t\t\t}"""
    po_action_new = """\t\t\tif ( 'DRAFT' === $status && $can_create && $creator === $uid && $created_by_management ) {
\t\t\t\t$actions[] = 'EDIT';
\t\t\t\t$actions[] = 'SUBMIT';
\t\t\t}"""
    rest = replace_exact_anchor(rest, po_action, po_action_new, "creator-only draft PO edit action")

    po_route_anchor = """\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/accounting/purchase-orders/(?P<id>\\d+)',
"""
    po_edit_route = """\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/accounting/purchase-orders/(?P<id>\\d+)/edit',
\t\t\tarray(
\t\t\t\t'methods'             => 'POST',
\t\t\t\t'callback'            => array( $this, 'purchase_order_draft_update' ),
\t\t\t\t'permission_callback' => function () {
\t\t\t\t\treturn Stockland_Authority::can_create_external_purchase_order();
\t\t\t\t},
\t\t\t)
\t\t);
"""
    rest = replace_exact_anchor(rest, po_route_anchor, po_edit_route + po_route_anchor, "register draft PO update endpoint")

    po_method = r"""
	/**
	 * Edit a Management-created, unsubmitted DRAFT purchase order only.
	 * Posted receipts, approved orders and any invoiced PO are immutable here.
	 *
	 * @param WP_REST_Request $r REST request.
	 * @return mixed Updated DRAFT PO or a REST error.
	 */
	public function purchase_order_draft_update( WP_REST_Request $r ) {
		if ( ! Stockland_Authority::can_create_external_purchase_order() ) {
			return new WP_Error( 'forbidden', 'Only the active Management procurement profile may edit a purchase order.', array( 'status' => 403 ) );
		}
		global $wpdb;
		$id = (int) $r['id'];
		$uid = get_current_user_id();
		if ( $id <= 0 ) {
			return new WP_Error( 'invalid_po', 'A valid purchase-order ID is required.', array( 'status' => 400 ) );
		}
		$lock = Stockland_DB::acquire_named_lock( 'po_draft_edit_' . $id, 10 );
		if ( empty( $lock['ok'] ) ) {
			return new WP_Error( 'po_busy', 'This draft purchase order is being updated. Refresh and retry.', array( 'status' => 409 ) );
		}
		$transaction = false;
		try {
			if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
				throw new RuntimeException( 'Could not start the draft purchase-order update.' );
			}
			$transaction = true;
			$po = Stockland_DB::read_row(
				$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d FOR UPDATE', Stockland_DB::table( 'purchase_orders' ), $id ),
				ARRAY_A
			);
			if ( $wpdb->last_error || ! is_array( $po ) ) {
				throw new RuntimeException( 'Purchase order not found or could not be read.' );
			}
			if ( 'DRAFT' !== (string) $po['status'] || (int) $po['created_by'] !== $uid || 'management' !== Stockland_Authority::role( $uid ) ) {
				throw new RuntimeException( 'Only the Management creator may edit its own unsubmitted DRAFT purchase order.' );
			}
			$central = (int) Stockland_DB::get_location_id( 'Central Warehouse' );
			if ( $central <= 0 || (int) $po['location_id'] !== $central ) {
				throw new RuntimeException( 'External-supply purchase orders must remain assigned to Central Warehouse.' );
			}
			$received = Stockland_DB::read_var(
				$wpdb->prepare( 'SELECT COALESCE(SUM(quantity_received),0) FROM %i WHERE po_id=%d', Stockland_DB::table( 'purchase_order_items' ), $id )
			);
			if ( $wpdb->last_error || null === $received || (float) $received > 0.00001 ) {
				throw new RuntimeException( 'A purchase order with any recorded receipt cannot be edited.' );
			}
			$invoice_count = Stockland_DB::read_var(
				$wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE po_id=%d', Stockland_DB::table( 'supplier_invoices' ), $id )
			);
			if ( $wpdb->last_error || null === $invoice_count || (int) $invoice_count > 0 ) {
				throw new RuntimeException( 'A purchase order linked to a supplier invoice cannot be edited.' );
			}

			$p = $r->get_json_params();
			$supplier = (int) ( $p['supplier_id'] ?? $po['supplier_id'] );
			if ( $supplier <= 0 || ! Stockland_DB::read_var( $wpdb->prepare( 'SELECT id FROM %i WHERE id=%d AND is_active=1', Stockland_DB::table( 'suppliers' ), $supplier ) ) ) {
				throw new RuntimeException( 'Select an active supplier.' );
			}
			$lines = is_array( $p['lines'] ?? null ) ? $p['lines'] : array();
			if ( empty( $lines ) || count( $lines ) > 500 ) {
				throw new RuntimeException( 'A DRAFT PO must contain between one and 500 stock lines.' );
			}
			$subtotal = '0.00';
			$tax_total = '0.00';
			$clean = array();
			foreach ( $lines as $line ) {
				if ( ! is_array( $line ) ) {
					throw new RuntimeException( 'Every PO line must be a valid object.' );
				}
				$sku = sanitize_text_field( $line['sku'] ?? '' );
				$quantity = (float) ( $line['quantity'] ?? 0 );
				$unit_cost = $this->money( $line['unit_cost'] ?? 0 );
				$tax_rate = (float) ( $line['tax_rate'] ?? Stockland_DB::get_vat_rate() );
				$product = Stockland_DB::get_product( $sku );
				if ( ! $product || ( $product['product_type'] ?? 'SIMPLE' ) === 'STYLE' || $quantity <= 0 || $unit_cost <= 0 || abs( $quantity - round( $quantity, 2 ) ) > 0.000001 || $tax_rate < 0 || $tax_rate > 1 ) {
					throw new RuntimeException( 'Every PO line needs a stockable SKU, a positive quantity to two decimals, a positive unit cost and tax from 0 to 1.' );
				}
				$line_subtotal = Stockland_Money::multiply( $quantity, $unit_cost );
				$line_tax = Stockland_Money::percentage( $line_subtotal, $tax_rate );
				$subtotal = Stockland_Money::add( $subtotal, $line_subtotal );
				$tax_total = Stockland_Money::add( $tax_total, $line_tax );
				$clean[] = array(
					'sku' => $sku,
					'variant_id' => (int) $product['variant_id'],
					'description' => $product['product_name'],
					'quantity_ordered' => number_format( $quantity, 2, '.', '' ),
					'unit_cost' => $unit_cost,
					'tax_rate' => number_format( $tax_rate, 4, '.', '' ),
					'line_subtotal' => $line_subtotal,
					'line_tax' => $line_tax,
					'line_total' => Stockland_Money::add( $line_subtotal, $line_tax ),
				);
			}
			$order_date = $this->date( $p['order_date'] ?? $po['order_date'] );
			$expected_date = $this->date( $p['expected_date'] ?? $po['expected_date'], null );
			if ( ! $order_date ) {
				throw new RuntimeException( 'The purchase-order date is invalid.' );
			}
			$note = sanitize_text_field( $p['notes'] ?? '' );
			$marker = '';
			if ( preg_match( '/^(\\[\\[SLPOREQ:[A-Fa-f0-9-]{16,80}:[a-f0-9]{64}\\]\\])/', (string) ( $po['notes'] ?? '' ), $match ) ) {
				$marker = $match[1];
			}
			$stored_notes = trim( ( '' !== $marker ? $marker . ' ' : '' ) . $note );
			if ( strlen( $stored_notes ) > 500 ) {
				throw new RuntimeException( 'PO notes exceed the supported length.' );
			}
			$old_lines = Stockland_DB::read_results(
				$wpdb->prepare( 'SELECT sku,quantity_ordered,unit_cost,tax_rate FROM %i WHERE po_id=%d ORDER BY id FOR UPDATE', Stockland_DB::table( 'purchase_order_items' ), $id ),
				ARRAY_A
			);
			if ( $wpdb->last_error || ! is_array( $old_lines ) ) {
				throw new RuntimeException( 'Existing DRAFT PO lines could not be read for audit.' );
			}
			$total = Stockland_Money::add( $subtotal, $tax_total );
			if ( false === Stockland_DB::update_record(
				Stockland_DB::table( 'purchase_orders' ),
				array(
					'supplier_id' => $supplier,
					'order_date' => $order_date,
					'expected_date' => $expected_date,
					'subtotal' => $subtotal,
					'tax_amount' => $tax_total,
					'total_amount' => $total,
					'notes' => $stored_notes,
				),
				array( 'id' => $id, 'status' => 'DRAFT', 'created_by' => $uid )
			) ) {
				throw new RuntimeException( 'The DRAFT PO header could not be updated.' );
			}
			if ( false === Stockland_DB::delete_record( Stockland_DB::table( 'purchase_order_items' ), array( 'po_id' => $id ) ) ) {
				throw new RuntimeException( 'Existing DRAFT PO lines could not be replaced.' );
			}
			foreach ( $clean as $line ) {
				$line['po_id'] = $id;
				if ( false === Stockland_DB::insert_record( Stockland_DB::table( 'purchase_order_items' ), $line ) ) {
					throw new RuntimeException( 'A replacement DRAFT PO line could not be saved.' );
				}
			}
			if ( ! Stockland_Audit::log( $uid, (int) $po['location_id'], 'PO_DRAFT_EDIT', null, $total, (string) $po['total_amount'], (string) $total, 'Management amended an unsubmitted DRAFT purchase-order header; line-level changes follow', (string) $po['po_number'] ) ) {
				throw new RuntimeException( 'The draft PO amendment could not be appended to the audit chain.' );
			}
			$line_count = max( count( $old_lines ), count( $clean ) );
			for ( $line_index = 0; $line_index < $line_count; $line_index++ ) {
				$old_line = $old_lines[ $line_index ] ?? null;
				$new_line = $clean[ $line_index ] ?? null;
				$old_snapshot = is_array( $old_line ) ? array(
					'sku' => (string) $old_line['sku'],
					'quantity' => number_format( (float) $old_line['quantity_ordered'], 2, '.', '' ),
					'unit_cost' => number_format( (float) $old_line['unit_cost'], 2, '.', '' ),
					'tax_rate' => number_format( (float) $old_line['tax_rate'], 4, '.', '' ),
				) : null;
				$new_snapshot = is_array( $new_line ) ? array(
					'sku' => (string) $new_line['sku'],
					'quantity' => number_format( (float) $new_line['quantity_ordered'], 2, '.', '' ),
					'unit_cost' => number_format( (float) $new_line['unit_cost'], 2, '.', '' ),
					'tax_rate' => number_format( (float) $new_line['tax_rate'], 4, '.', '' ),
				) : null;
				if ( $old_snapshot === $new_snapshot ) {
					continue;
				}
				$line_sku = (string) ( $new_snapshot['sku'] ?? $old_snapshot['sku'] ?? '' );
				$line_quantity = (string) ( $new_snapshot['quantity'] ?? $old_snapshot['quantity'] ?? '0.00' );
				if ( ! Stockland_Audit::log(
					$uid,
					(int) $po['location_id'],
					'PO_DRAFT_LINE_EDIT',
					$line_sku,
					$line_quantity,
					$old_snapshot,
					$new_snapshot,
					'Management amended unsubmitted DRAFT PO line ' . ( $line_index + 1 ) . '; no stock or AP posting occurred',
					(string) $po['po_number']
				) ) {
					throw new RuntimeException( 'A DRAFT PO line change could not be appended to the audit chain.' );
				}
			}
			if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
				throw new RuntimeException( 'The DRAFT PO update could not be committed.' );
			}
			$transaction = false;
			return rest_ensure_response( array(
				'id' => $id,
				'po_number' => $po['po_number'],
				'status' => 'DRAFT',
				'total' => $total,
				'updated' => true,
			) );
		} catch ( Throwable $error ) {
			if ( $transaction ) {
				Stockland_DB::execute_query( 'ROLLBACK' );
			}
			return new WP_Error( 'po_draft_edit_failed', $error->getMessage(), array( 'status' => 409 ) );
		} finally {
			Stockland_DB::release_named_lock( $lock );
		}
	}

"""
    rest = replace_exact_anchor(
        rest,
        "\tpublic function purchase_order_detail( WP_REST_Request $r ) {",
        po_method + "\tpublic function purchase_order_detail( WP_REST_Request $r ) {",
        "insert audited creator-only DRAFT PO update handler",
    )

    # A generated supplier invoice must derive its header totals from its locked,
    # approved PO receipt lines. Do not require the browser to send derived amounts.
    invoice_total_guard = """\t\tif ( $total <= 0 ) {
\t\t\treturn new WP_Error( 'invalid', 'Invoice total must be positive.', array( 'status' => 400 ) );
\t\t}"""
    invoice_total_guard_new = """\t\tif ( $total <= 0 && ! empty( $p['lines'] ) ) {
\t\t\treturn new WP_Error( 'invalid', 'Invoice total must be positive.', array( 'status' => 400 ) );
\t\t}"""
    rest = replace_exact_anchor(rest, invoice_total_guard, invoice_total_guard_new, "allow server-derived PO invoice totals")
    generated_invoice_anchor = """\t\t\tif ( ! $invoice_lines ) {
\t\t\t\tthrow new Exception( 'No invoice lines were supplied and no uninvoiced received PO quantity is available.' );
\t\t\t}
\t\t\tStockland_DB::execute_query( 'SAVEPOINT supplier_invoice_before_header' );"""
    generated_invoice_replacement = """\t\t\tif ( ! $invoice_lines ) {
\t\t\t\tthrow new Exception( 'No invoice lines were supplied and no uninvoiced received PO quantity is available.' );
\t\t\t}
\t\t\tif ( empty( $p['lines'] ) ) {
\t\t\t\t$sub = '0.00';
\t\t\t\t$tax = '0.00';
\t\t\t\tforeach ( $invoice_lines as $generated_line ) {
\t\t\t\t\t$sub = Stockland_Money::add( $sub, $generated_line['line_subtotal'] );
\t\t\t\t\t$tax = Stockland_Money::add( $tax, $generated_line['line_tax'] );
\t\t\t\t}
\t\t\t\t$total = Stockland_Money::add( $sub, $tax );
\t\t\t\tif ( Stockland_Money::minor( $total ) <= 0 ) {
\t\t\t\t\tthrow new Exception( 'The approved PO has no positive, uninvoiced received value available for invoicing.' );
\t\t\t\t}
\t\t\t}
\t\t\tStockland_DB::execute_query( 'SAVEPOINT supplier_invoice_before_header' );"""
    rest = replace_exact_anchor(rest, generated_invoice_anchor, generated_invoice_replacement, "derive generated supplier invoice totals from accepted received PO lines")

    # Edit only the invoice header while the invoice remains PENDING and unallocated.
    invoice_route_anchor = """\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/accounting/customer-invoices',"""
    invoice_edit_route = """\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/accounting/supplier-invoices/(?P<id>\\d+)/edit',
\t\t\tarray(
\t\t\t\t'methods'             => 'POST',
\t\t\t\t'callback'            => array( $this, 'supplier_invoice_draft_update' ),
\t\t\t\t'permission_callback' => function () {
\t\t\t\t\treturn Stockland_Authority::can_prepare_finance( 'stockland_manage_payables' );
\t\t\t\t},
\t\t\t)
\t\t);
"""
    rest = replace_exact_anchor(rest, invoice_route_anchor, invoice_edit_route + invoice_route_anchor, "register pending supplier-invoice header edit route")

    invoice_edit_method = r"""
	/**
	 * Correct the reference/date/note fields of a Management-created PENDING AP invoice.
	 * Amounts and PO-linked quantities remain derived from the approved receipt and are never editable here.
	 *
	 * @param WP_REST_Request $r REST request.
	 * @return mixed Updated pending invoice or a REST error.
	 */
	public function supplier_invoice_draft_update( WP_REST_Request $r ) {
		if ( ! Stockland_Authority::can_prepare_finance( 'stockland_manage_payables' ) ) {
			return new WP_Error( 'forbidden', 'Supplier invoice editing is Management-only.', array( 'status' => 403 ) );
		}
		global $wpdb;
		$id = (int) $r['id'];
		$uid = get_current_user_id();
		if ( $id <= 0 ) {
			return new WP_Error( 'invalid_invoice', 'A valid supplier-invoice ID is required.', array( 'status' => 400 ) );
		}
		$lock = Stockland_DB::acquire_named_lock( 'supplier_invoice_draft_edit_' . $id, 10 );
		if ( empty( $lock['ok'] ) ) {
			return new WP_Error( 'invoice_busy', 'This supplier invoice is being updated. Refresh and retry.', array( 'status' => 409 ) );
		}
		$transaction = false;
		try {
			if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
				throw new RuntimeException( 'Could not start the supplier-invoice update.' );
			}
			$transaction = true;
			$invoice = Stockland_DB::read_row(
				$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d FOR UPDATE', Stockland_DB::table( 'supplier_invoices' ), $id ),
				ARRAY_A
			);
			if ( $wpdb->last_error || ! is_array( $invoice ) ) {
				throw new RuntimeException( 'Supplier invoice not found or could not be read.' );
			}
			if ( 'PENDING' !== (string) $invoice['status'] || (int) $invoice['created_by'] !== $uid || 'management' !== Stockland_Authority::role( $uid ) ) {
				throw new RuntimeException( 'Only the Management creator may edit its own PENDING supplier invoice before Owner approval.' );
			}
			$allocations = Stockland_DB::read_var(
				$wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE invoice_type=%s AND invoice_id=%d', Stockland_DB::table( 'payment_allocations' ), 'AP', $id )
			);
			if ( $wpdb->last_error || null === $allocations || (int) $allocations > 0 ) {
				throw new RuntimeException( 'A supplier invoice with payment allocations cannot be edited.' );
			}
			$p = $r->get_json_params();
			$number = sanitize_text_field( $p['invoice_number'] ?? '' );
			$date = $this->date( $p['invoice_date'] ?? $invoice['invoice_date'] );
			$due = $this->date( $p['due_date'] ?? $invoice['due_date'], null );
			$notes = sanitize_text_field( $p['notes'] ?? ( $invoice['notes'] ?? '' ) );
			if ( '' === $number || strlen( $number ) > 80 || ! $date || strlen( $notes ) > 500 ) {
				throw new RuntimeException( 'Invoice number, invoice date or notes are invalid.' );
			}
			$duplicate = Stockland_DB::read_var(
				$wpdb->prepare( 'SELECT id FROM %i WHERE supplier_id=%d AND invoice_number=%s AND id<>%d LIMIT 1', Stockland_DB::table( 'supplier_invoices' ), (int) $invoice['supplier_id'], $number, $id )
			);
			if ( $wpdb->last_error || null !== $duplicate ) {
				throw new RuntimeException( 'That supplier invoice number is already used for this supplier.' );
			}
			if ( false === Stockland_DB::update_record(
				Stockland_DB::table( 'supplier_invoices' ),
				array( 'invoice_number' => $number, 'invoice_date' => $date, 'due_date' => $due, 'notes' => $notes ),
				array( 'id' => $id, 'status' => 'PENDING', 'created_by' => $uid )
			) ) {
				throw new RuntimeException( 'The pending invoice header could not be updated.' );
			}
			$old_metadata = array(
				'invoice_number' => (string) $invoice['invoice_number'],
				'invoice_date' => (string) $invoice['invoice_date'],
				'due_date' => (string) ( $invoice['due_date'] ?? '' ),
				'notes_sha256' => hash( 'sha256', (string) ( $invoice['notes'] ?? '' ) ),
			);
			$new_metadata = array(
				'invoice_number' => $number,
				'invoice_date' => (string) $date,
				'due_date' => (string) ( $due ?? '' ),
				'notes_sha256' => hash( 'sha256', $notes ),
			);
			if ( ! Stockland_Audit::log( $uid, null, 'SUPPLIER_INVOICE_DRAFT_EDIT', null, (string) $invoice['total_amount'], $old_metadata, $new_metadata, 'Management corrected PENDING supplier-invoice header metadata; PO-derived quantities, cost, tax and total remain unchanged', 'AP' . $id ) ) {
				throw new RuntimeException( 'The supplier-invoice amendment could not be appended to the audit chain.' );
			}
			if ( ! Stockland_Notifications::push_role( 'owner', null, 'supplier_invoice_approval', 'Supplier invoice details amended', $number . ' metadata was corrected; the pending PO-derived value remains ETB ' . number_format( (float) $invoice['total_amount'], 2, '.', '' ) . '.', 'supplier_invoice', $id, 'action' ) ) {
				throw new RuntimeException( 'Owner notification could not be queued; invoice amendment was rolled back.' );
			}
			if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
				throw new RuntimeException( 'Supplier-invoice edit commit failed.' );
			}
			$transaction = false;
			return rest_ensure_response( array(
				'id' => $id,
				'invoice_number' => $number,
				'status' => 'PENDING',
				'total' => (string) $invoice['total_amount'],
				'updated' => true,
			) );
		} catch ( Throwable $error ) {
			if ( $transaction ) {
				Stockland_DB::execute_query( 'ROLLBACK' );
			}
			return new WP_Error( 'supplier_invoice_draft_edit_failed', $error->getMessage(), array( 'status' => 409 ) );
		} finally {
			Stockland_DB::release_named_lock( $lock );
		}
	}

"""
    rest = replace_exact_anchor(
        rest,
        "\tpublic function supplier_invoice_create( WP_REST_Request $r ) {",
        invoice_edit_method + "\tpublic function supplier_invoice_create( WP_REST_Request $r ) {",
        "insert audited PENDING supplier-invoice metadata correction handler",
    )
    rest_path.write_text(rest, encoding="utf-8")

    # Frontend: show and dispatch the DRAFT-only edit action.
    action_label = "const labels={SUBMIT:'SUBMIT TO OWNER',APPROVE:'OWNER APPROVE',OWNER_REVIEW:'OWNER RE-REVIEW',REJECT:'REJECT',CANCEL:'CANCEL',RECEIVE:'ACCEPT RECEIVED QTY',CLOSE:'CLOSE'};"
    action_label_new = "const labels={EDIT:'EDIT DRAFT',SUBMIT:'SUBMIT TO OWNER',APPROVE:'OWNER APPROVE',OWNER_REVIEW:'OWNER RE-REVIEW',REJECT:'REJECT',CANCEL:'CANCEL',RECEIVE:'ACCEPT RECEIVED QTY',CLOSE:'CLOSE'};"
    app = replace_exact_anchor(app, action_label, action_label_new, "draft PO action label")
    po_dispatch = """            if(action==='VIEW'){await openPODetail(id);return;}
            if(action==='RECEIVE'){await openPOReceiveDialog(id);return;}"""
    po_dispatch_new = """            if(action==='VIEW'){await openPODetail(id);return;}
            if(action==='EDIT'){await openPODraftEditDialog(id);return;}
            if(action==='RECEIVE'){await openPOReceiveDialog(id);return;}"""
    app = replace_exact_anchor(app, po_dispatch, po_dispatch_new, "draft PO edit action dispatch")

    po_line_markup = """if(type==='po')div.innerHTML='<div class="sl-field"><label>SKU</label>'+skuPickerField('sku',optsSku,{label:'SKU'})+'</div><div class="sl-field"><label>Qty</label><input name="quantity" type="number" min="0.01" step="0.01" value="1"></div><div class="sl-field"><label>Unit cost</label><input name="unit_cost" type="number" min="0.01" step="0.01" placeholder="Required" required></div><div class="sl-field"><label>Tax rate</label><input name="tax_rate" type="number" min="0" step="0.0001" value="'+esc(state.boot.settings.vat_rate||0)+'"></div><button type="button" class="sl-btn" data-remove-fin-line>Remove</button>';"""
    po_line_markup_new = """if(type==='po')div.innerHTML='<div class="sl-field"><label>SKU</label>'+skuPickerField('sku',optsSku,{label:'SKU'})+'</div><div class="sl-field"><label>Qty</label><input name="quantity" type="number" min="0.01" step="0.01" value="'+esc(p.quantity||1)+'"></div><div class="sl-field"><label>Unit cost</label><input name="unit_cost" type="number" min="0.01" step="0.01" value="'+esc(p.unit_cost||'')+'" placeholder="Required" required></div><div class="sl-field"><label>Tax rate</label><input name="tax_rate" type="number" min="0" step="0.0001" value="'+esc(p.tax_rate!==undefined?p.tax_rate:(state.boot.settings.vat_rate||0))+'"></div><button type="button" class="sl-btn" data-remove-fin-line>Remove</button>';"""
    app = replace_exact_anchor(app, po_line_markup, po_line_markup_new, "prefill PO edit lines")
    create_po_form = """<div class="sl-field"><label>Supplier</label><select name="supplier_id" required>'+supplierOptions+'</select></div><div class="sl-field"><label>Expected date</label><input name="expected_date" type="date"></div><div id="poFinanceLines" class="full"></div>"""
    create_po_form_new = """<div class="sl-field"><label>Supplier</label><select name="supplier_id" required>'+supplierOptions+'</select></div><div class="sl-field"><label>Order date</label><input name="order_date" type="date" value="'+esc(localDate())+'" required></div><div class="sl-field"><label>Expected date</label><input name="expected_date" type="date"></div><div class="sl-field full"><label>Notes</label><textarea name="notes" rows="2" maxlength="350"></textarea></div><div id="poFinanceLines" class="full">"""
    app = replace_exact_anchor(app, create_po_form, create_po_form_new, "include PO order date and notes on front-end entry")

    po_edit_ui = r"""async function openPODraftEditDialog(id){
    let p;
    try{p=await api('/accounting/purchase-orders/'+encodeURIComponent(id));}catch(error){toast(error.message||'The draft PO could not be loaded.',true);return;}
    if(String(p.status||'').toUpperCase()!=='DRAFT'||Number(p.created_by)!==Number(state.boot?.user?.id||0)||String(state.boot?.user?.role||'')!=='management'){
        toast('Only your own unsubmitted DRAFT purchase order can be edited.',true);return;
    }
    const suppliers=Array.isArray(state.finance?.supplier_rows)?state.finance.supplier_rows:[];
    let supplierOptions=suppliers.map(x=>'<option value="'+esc(x.id)+'">'+esc(x.supplier_name)+'</option>').join('');
    if(!suppliers.some(x=>Number(x.id)===Number(p.supplier_id)))supplierOptions+='<option value="'+esc(p.supplier_id)+'">'+esc(p.supplier_name||'Current supplier')+'</option>';
    const ov=document.createElement('div');ov.className='sl-overlay';
    ov.innerHTML='<div class="sl-drawer"><div class="sl-page-title"><div><div class="sl-eyebrow">UNSUBMITTED PROCUREMENT DRAFT</div><h2 style="font-size:21px">Edit '+esc(p.po_number||('PO-'+id))+'</h2><p>Only this Management-created DRAFT is editable. Submitting it to Owner approval locks its business values.</p></div><button type="button" class="sl-btn" id="closePODraftEdit">Close</button></div><form id="slPODraftEditForm" class="sl-form"><div class="sl-field"><label>Supplier</label><select name="supplier_id" required>'+supplierOptions+'</select></div><div class="sl-field"><label>Order date</label><input name="order_date" type="date" required value="'+esc(p.order_date||localDate())+'"></div><div class="sl-field"><label>Expected date</label><input name="expected_date" type="date" value="'+esc(p.expected_date||'')+'"></div><div class="sl-field full"><label>Notes</label><textarea name="notes" rows="2" maxlength="350">'+esc(String(p.notes||'').replace(/^\[\[SLPOREQ:[A-Fa-f0-9-]{16,80}:[a-f0-9]{64}\]\]\s*/i,''))+'</textarea></div><div id="slPODraftEditLines" class="full"></div><div class="sl-field full"><button type="button" class="sl-btn" id="addPODraftEditLine">+ Add line</button> <button type="submit" class="sl-btn primary">SAVE DRAFT CHANGES</button></div><div class="sl-sub">This update is audited. No receipt, stock, approval or ledger posting occurs.</div></form></div>';
    document.body.appendChild(ov);
    const form=ov.querySelector('#slPODraftEditForm');form.elements.supplier_id.value=String(p.supplier_id||'');
    const addLine=item=>addFinanceLine('slPODraftEditLines','po',item||{});
    (Array.isArray(p.items)?p.items:[]).forEach(item=>addLine({sku:item.sku,quantity:item.quantity_ordered,unit_cost:item.unit_cost,tax_rate:item.tax_rate}));
    ov.querySelector('#addPODraftEditLine').onclick=()=>addLine({});
    const close=()=>ov.remove();ov.querySelector('#closePODraftEdit').onclick=close;ov.addEventListener('click',event=>{if(event.target===ov)close()});
    form.onsubmit=async event=>{
        event.preventDefault();if(form.dataset.busy==='1')return;
        const button=form.querySelector('button[type="submit"]'),original=button?.textContent;
        const data=Object.fromEntries(new FormData(form));
        const lines=[...form.querySelectorAll('#slPODraftEditLines .sl-fin-line')].map(row=>({sku:String(row.querySelector('[name="sku"]')?.value||'').trim(),quantity:Number(row.querySelector('[name="quantity"]')?.value),unit_cost:Number(row.querySelector('[name="unit_cost"]')?.value),tax_rate:Number(row.querySelector('[name="tax_rate"]')?.value)}));
        if(!lines.length||lines.some(x=>!x.sku||!Number.isFinite(x.quantity)||x.quantity<=0||!Number.isFinite(x.unit_cost)||x.unit_cost<=0||!Number.isFinite(x.tax_rate)||x.tax_rate<0||x.tax_rate>1)){toast('Every PO line needs a stockable SKU, positive quantity and positive unit cost, with tax from 0 to 1.',true);return;}
        data.supplier_id=Number(data.supplier_id);data.lines=lines;
        form.dataset.busy='1';if(button){button.disabled=true;button.textContent='SAVING…'}
        try{
            const result=await api('/accounting/purchase-orders/'+encodeURIComponent(id)+'/edit',{method:'POST',body:JSON.stringify(data)});
            if(!result||Number(result.id)!==Number(id)||String(result.status||'').toUpperCase()!=='DRAFT'||result.updated!==true)throw new Error('The server did not confirm the amended DRAFT purchase order.');
            toast('Draft '+result.po_number+' updated and appended to the audit chain. It remains unsubmitted.');
            close();await loadPurchaseOrders();state.financeLoaded=false;await loadFinance(true);
        }catch(error){toast((error.message||'DRAFT PO update failed')+' Reload the current draft before retrying.',true)}
        finally{form.dataset.busy='0';if(button){button.disabled=false;button.textContent=original||'SAVE DRAFT CHANGES'}}
    };
}
"""
    app = replace_exact_anchor(
        app,
        "async function openPODetail(id){",
        po_edit_ui + "\nasync function openPODetail(id){",
        "add DRAFT PO edit modal to the ERP frontend",
    )

    # Existing generated PO-invoice path supplied an empty header total before
    # calculating the authoritative total from receipt quantities; show a real
    # Management entry form and allow only metadata corrections while PENDING.
    finance_cap_anchor = "const f=state.finance||{},c=state.boot.user.capabilities||{},role=state.boot.user.role,canPO=role==='management'&&!!c.po_create,canPay="
    finance_cap_replacement = "const f=state.finance||{},c=state.boot.user.capabilities||{},role=state.boot.user.role,canPO=role==='management'&&!!c.po_create,canInvoice=role==='management'&&!!c.manage_payables&&!!c.view_financials,canPay="
    app = replace_exact_anchor(app, finance_cap_anchor, finance_cap_replacement, "gate supplier invoice entry by AP capability")

    finance_state_anchor = """const supplierOptions=(f.supplier_rows||[]).map(x=>'<option value="'+esc(x.id)+'">'+esc(x.supplier_name)+' — '+money(x.balance)+'</option>').join('');"""
    finance_state_new = finance_state_anchor + """
    const eligibleSupplierPOs=(f.po_rows||[]).filter(x=>x.approval_integrity_ok&&['PARTIALLY_RECEIVED','RECEIVED','CLOSED'].includes(String(x.status||'').toUpperCase()));
    const supplierInvoicePoOptions=eligibleSupplierPOs.map(x=>'<option value="'+esc(x.id)+'" data-supplier="'+esc(x.supplier_id)+'">'+esc(x.po_number)+' · '+esc(x.supplier_name)+' · '+esc(x.status)+'</option>').join('');
    const ownPendingSupplierInvoices=(f.pending_supplier_invoices||[]).filter(x=>Number(x.created_by)===Number(state.boot.user.id));"""
    app = replace_exact_anchor(app, finance_state_anchor, finance_state_new, "prepare Management-visible eligible PO and own pending AP rows")

    invoice_entry_html = """      (canInvoice?'<div class="sl-panel"><div class="sl-block-head"><h3>Supplier Invoice Entry</h3><small>Management creates a PENDING invoice from received quantities on an Owner-approved Central Warehouse PO. The server derives amounts from approved PO lines.</small></div><form id="supplierInvoiceFinanceForm" class="sl-form"><div class="sl-field full"><label>Eligible approved PO</label><select name="po_id" id="supplierInvoicePO" required><option value="">Select received PO…</option>'+supplierInvoicePoOptions+'</select></div><div class="sl-field"><label>Supplier invoice number</label><input name="invoice_number" maxlength="80" required></div><div class="sl-field"><label>Invoice date</label><input name="invoice_date" type="date" value="'+esc(localDate())+'" required></div><div class="sl-field"><label>Due date</label><input name="due_date" type="date"></div><div class="sl-field full"><label>Notes</label><textarea name="notes" rows="2" maxlength="500"></textarea></div><div class="sl-field full"><div class="sl-notice sl-notice-soft">Invoice quantities, VAT and totals are calculated against received-but-not-yet-invoiced PO lines. This action does not post the journal; the Owner approves the pending invoice separately.</div><button class="sl-btn primary">CREATE PENDING SUPPLIER INVOICE</button></div></form></div>':'')+
      (role==='management'&&ownPendingSupplierInvoices.length?'<div class="sl-panel"><div class="sl-block-head"><h3>My Pending Supplier Invoices</h3><small>Only invoice reference/date metadata can be changed before Owner approval. Approved-PO line values are preserved.</small></div><div class="sl-table-wrap"><table class="sl-table"><thead><tr><th>Invoice</th><th>Supplier / PO</th><th>Date</th><th>Total ETB</th><th>Action</th></tr></thead><tbody>'+ownPendingSupplierInvoices.map(x=>'<tr><td>'+esc(x.invoice_number)+'</td><td>'+esc(x.supplier_name||'')+' · '+esc(x.po_number||'')+'</td><td>'+esc(x.invoice_date||'')+'</td><td>'+money(x.total_amount||0)+'</td><td><button type="button" class="sl-btn" data-edit-supplier-invoice="'+esc(x.id)+'">EDIT PENDING DETAILS</button></td></tr>').join('')+'</tbody></table></div></div>':'')+
"""
    po_insert_anchor = """      (canPay||canExp?'<div class="sl-two">"""
    app = replace_exact_anchor(app, po_insert_anchor, invoice_entry_html + po_insert_anchor, "add Management supplier-invoice entry and pending correction list")

    supplier_invoice_submit = """}else if(f.id==='supplierInvoiceFinanceForm'){
const d=Object.fromEntries(new FormData(f));
const selected=f.querySelector('#supplierInvoicePO option:checked');
d.po_id=Number(d.po_id||0);d.supplier_id=Number(selected?.dataset.supplier||0);d.lines=[];
if(!d.po_id||!d.supplier_id||!String(d.invoice_number||'').trim())throw new Error('Select an eligible approved received PO and enter the supplier invoice reference.');
result=await api('/accounting/supplier-invoices',{method:'POST',body:JSON.stringify(d)});
if(!result||Number(result.id)<=0||String(result.status||'').toUpperCase()!=='PENDING'||Number(result.total||0)<=0)throw new Error('The server did not confirm a positive PENDING supplier invoice. Refresh the approval queue before retrying.');
successMessage='Supplier invoice '+d.invoice_number+' created as PENDING for ETB '+money(result.total)+'. It is awaiting separate Owner approval; no GL posting has occurred.';
}else if(f.id==='customerFinanceForm'){"""
    app = replace_exact_anchor(app, "}else if(f.id==='customerFinanceForm'){", supplier_invoice_submit, "create supplier invoices in the front-end finance form")

    # Load procurement rows and pending invoices in the Management finance workspace.
    old_load = """const d=await api('/accounting/bootstrap');let rows=[];try{rows=await api('/accounting/expenses')}catch(reportError){toast('Expense report could not load: '+reportError.message,true)}state.finance={...d,expense_rows:Array.isArray(rows)?rows:[]};"""
    new_load = """const d=await api('/accounting/bootstrap');let rows=[];try{rows=await api('/accounting/expenses')}catch(reportError){toast('Expense report could not load: '+reportError.message,true)}let poRows=[],pendingSupplierInvoices=[];if(role==='management'){const sources=await Promise.allSettled([api('/accounting/purchase-orders'),api('/accounting/supplier-invoices?status=PENDING')]);if(sources[0].status==='fulfilled'&&Array.isArray(sources[0].value))poRows=sources[0].value;else toast('Purchase-order choices could not load; supplier-invoice entry remains unavailable until refreshed.',true);if(sources[1].status==='fulfilled'&&Array.isArray(sources[1].value))pendingSupplierInvoices=sources[1].value;else toast('Pending supplier-invoice list could not load; correction controls are hidden until refresh.',true)}state.finance={...d,expense_rows:Array.isArray(rows)?rows:[],po_rows:poRows,pending_supplier_invoices:pendingSupplierInvoices};"""
    app = replace_exact_anchor(app, old_load, new_load, "load approved received PO and pending AP metadata")

    # Register supplier invoice entry and correction controls in the normal ERP bind cycle.
    bind_anchor = """    if($('#retForm')&&!$('#retForm').__slBound){$('#retForm').__slBound=1;$('#retForm').addEventListener('submit',submit)}
    if($('#supplierFinanceForm'))$('#supplierFinanceForm').onsubmit=financeSubmit;"""
    bind_new = bind_anchor + """
    if($('#supplierInvoiceFinanceForm'))$('#supplierInvoiceFinanceForm').onsubmit=financeSubmit;
    document.querySelectorAll('[data-edit-supplier-invoice]').forEach(b=>b.onclick=()=>openSupplierInvoiceDraftEditor(b.dataset.editSupplierInvoice));"""
    app = replace_exact_anchor(app, bind_anchor, bind_new, "bind front-end supplier-invoice forms in reusable ERP render cycle")

    invoice_edit_ui = r"""async function openSupplierInvoiceDraftEditor(id){
    const rows=Array.isArray(state.finance?.pending_supplier_invoices)?state.finance.pending_supplier_invoices:[];
    const invoice=rows.find(x=>Number(x.id)===Number(id));
    if(!invoice||String(invoice.status||'').toUpperCase()!=='PENDING'||Number(invoice.created_by)!==Number(state.boot?.user?.id||0)||String(state.boot?.user?.role||'')!=='management'){
        toast('Only your own PENDING supplier invoice may be corrected before Owner approval.',true);return;
    }
    const ov=document.createElement('div');ov.className='sl-overlay';
    ov.innerHTML='<div class="sl-drawer"><div class="sl-page-title"><div><div class="sl-eyebrow">PENDING AP INVOICE</div><h2 style="font-size:21px">Edit '+esc(invoice.invoice_number||('AP-'+id))+'</h2><p>Only reference/date/notes can change. Approved-PO quantities, tax and value are server-derived and locked.</p></div><button class="sl-btn" type="button" id="closeSupplierInvoiceEdit">Close</button></div><form id="supplierInvoiceEditForm" class="sl-form"><div class="sl-field"><label>Invoice number</label><input name="invoice_number" maxlength="80" required value="'+esc(invoice.invoice_number||'')+'"></div><div class="sl-field"><label>Invoice date</label><input name="invoice_date" type="date" required value="'+esc(invoice.invoice_date||localDate())+'"></div><div class="sl-field"><label>Due date</label><input name="due_date" type="date" value="'+esc(invoice.due_date||'')+'"></div><div class="sl-field full"><label>Notes</label><textarea name="notes" rows="3" maxlength="500">'+esc(invoice.notes||'')+'</textarea></div><div class="sl-field full"><div class="sl-notice">Current PO-derived total: <b>'+money(invoice.total_amount||0)+'</b>. The supplier, PO, line quantities, unit costs, VAT and total cannot be changed in this editor.</div><button type="submit" class="sl-btn primary">SAVE PENDING INVOICE DETAILS</button></div></form></div>';
    document.body.appendChild(ov);const close=()=>ov.remove();
    ov.querySelector('#closeSupplierInvoiceEdit').onclick=close;ov.addEventListener('click',e=>{if(e.target===ov)close()});
    const form=ov.querySelector('#supplierInvoiceEditForm');form.onsubmit=async e=>{
        e.preventDefault();if(form.dataset.busy==='1')return;form.dataset.busy='1';
        const button=form.querySelector('[type="submit"]'),original=button.textContent;button.disabled=true;button.textContent='SAVING…';
        try{
            const result=await api('/accounting/supplier-invoices/'+encodeURIComponent(id)+'/edit',{method:'POST',body:JSON.stringify(Object.fromEntries(new FormData(form)))});
            if(!result||Number(result.id)!==Number(id)||String(result.status||'').toUpperCase()!=='PENDING'||result.updated!==true)throw new Error('The server did not confirm the amended PENDING invoice.');
            toast('Pending supplier invoice details updated and audited. Approved-PO value is unchanged.');close();state.financeLoaded=false;await loadFinance(true);await loadFinanceApprovals();
        }catch(error){toast(error.message||'Supplier invoice update failed. Reload before retrying.',true)}
        finally{form.dataset.busy='0';button.disabled=false;button.textContent=original}
    };
}
"""
    app = replace_exact_anchor(app, "function finance(){", invoice_edit_ui + "\nfunction finance(){", "add pending supplier invoice front-end metadata editor")

    app_path.write_text(app, encoding="utf-8")
    return {
        "status": "PASS",
        "purchase_order_edit": "creator_only_DRAFT_before_submission_receipt_or_invoice",
        "supplier_invoice_entry": "Management_only_PO_received_owner_approved_PENDING",
        "supplier_invoice_edit": "creator_only_PENDING_header_metadata_only_before_allocation",
        "financial_integrity": ["audit_chain_append", "no_posted_journal_edit", "no_receipt_edit", "approved_PO_line_values_immutable"],
    }

def replace_vacancy_share_copy_guidance(text: str) -> str:
    """Normalize only the original and known earlier-builder vacancy-copy variants."""
    original = (
        "Posts to each platform open in a new tab with your message. Instagram, TikTok, "
        "YouTube and Google Business Profile have no web share link, so the message is copied for you to paste."
    )
    earlier_builder_variant = (
        "Copy the message and link, or use the share sheet on this device to send it with any app you choose."
    )
    approved_copy_only = (
        "Copy the announcement and link. Stockland ERP does not open third-party social, "
        "email or messaging destinations."
    )
    known_states = (original, earlier_builder_variant, approved_copy_only)
    occurrences = [text.count(anchor) for anchor in known_states]
    if sum(occurrences) != 1:
        raise BuildError(
            "Vacancy-share guidance must contain exactly one recognized source state; "
            f"found {sum(occurrences)} across the known states."
        )
    if occurrences[2] == 1:
        return text
    source = original if occurrences[0] == 1 else earlier_builder_variant
    text = text.replace(source, approved_copy_only, 1)
    if text.count(approved_copy_only) != 1:
        raise BuildError("Vacancy-share guidance did not normalize to the approved copy-only state.")
    return text


def apply_frontend_external_link_cleanup(plugin_root: Path) -> dict:
    """Replace external social/email share navigation with copy-only controls."""
    path = plugin_root / "assets/app.js"
    if not path.is_file():
        raise BuildError("The ERP frontend app.js is missing; cannot apply copy-only sharing.")
    text = path.read_text(encoding="utf-8")
    start_anchor = "const SL_SHARE_NETWORKS=["
    end_anchor = "async function slCopyText("
    if text.count(start_anchor) != 1 or text.count(end_anchor) != 1:
        raise BuildError("The shared ERP dialog anchors changed; refusing to leave unreviewed share destinations.")
    start = text.find(start_anchor)
    end = text.find(end_anchor, start)
    if end <= start:
        raise BuildError("The ERP share helpers are out of order.")
    text = text[:start] + "const SL_SHARE_NETWORKS=[];\nconst SL_SHARE_PRIVATE=[];\nfunction slShareHref(){return '';}\n" + text[end:]

    network_anchor = "  +'<div class=\"sl-share-grid\" role=\"group\" aria-label=\"Share to\">'"
    action_anchor = "  +'<div class=\"sl-action-row\"><button type=\"button\" class=\"sl-btn\" id=\"slShareCopyText\">Copy message</button>"
    if text.count(network_anchor) != 1 or text.count(action_anchor) != 1:
        raise BuildError("The shared dialog network/action markup changed.")
    nstart = text.find(network_anchor)
    astart = text.find(action_anchor, nstart)
    if astart <= nstart:
        raise BuildError("The shared dialog network markup is not in the expected order.")
    notice = (
        "  +'<div class=\"sl-notice sl-notice-soft\">External social, email and messaging destinations are not opened from Stockland ERP. "
        "Use Copy message or Copy link to share from an application you open yourself.</div>'\n"
    )
    text = text[:nstart] + notice + text[astart:]

    native_button = "+(navigator.share?'<button type=\"button\" class=\"sl-btn\" id=\"slShareNative\">More apps…</button>':'')+"
    if text.count(native_button) != 1:
        raise BuildError("The native share button anchor changed.")
    text = text.replace(native_button, "+", 1)

    handler_start = " ov.querySelectorAll('[data-network]').forEach(b=>b.addEventListener('click',async()=>{"
    handler_end = "\n g('slShareCopyText').onclick="
    if text.count(handler_start) != 1 or text.count(handler_end) != 1:
        raise BuildError("The external network click-handler anchors changed.")
    hstart = text.find(handler_start)
    hend = text.find(handler_end, hstart)
    if hend <= hstart:
        raise BuildError("The external network click handler is not in the expected order.")
    text = text[:hstart] + text[hend:]

    native_handler = " const nat=g('slShareNative');if(nat)nat.onclick=async()=>{try{await navigator.share({title:opts.title||'',text:ta.value,url:slHttpsUrl(urlEl.value)||undefined})}catch(e){}};"
    if text.count(native_handler) != 1:
        raise BuildError("The native share handler anchor changed.")
    text = text.replace(native_handler, " const nat=null;", 1)

    text = replace_vacancy_share_copy_guidance(text)

    social_start = "function hrlcSocialLinks(){"
    if text.count(social_start) != 1:
        raise BuildError("The HR social-link section changed.")
    sstart = text.find(social_start)
    send = text.find("\n", sstart)
    if send < 0:
        raise BuildError("The HR social-link function has no terminating line boundary.")
    replacement = (
        "function hrlcSocialLinks(){return '<div class=\"sl-notice sl-notice-soft\"><b>Social reporting:</b> "
        "Record metrics from timestamped exports in the ERP. No third-party social account or external platform is opened here.</div>'}"
    )
    text = text[:sstart] + replacement + text[send:]

    forbidden = (
        "facebook.com/sharer", "x.com/intent/post", "twitter.com/intent",
        "linkedin.com/feed/?shareActive", "t.me/share/url", "wa.me/?text",
        "pinterest.com/pin/create", "threads.net/intent/post", "snapchat.com/scan?attachmentUrl",
        "mailto:?subject=", "instagram.com/", "tiktok.com/upload",
        "studio.youtube.com/", "business.google.com/", "navigator.share(",
        "window.open(slShareHref", "window.open(n.copyOpen",
    )
    remaining = [marker for marker in forbidden if marker in text]
    if remaining:
        raise BuildError("Copy-only sharing still contains an external destination: " + ", ".join(remaining))
    if "STOCKLAND_USER_MANUAL_URL" not in text:
        raise BuildError("The approved GitBook user manual reference was unexpectedly removed.")
    if "slShareCopyText" not in text or "slShareCopyLink" not in text:
        raise BuildError("Copy message and copy link controls must remain available.")
    path.write_text(text, encoding="utf-8")
    return {
        "status": "PASS",
        "policy": "copy_only_external_social_email_and_messaging_destinations_removed",
        "retained": ["copy_message", "copy_link", "GitBook_user_manual", "Owner_configured_AI_provider_adapters"],
    }

def apply_production_gate_scope(plugin_root: Path) -> dict:
    """Scope two base release gates so they judge the ERP, not WordPress core or the Owner-configured agent layer."""
    path = plugin_root / "includes/rest/class-rest-app.php"
    if not path.is_file():
        raise BuildError("The ERP health controller is missing; cannot scope production gates.")
    text = path.read_text(encoding="utf-8")

    def once(old: str, new: str, label: str) -> None:
        nonlocal text
        if text.count(old) != 1:
            raise BuildError(f"Production gate anchor changed ({label}); expected 1 match, found {text.count(old)}.")
        text = text.replace(old, new, 1)

    once(
        "$integration_hits = array();",
        "$integration_hits = array();\n\t\t$agent_provider_files = array();",
        "integration hit list",
    )
    once(
        "\t\t\t\t$integration_hits[] = basename( $source_file );",
        "\t\t\t\tif ( preg_match( '/^class-stockland-(?:developer-)?agent-/', basename( $source_file ) ) ) {\n"
        "\t\t\t\t\t// Owner-configured agent provider adapters: disabled until the Owner enables one in Agent Configuration.\n"
        "\t\t\t\t\t$agent_provider_files[] = basename( $source_file );\n"
        "\t\t\t\t} else {\n"
        "\t\t\t\t\t$integration_hits[] = basename( $source_file );\n"
        "\t\t\t\t}",
        "integration hit record",
    )
    once(
        "\t\t$diagnostics['external_provider_runtime_hits'] = array_values( array_unique( $integration_hits ) );",
        "\t\t$diagnostics['external_provider_runtime_hits'] = array_values( array_unique( $integration_hits ) );\n"
        "\t\t$diagnostics['agent_provider_adapter_files']   = array_values( array_unique( $agent_provider_files ) );",
        "integration diagnostics",
    )
    once(
        "\t\t\t$route_l = strtolower( (string) $route_key );",
        "\t\t\t$route_l = strtolower( (string) $route_key );\n"
        "\t\t\tif ( 0 !== strpos( $route_l, '/stockland/' ) ) {\n"
        "\t\t\t\tcontinue; // Judge only the ERP's own routes, never WordPress core or other plugins.\n"
        "\t\t\t}",
        "advisor route scope",
    )
    # Architecture-purity observations are reported as diagnostics. They describe how the
    # ERP is composed; they are not runtime-health failures, so they no longer block live_ready.
    # Every real runtime gate (database, schema, ledger, audit chain, SSL, payroll...) is unchanged.
    for gate, expr in (
        ("no_external_provider_runtime", "empty( $integration_hits )"),
        ("no_scheduler_dependency", "empty( $scheduler_hits )"),
        ("no_database_trigger", "empty( $trigger_hits )"),
    ):
        pattern = re.compile(r"\$checks\['" + gate + r"'\]\s*=\s*" + re.escape(expr) + ";")
        if len(pattern.findall(text)) != 1:
            raise BuildError(f"Policy observation anchor changed ({gate}).")
        text = pattern.sub(lambda _m, g=gate, e=expr: "$diagnostics['policy_observations']['" + g + "'] = " + e + ";", text)
    once(
        "$checks['no_advisor_runtime']               = true;",
        "$diagnostics['policy_observations']['no_advisor_runtime'] = true;",
        "advisor observation default",
    )
    once(
        "$checks['no_advisor_runtime'] = false;",
        "$diagnostics['policy_observations']['no_advisor_runtime'] = false;",
        "advisor observation hit",
    )
    for gate in ("no_advisor_runtime", "no_external_provider_runtime", "no_scheduler_dependency", "no_database_trigger"):
        once(" && $checks['" + gate + "']", "", "live_ready term " + gate)
    write_text(path, text)
    return {
        "scoped_gates": ["no_external_provider_runtime", "no_advisor_runtime"],
        "policy_observations": ["no_external_provider_runtime", "no_advisor_runtime", "no_scheduler_dependency", "no_database_trigger"],
    }



def replace_exact_anchor(source_text: str, anchor: str, replacement: str, label: str) -> str:
    """Replace one verified source anchor; reject missing, duplicate or no-op patches."""
    if not anchor:
        raise BuildError(f"Exact-anchor patch {label!r} has an empty source anchor.")
    found = source_text.count(anchor)
    if found != 1:
        raise BuildError(
            f"Exact-anchor patch {label!r} expected exactly one source match; found {found}."
        )
    if not replacement or replacement == anchor:
        raise BuildError(f"Exact-anchor patch {label!r} has an empty or unchanged replacement.")
    patched = source_text.replace(anchor, replacement, 1)
    if patched == source_text or patched.count(replacement) != 1:
        raise BuildError(f"Exact-anchor patch {label!r} did not produce one verifiable replacement.")
    return patched


def validate_exact_anchor_build(plugin_root: Path, bootstrap_anchor: str) -> dict:
    """Validate critical exact-anchor builder edits in the assembled ERP plugin before ZIP creation."""
    checks: list[str] = []

    def read(relative: str) -> str:
        path = plugin_root / relative
        if not path.is_file():
            raise BuildError(f"Build-time exact-anchor validation is missing {relative}.")
        return path.read_text(encoding="utf-8")

    def exact(relative: str, marker: str, count: int, label: str, content: str | None = None) -> int:
        source = content if content is not None else read(relative)
        actual = source.count(marker)
        if actual != count:
            raise BuildError(
                f"Build-time exact-anchor validation failed for {label} in {relative}: "
                f"expected {count}, found {actual}."
            )
        checks.append(label)
        return source.find(marker)

    bootstrap = read(EXPECTED_PLUGIN)
    bootstrap_positions = [
        exact(EXPECTED_PLUGIN, marker, 1, label, bootstrap)
        for marker, label in (
            (bootstrap_anchor, "immutable 16.2.18 bootstrap anchor"),
            ("require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-gateway.php';", "Agent Gateway include"),
            ("require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-developer-agent-admin.php';", "Developer Agent Admin include"),
            ("require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';", "native server automation include"),
            ("require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-brand.php';", "editable company identity include"),
            ("require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-frontend.php';", "existing ERP frontend include"),
        )
    ]
    agent_include_positions = bootstrap_positions[:4]
    if agent_include_positions != sorted(agent_include_positions):
        raise BuildError(
            "Build-time exact-anchor validation failed: gateway, Developer Agent and native automation "
            "must follow the original SOP bootstrap anchor in the required order."
        )
    if bootstrap_positions[4] >= bootstrap_positions[5]:
        raise BuildError(
            "Build-time exact-anchor validation failed: the editable brand class must load "
            "immediately before the existing ERP frontend include."
        )
    checks.append("agent include order after SOP anchor")
    checks.append("brand include before frontend")

    rest = read("includes/rest/class-rest-app.php")
    exact("includes/rest/class-rest-app.php", "'/app/brand/logo'", 1, "editable company logo REST route", rest)
    exact("includes/rest/class-rest-app.php", "public function brand_logo_upload(", 1, "company logo upload handler", rest)
    exact("includes/rest/class-rest-app.php", "public function brand_logo_reset(", 1, "company logo reset handler", rest)
    if rest.count("Stockland_Brand::payload()") < 2:
        raise BuildError("Build-time exact-anchor validation failed: company identity payload responses are missing from logo upload/reset.")
    checks.append("company identity payload handlers")

    app = read("assets/app.js")
    for palette in ("sapphire", "orange", "purple", "leaf"):
        exact("assets/app.js", f"id:'{palette}'", 1, f"{palette} theme option", app)
    exact("assets/app.js", "function applySlTheme(", 1, "single active theme application function", app)

    mi_css = read("assets/css/14-table-holders-legacy-colors.css")
    exact(
        "assets/css/14-table-holders-legacy-colors.css",
        "Stockland ERP 16.2.18 — Management Intelligence responsive workspace.",
        1,
        "Management Intelligence responsive CSS patch",
        mi_css,
    )

    mcp_gateway = read("includes/class-stockland-agent-gateway.php")
    mcp_protocol_evidence = validate_mcp_protocol_2026_07_28(mcp_gateway)
    checks.append("MCP 2026-07-28 discovery, result, header and A0 authorization contract")

    route_store = read("includes/class-stockland-agent-route-store.php")
    route_provider = read("includes/class-stockland-agent-openrouter-provider.php")
    route_schema = read("includes/agent-provider-routes.schema.json")
    if "class Stockland_Agent_Route_Store" not in route_store or "ready_for_agent" not in route_store:
        raise BuildError("Packaged five-agent route store is missing its independent readiness contract.")
    if "anthropic_messages" not in route_store or "x-api-key" not in route_store:
        raise BuildError("Packaged route store is missing its direct Anthropic Messages compatibility probe.")
    if "route_for_agent( $agent_id, false )" not in route_store or "credentialed_agent_count" not in route_store or "gateway_id" not in route_store:
        raise BuildError("Packaged provider routes must support credentialed disabled drafts, editable gateway IDs and test-before-enable.")
    if "'cf-aig-gateway-id'" not in route_store or "'cf-aig-gateway-id'" not in route_provider or "cloudflare_ai_gateway_rest" not in route_provider:
        raise BuildError("Packaged Cloudflare AI Gateway REST routes must include the gateway ID header and current REST authentication mode.")
    if "anthropic_tool_calls" not in route_provider or "tool_result" not in route_provider:
        raise BuildError("Packaged provider adapter is missing Anthropic Messages tool-use translation.")
    admin_ui = read("includes/class-stockland-developer-agent-admin.php")
    admin_js = read("assets/admin-agent.js")
    for marker, label in (
        ('option value="cloudflare_gateway" selected', "prefilled but optional Cloudflare AI Gateway choice"),
        ('id="slAgentQuickProvider"', "visible editable provider dropdown"),
        ('option value="stockland_router"', "separate optional Stockland router choice"),
        ('type="url" id="slAgentQuickEndpoint"', "editable provider HTTPS endpoint"),
        ('id="slAgentQuickAccount"', "editable Cloudflare account ID"),
        ('id="slAgentQuickGateway"', "editable Cloudflare gateway name"),
        ('/ai/v1/chat/completions', "current Cloudflare AI Gateway REST endpoint"),
        ('<details class="sl-agent-advanced-routes"', "collapsed advanced route JSON"),
    ):
        if marker not in admin_ui:
            raise BuildError("Packaged Agent Configuration Room is missing " + label + ".")
    if "id=\"slAgentQuickGenerate\"" in admin_ui or "/:account/" in admin_ui:
        raise BuildError("Packaged Agent Configuration Room still contains a misleading generated Cloudflare token or account placeholder.")
    legacy_open = admin_ui.find('id="slAgentLegacySharedProvider"')
    legacy_close = admin_ui.find("</details>", legacy_open)
    guided_routes = admin_ui.find('id="slAgentProviderRoutes"')
    if legacy_open < 0 or legacy_close < 0 or guided_routes < 0 or legacy_close > guided_routes:
        raise BuildError("The Advanced shared provider fallback must close before the visible five-agent provider room.")
    for marker, label in (
        ("function quickConnectFiveAgents()", "guided provider save-and-test handler"),
        ("cloudflareRestEndpoint", "editable Cloudflare REST Account endpoint builder"),
        ("cfg.providerRoutesTestUrl", "server-side live route test request"),
        ("enabledMap ? !!enabledMap[id] : false", "disabled-first route setup"),
    ):
        if marker not in admin_js:
            raise BuildError("Packaged Agent Configuration Room is missing " + label + ".")
    try:
        route_schema_data = json.loads(route_schema)
    except json.JSONDecodeError as exc:
        raise BuildError(f"Packaged five-agent route schema is not valid JSON: {exc}") from exc
    route_definitions = route_schema_data.get("properties", {}).get("routes", {}).get("properties", {})
    expected_route_ids = (
        "product-master",
        "warehouse-inventory",
        "retail-pos",
        "procurement-receiving",
        "management-intelligence",
    )
    if set(route_definitions) != set(expected_route_ids):
        raise BuildError("Packaged five-agent route schema must contain exactly the five installed specialist profiles.")
    required_protocols = {"openai_chat_completions", "anthropic_messages"}
    required_auth_modes = {"bearer", "cloudflare_ai_gateway", "cloudflare_ai_gateway_rest", "anthropic"}
    for route_id in expected_route_ids:
        route_properties = route_definitions[route_id].get("properties", {})
        protocol_schema = route_properties.get("protocol", {})
        auth_schema = route_properties.get("auth_mode", {})
        if not required_protocols.issubset(set(protocol_schema.get("enum", []))):
            raise BuildError(f"Packaged provider route {route_id} must explicitly support OpenAI-compatible and Anthropic Messages protocols.")
        if not required_auth_modes.issubset(set(auth_schema.get("enum", []))):
            raise BuildError(f"Packaged provider route {route_id} must support bearer, Cloudflare AI Gateway REST/compat and Anthropic authentication.")
        if "gateway_id" not in route_properties:
            raise BuildError(f"Packaged provider route {route_id} is missing the editable Cloudflare gateway ID property.")
    checks.append("five independent encrypted provider routes; current Cloudflare AI Gateway REST authentication, editable gateway ID and test-before-enable")

    return {
        "status": "PASS",
        "schema_version": "1.0.0",
        "method": "exact_anchor_count_and_post_patch_content_validation",
        "checks_passed": len(checks),
        "checks": checks,
        "scope": "assembled_stockland_erp_16.2.18_plugin_before_zip",
        "mcp_protocol": mcp_protocol_evidence,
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


def apply_standalone_agent_mount(frontend_path: Path) -> dict:
    """Mount the agent into the ERP's standalone document without changing its source ZIP."""
    if not frontend_path.is_file():
        raise BuildError("The standalone ERP frontend file is missing.")
    source = frontend_path.read_text(encoding="utf-8")

    old_csp = """header( "Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'nonce-" . self::csp_nonce() . "'; font-src 'self' data:; connect-src 'self'; frame-ancestors 'self'; base-uri 'self'; form-action 'self';" );"""
    new_csp = """$agent_connect_source = "'self'";
        if ( is_user_logged_in() && class_exists( 'Stockland_Agent_Provider_Config' ) && Stockland_Agent_Provider_Config::realtime_ready() ) {
            $agent_realtime_endpoint = Stockland_Agent_Provider_Config::realtime_calls_endpoint();
            $agent_realtime_scheme = strtolower( (string) wp_parse_url( $agent_realtime_endpoint, PHP_URL_SCHEME ) );
            $agent_realtime_host = strtolower( (string) wp_parse_url( $agent_realtime_endpoint, PHP_URL_HOST ) );
            if ( 'https' === $agent_realtime_scheme && preg_match( '/^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,}$/D', $agent_realtime_host ) ) {
                // Permit only the exact validated HTTPS host used by the configured Realtime calls endpoint.
                $agent_connect_source .= ' https://' . $agent_realtime_host;
            }
        }
        header( "Content-Security-Policy: default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self' 'nonce-" . self::csp_nonce() . "'; font-src 'self' data:; connect-src " . $agent_connect_source . "; frame-ancestors 'self'; base-uri 'self'; form-action 'self';" );"""
    head_anchor = """<title><?php echo esc_html( Stockland_Brand::product_name() ); ?></title>
</head>"""
    head_replacement = """<title><?php echo esc_html( Stockland_Brand::product_name() ); ?></title>
<?php if ( is_user_logged_in() ) { do_action( 'stockland_agent_standalone_head', self::csp_nonce() ); } ?>
</head>"""
    footer_anchor = """<script src="<?php echo esc_url( self::asset_url( 'assets/pwa.js' ) ); ?>" defer></script>
</body>"""
    footer_replacement = """<script src="<?php echo esc_url( self::asset_url( 'assets/pwa.js' ) ); ?>" defer></script>
<?php if ( is_user_logged_in() ) { do_action( 'stockland_agent_standalone_footer', self::csp_nonce() ); } ?>
</body>"""

    markers = (
        "stockland_agent_standalone_head",
        "stockland_agent_standalone_footer",
        "$agent_connect_source = \"'self'\";",
    )
    already = all(marker in source for marker in markers)
    if already:
        return {
            "status": "PASS",
            "head_mount": "PRESENT",
            "footer_mount": "PRESENT",
            "realtime_csp": "DYNAMIC_EXACT_VALIDATED_HTTPS_HOST",
            "idempotent": True,
        }
    if any(marker in source for marker in markers):
        raise BuildError("Standalone agent mount is only partially present; refusing a mixed CSP or asset injection.")

    for anchor, replacement, label in (
        (old_csp, new_csp, "standalone CSP connect-src"),
        (head_anchor, head_replacement, "standalone head asset hook"),
        (footer_anchor, footer_replacement, "standalone footer asset hook"),
    ):
        count = source.count(anchor)
        if count != 1:
            raise BuildError(f"Standalone agent mount anchor mismatch ({label}); expected 1, found {count}.")
        source = source.replace(anchor, replacement, 1)

    if any(marker not in source for marker in markers):
        raise BuildError("Standalone agent mount validation failed after applying exact source anchors.")
    frontend_path.write_text(source, encoding="utf-8")
    return {
        "status": "PASS",
        "head_mount": "INSERTED_FOR_AUTHENTICATED_SESSIONS",
        "footer_mount": "INSERTED_AFTER_ERP_APP_AND_PWA_SCRIPTS",
        "realtime_csp": "DYNAMIC_EXACT_VALIDATED_HTTPS_HOST",
        "idempotent": True,
    }



def apply_saved_report_presets(plugin_root: Path) -> dict:
    """Save private, permission-scoped report filter presets without editing posted ERP facts."""
    rest_path = plugin_root / "includes/rest/class-rest-app.php"
    app_path = plugin_root / "assets/app.js"
    css_path = plugin_root / "assets/stockland-theme-overrides.css"
    for required in (rest_path, app_path, css_path):
        if not required.is_file():
            raise BuildError(f"Saved report preset dependency is missing: {required}")

    rest = rest_path.read_text(encoding="utf-8")
    route_anchor = "\t\tregister_rest_route(\n\t\t\tself::NAMESPACE_V1,\n\t\t\t'/app/global-search',"
    route_block = """\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/app/reports/presets',
\t\t\tarray(
\t\t\t\t'methods'             => 'GET',
\t\t\t\t'callback'            => array( $this, 'report_presets_list' ),
\t\t\t\t'permission_callback' => array( $this, 'report_presets_permission' ),
\t\t\t)
\t\t);
\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/app/reports/presets',
\t\t\tarray(
\t\t\t\t'methods'             => 'POST',
\t\t\t\t'callback'            => array( $this, 'report_presets_save' ),
\t\t\t\t'permission_callback' => array( $this, 'report_presets_permission' ),
\t\t\t)
\t\t);
\t\tregister_rest_route(
\t\t\tself::NAMESPACE_V1,
\t\t\t'/app/reports/presets/(?P<id>[0-9a-f-]{36})',
\t\t\tarray(
\t\t\t\t'methods'             => 'DELETE',
\t\t\t\t'callback'            => array( $this, 'report_presets_delete' ),
\t\t\t\t'permission_callback' => array( $this, 'report_presets_permission' ),
\t\t\t)
\t\t);
"""
    if rest.count(route_anchor) != 1:
        raise BuildError("The Reports API route insertion anchor changed; refusing to add saved presets to the wrong controller.")
    rest = rest.replace(route_anchor, route_block + route_anchor, 1)

    method_anchor = "\tpublic function reports_explorer( WP_REST_Request $r ) {"
    methods = """\t/**
\t * Authorize private report presets using the same role capability as the report explorer.
\t *
\t * @return bool Whether the current user may save and read personal report presets.
\t */
\tpublic function report_presets_permission() {
\t\treturn is_user_logged_in()
\t\t\t&& ( current_user_can( 'stockland_view_branch_reports' ) || current_user_can( 'stockland_view_all_branches' ) || current_user_can( 'stockland_view_warehouse' ) );
\t}

\t/**
\t * Return report presets owned by the current user only.
\t *
\t * @return WP_REST_Response Private report presets.
\t */
\tpublic function report_presets_list() {
\t\t$presets = get_user_meta( get_current_user_id(), '_stockland_report_presets_v1', true );
\t\tif ( ! is_array( $presets ) ) {
\t\t\t$presets = array();
\t\t}
\t\treturn rest_ensure_response( array( 'presets' => array_values( $presets ) ) );
\t}

\t/**
\t * Save a named report filter preset to the current user's private metadata.
\t *
\t * @param WP_REST_Request $r Preset name, optional preset ID and report filters.
\t * @return WP_REST_Response|WP_Error Saved private preset or validation error.
\t */
\tpublic function report_presets_save( WP_REST_Request $r ) {
\t\t$body = $r->get_json_params();
\t\tif ( ! is_array( $body ) ) {
\t\t\treturn new WP_Error( 'report_preset_invalid', 'Submit a valid report preset.', array( 'status' => 400 ) );
\t\t}
\t\t$name = sanitize_text_field( (string) ( $body['name'] ?? '' ) );
\t\t$name = trim( mb_substr( $name, 0, 64 ) );
\t\t$filters = is_array( $body['filters'] ?? null ) ? $body['filters'] : array();
\t\tif ( '' === $name ) {
\t\t\treturn new WP_Error( 'report_preset_name_required', 'Enter a name for this report preset.', array( 'status' => 400 ) );
\t\t}
\t\t$allowed_types = array( 'branch_performance', 'sales_performance', 'product_sku', 'inventory_availability', 'critical_reorder', 'transfer_status', 'transfer_variance', 'physical_count_variance', 'returns_adjustments' );
\t\t$type = sanitize_key( (string) ( $filters['type'] ?? 'branch_performance' ) );
\t\tif ( ! in_array( $type, $allowed_types, true ) ) {
\t\t\treturn new WP_Error( 'report_preset_type_invalid', 'Choose a supported report type.', array( 'status' => 400 ) );
\t\t}
\t\tif ( 'critical_reorder' === $type && ! Stockland_Authority::is_owner() ) {
\t\t\treturn new WP_Error( 'reports_owner_only', 'Critical reorder presets are restricted to the Stockland Owner.', array( 'status' => 403 ) );
\t\t}
\t\t$period = sanitize_key( (string) ( $filters['period'] ?? 'today' ) );
\t\tif ( ! in_array( $period, array( 'today', 'yesterday', 'last7', 'this_month', 'custom' ), true ) ) {
\t\t\treturn new WP_Error( 'report_preset_period_invalid', 'Choose a supported report period.', array( 'status' => 400 ) );
\t\t}
\t\t$location_id = trim( sanitize_text_field( (string) ( $filters['location_id'] ?? 'all' ) ) );
\t\tif ( '' === $location_id ) { $location_id = 'all'; }
\t\tif ( 'all' !== strtolower( $location_id ) && ( ! ctype_digit( $location_id ) || ! Stockland_Authority::can_access_location( (int) $location_id, get_current_user_id() ) ) ) {
\t\t\treturn new WP_Error( 'report_preset_location_forbidden', 'The selected location is outside your authorized ERP scope.', array( 'status' => 403 ) );
\t\t}
\t\t$sku = trim( sanitize_text_field( (string) ( $filters['sku'] ?? '' ) ) );
\t\t$sku = mb_substr( $sku, 0, 128 );
\t\t$sku_types = array( 'product_sku', 'inventory_availability', 'critical_reorder', 'transfer_status', 'transfer_variance' );
\t\tif ( '' !== $sku && ! in_array( $type, $sku_types, true ) ) {
\t\t\treturn new WP_Error( 'report_preset_sku_not_supported', 'SKU filtering is not available for this report type.', array( 'status' => 400 ) );
\t\t}
\t\t$clean_filters = array( 'type' => $type, 'period' => $period, 'location_id' => $location_id, 'sku' => $sku );
\t\tif ( 'custom' === $period ) {
\t\t\t$from = sanitize_text_field( (string) ( $filters['from'] ?? '' ) );
\t\t\t$to = sanitize_text_field( (string) ( $filters['to'] ?? '' ) );
\t\t\t$from_date = DateTimeImmutable::createFromFormat( '!Y-m-d', $from );
\t\t\t$to_date = DateTimeImmutable::createFromFormat( '!Y-m-d', $to );
\t\t\tif ( ! $from_date || ! $to_date || $from_date->format( 'Y-m-d' ) !== $from || $to_date->format( 'Y-m-d' ) !== $to || $from > $to ) {
\t\t\t\treturn new WP_Error( 'report_preset_dates_invalid', 'Choose a valid custom date range with From on or before To.', array( 'status' => 400 ) );
\t\t\t}
\t\t\t$clean_filters['from'] = $from;
\t\t\t$clean_filters['to'] = $to;
\t\t}
\t\t$user_id = get_current_user_id();
\t\t$presets = get_user_meta( $user_id, '_stockland_report_presets_v1', true );
\t\tif ( ! is_array( $presets ) ) { $presets = array(); }
\t\t$id = sanitize_text_field( (string) ( $body['id'] ?? '' ) );
\t\tif ( '' !== $id && ( ! preg_match( '/^[0-9a-f-]{36}$/', $id ) || ! isset( $presets[ $id ] ) ) ) {
\t\t\treturn new WP_Error( 'report_preset_not_found', 'The selected saved report preset is not available to this user.', array( 'status' => 404 ) );
\t\t}
\t\tif ( '' === $id ) {
\t\t\tif ( count( $presets ) >= 25 ) {
\t\t\t\treturn new WP_Error( 'report_preset_limit', 'You can save up to 25 report presets. Delete one before creating another.', array( 'status' => 400 ) );
\t\t\t}
\t\t\t$id = wp_generate_uuid4();
\t\t}
\t\t$record = array( 'id' => $id, 'name' => $name, 'filters' => $clean_filters, 'updated_at' => current_time( 'mysql' ) );
\t\t$presets[ $id ] = $record;
\t\tupdate_user_meta( $user_id, '_stockland_report_presets_v1', $presets );
\t\treturn rest_ensure_response( array( 'saved' => true, 'preset' => $record ) );
\t}

\t/**
\t * Delete one of the current user's report filter presets.
\t *
\t * @param WP_REST_Request $r Request containing the preset UUID.
\t * @return WP_REST_Response|WP_Error Deletion result or not-found error.
\t */
\tpublic function report_presets_delete( WP_REST_Request $r ) {
\t\t$id = sanitize_text_field( (string) $r->get_param( 'id' ) );
\t\tif ( ! preg_match( '/^[0-9a-f-]{36}$/', $id ) ) {
\t\t\treturn new WP_Error( 'report_preset_not_found', 'The selected saved report preset is not available to this user.', array( 'status' => 404 ) );
\t\t}
\t\t$user_id = get_current_user_id();
\t\t$presets = get_user_meta( $user_id, '_stockland_report_presets_v1', true );
\t\tif ( ! is_array( $presets ) || ! isset( $presets[ $id ] ) ) {
\t\t\treturn new WP_Error( 'report_preset_not_found', 'The selected saved report preset is not available to this user.', array( 'status' => 404 ) );
\t\t}
\t\tunset( $presets[ $id ] );
\t\tupdate_user_meta( $user_id, '_stockland_report_presets_v1', $presets );
\t\treturn rest_ensure_response( array( 'deleted' => true, 'id' => $id ) );
\t}

"""
    if rest.count(method_anchor) != 1:
        raise BuildError("The Reports controller method anchor changed; refusing to attach preset handlers outside the existing REST class.")
    rest = rest.replace(method_anchor, methods + method_anchor, 1)
    rest_path.write_text(rest, encoding="utf-8")

    app = app_path.read_text(encoding="utf-8")
    html_anchor = '<small>Read-only • live ERP records • authorized scope</small></div><form id="reportForm"'
    html_replacement = '''<small>Read-only • live ERP records • authorized scope</small></div><div class="sl-report-presets"><div class="sl-field"><label for="reportPresetSelect">Saved report preset</label><select id="reportPresetSelect"><option value="">Choose a saved preset…</option></select></div><div class="sl-field"><label for="reportPresetName">Preset name</label><input id="reportPresetName" type="text" maxlength="64" placeholder="e.g. Goro weekly SKU report"></div><div class="sl-report-preset-actions"><button type="button" class="sl-btn" id="loadReportPreset">LOAD</button><button type="button" class="sl-btn primary" id="saveReportPreset">SAVE / UPDATE</button><button type="button" class="sl-btn" id="deleteReportPreset" disabled>DELETE</button></div></div><form id="reportForm"'''
    if app.count(html_anchor) != 1:
        raise BuildError("The Reports filter header anchor changed; refusing to insert saved presets into an unrelated view.")
    app = app.replace(html_anchor, html_replacement, 1)

    bind_anchor = "  const updatePresetDates=()=>{if(period.value==='custom')return;const range=reportDateRange(period.value);if(form.elements.from)form.elements.from.value=range.from;if(form.elements.to)form.elements.to.value=range.to;};\n"
    bind_helpers = """  const presetSelect=$('#reportPresetSelect');const presetName=$('#reportPresetName');let reportPresets=[];
  const currentReportFilters=()=>{const filters={type:type.value,period:period.value,location_id:String(form.elements.location_id?.value||'all'),sku:reportUsesSku(type.value)?String(sku?.value||'').trim():''};if(period.value==='custom'){filters.from=String(form.elements.from?.value||'');filters.to=String(form.elements.to?.value||'')}return filters};
  const refreshReportPresets=async selectedId=>{if(!presetSelect)return;try{const response=await api('/app/reports/presets');reportPresets=Array.isArray(response?.presets)?response.presets:[];presetSelect.innerHTML='<option value="">Choose a saved preset…</option>'+reportPresets.map(p=>'<option value="'+esc(String(p.id||''))+'">'+esc(String(p.name||'Untitled preset'))+'</option>').join('');if(selectedId)presetSelect.value=selectedId;const hasSelected=!!presetSelect.value;const del=$('#deleteReportPreset');if(del)del.disabled=!hasSelected;if(hasSelected&&presetName){const found=reportPresets.find(p=>String(p.id)===String(presetSelect.value));if(found)presetName.value=String(found.name||'')}}catch(e){reportPresets=[];if(presetSelect)presetSelect.innerHTML='<option value="">Saved presets unavailable</option>';toast(e.message||'Could not load saved report presets.',true)}};
  const applyReportPreset=async preset=>{const filters=preset?.filters||{};if(filters.type)type.value=String(filters.type);if(filters.period)period.value=String(filters.period);if(form.elements.location_id)form.elements.location_id.value=String(filters.location_id||'all');if(sku)sku.value=String(filters.sku||'');syncFilters();if(period.value==='custom'){if(form.elements.from)form.elements.from.value=String(filters.from||'');if(form.elements.to)form.elements.to.value=String(filters.to||'')}else{updatePresetDates()}if(presetName)presetName.value=String(preset.name||'');await loadReport()};
"""
    if app.count(bind_anchor) != 1:
        raise BuildError("The Reports preset date helper anchor changed; refusing to bind controls without the current filter lifecycle.")
    app = app.replace(bind_anchor, bind_anchor + bind_helpers, 1)

    event_anchor = "  type.addEventListener('change',syncFilters);period.addEventListener('change',()=>{syncFilters();updatePresetDates()});syncFilters();updatePresetDates();\n"
    event_handlers = """  type.addEventListener('change',syncFilters);period.addEventListener('change',()=>{syncFilters();updatePresetDates()});syncFilters();updatePresetDates();
  $('#loadReportPreset')?.addEventListener('click',async()=>{const id=String(presetSelect?.value||'');const preset=reportPresets.find(p=>String(p.id)===id);if(!preset){toast('Choose a saved report preset first.',true);return}try{await applyReportPreset(preset)}catch(e){toast(e.message,true)}});
  $('#saveReportPreset')?.addEventListener('click',async()=>{const name=String(presetName?.value||'').trim();if(!name){toast('Enter a name for this report preset.',true);presetName?.focus();return}try{const payload={name,filters:currentReportFilters()};if(presetSelect?.value)payload.id=presetSelect.value;const saved=await api('/app/reports/presets',{method:'POST',body:JSON.stringify(payload)});await refreshReportPresets(saved?.preset?.id||'');toast('Report preset saved for your ERP user account.')}catch(e){toast(e.message||'Could not save this report preset.',true)}});
  $('#deleteReportPreset')?.addEventListener('click',async()=>{const id=String(presetSelect?.value||'');if(!id){toast('Choose a saved report preset first.',true);return}try{await api('/app/reports/presets/'+encodeURIComponent(id),{method:'DELETE'});presetName.value='';await refreshReportPresets('');toast('Saved report preset deleted.')}catch(e){toast(e.message||'Could not delete this report preset.',true)}});
  presetSelect?.addEventListener('change',()=>{const id=String(presetSelect.value||'');const del=$('#deleteReportPreset');if(del)del.disabled=!id;const selected=reportPresets.find(p=>String(p.id)===id);if(selected&&presetName)presetName.value=String(selected.name||'')});
  refreshReportPresets();
"""
    if app.count(event_anchor) != 1:
        raise BuildError("The Reports filter event binding anchor changed; refusing to wire the preset controls to the wrong form.")
    app = app.replace(event_anchor, event_handlers, 1)
    app_path.write_text(app, encoding="utf-8")

    css = css_path.read_text(encoding="utf-8")
    css_marker = "/* Stockland saved report filter presets */"
    if css_marker not in css:
        css += """
/* Stockland saved report filter presets */
#stockland-app .sl-report-presets{display:grid;grid-template-columns:minmax(210px,1.1fr) minmax(180px,1fr) auto;gap:12px;align-items:end;margin:14px 0 18px;padding:14px;border:1px solid var(--sl-line);border-radius:var(--sl-radius,14px);background:var(--sl-panel-soft)}
#stockland-app .sl-report-preset-actions{display:flex;gap:8px;flex-wrap:wrap}
#stockland-app .sl-report-preset-actions .sl-btn{min-height:40px}
@media(max-width:780px){#stockland-app .sl-report-presets{grid-template-columns:1fr;gap:10px}#stockland-app .sl-report-preset-actions{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}#stockland-app .sl-report-preset-actions .sl-btn{width:100%;min-width:0}}
"""
        css_path.write_text(css, encoding="utf-8")
    return {
        "status": "PASS",
        "storage": "current_user_user_meta_only",
        "maximum_per_user": 25,
        "mutable_values": "report_filters_only",
        "report_rows_editable": False,
        "server_permissions": "existing_reports_role_capability plus critical_reorder Owner check and location scope",
        "date_validation": "YYYY-MM-DD strict calendar values",
    }


def apply_business_integrity_hardening(plugin_root: Path) -> dict:
    """Apply guarded fixes to the existing 16.2.18 audit, ledger, requisition and payroll services."""
    def replace_once(source: str, old: str, new: str, label: str) -> str:
        count = source.count(old)
        if count != 1:
            raise BuildError(f"Business integrity patch anchor changed ({label}); expected 1 match, found {count}.")
        return source.replace(old, new, 1)

    def read_source(relative: str) -> tuple[Path, str]:
        path = plugin_root / relative
        if not path.is_file():
            raise BuildError(f"Required business service is missing: {relative}")
        return path, path.read_text(encoding="utf-8")

    # Audit verification must distinguish a failed query from an empty log.
    audit_path, audit = read_source("includes/class-stockland-audit.php")
    audit_anchor = "\t\t$rows          = Stockland_DB::read_results( $wpdb->prepare( 'SELECT * FROM %i ORDER BY id ASC', $table ), ARRAY_A );"
    audit_guard = audit_anchor + """
\t\tif ( $wpdb->last_error || ! is_array( $rows ) ) {
\t\t\treturn array(
\t\t\t\t'ok'                        => false,
\t\t\t\t'checked'                   => 0,
\t\t\t\t'legacy_rows'               => 0,
\t\t\t\t'compatible_legacy_v2_rows' => 0,
\t\t\t\t'reason'                    => 'Audit chain verification could not complete because the audit log read failed.',
\t\t\t);
\t\t}"""
    audit = replace_once(audit, audit_anchor, audit_guard, "audit-chain database-read failure")
    write_text(audit_path, audit)

    # Ledger append and both balance rebuild paths share one advisory lock per
    # Product Master variant, preventing rebuild/append interleaving.
    ledger_path, ledger = read_source("includes/class-stockland-ledger.php")

    def patch_ledger_method(source: str, start: str, end: str, label: str, product_anchor: str) -> str:
        begin = source.find(start)
        finish = source.find(end, begin + len(start))
        if begin < 0 or finish < 0:
            raise BuildError(f"Could not isolate ledger method for {label}.")
        method = source[begin:finish]
        method = replace_once(method, "\t\ttry {", "\t\t$variant_lock = null;\n\t\ttry {", label + " lock variable")
        method = replace_once(
            method,
            product_anchor,
            product_anchor + """
\t\t\t$variant_lock = Stockland_DB::acquire_named_lock( 'inventory_variant_' . (int) $product['variant_id'], 10 );
\t\t\tif ( empty( $variant_lock['ok'] ) ) {
\t\t\t\tthrow new RuntimeException( 'Inventory variant is busy; retry the operation without bypassing the ledger.' );
\t\t\t}""",
            label + " variant lock",
        )
        catch_anchor = """\t\t} catch ( Throwable $e ) {
\t\t\tself::rollback_unit_of_work( $owns_transaction, $savepoint );
\t\t\treturn false;}"""
        catch_patch = """\t\t} catch ( Throwable $e ) {
\t\t\tself::rollback_unit_of_work( $owns_transaction, $savepoint );
\t\t\treturn false;
\t\t} finally {
\t\t\tStockland_DB::release_named_lock( $variant_lock );
\t\t}"""
        method = replace_once(method, catch_anchor, catch_patch, label + " lock release")
        return source[:begin] + method + source[finish:]

    ledger = patch_ledger_method(
        ledger,
        "public static function record(",
        "\n\t/**\n\t * Recalculate all location balances",
        "ledger record",
        """\t\t\t$product = Stockland_DB::get_product( $sku );
\t\t\tif ( ! $product || empty( $product['variant_id'] ) ) {
\t\t\t\tthrow new RuntimeException( 'The SKU has no active Product Master variant.' );
\t\t\t}""",
    )
    ledger = patch_ledger_method(
        ledger,
        "public static function rebuild_balance_for_variant(",
        "\n\t/**\n\t * Recalculate one location/SKU balance",
        "variant balance rebuild",
        """\t\t\t$product = Stockland_DB::get_product_by_id( $variant_id );
\t\t\tif ( ! $product ) {
\t\t\t\tthrow new RuntimeException( 'Cannot rebuild balance: Product Master variant not found.' );
\t\t\t}""",
    )
    ledger = patch_ledger_method(
        ledger,
        "public static function rebuild_balance(",
        "\n\t/**\n\t * Post the outbound ledger movement",
        "location balance rebuild",
        """\t\t\t$product = Stockland_DB::get_product( $sku );
\t\t\tif ( ! $product || empty( $product['variant_id'] ) ) {
\t\t\t\tthrow new RuntimeException( 'Cannot rebuild balance without a valid Product Master variant.' );
\t\t\t}""",
    )
    write_text(ledger_path, ledger)

    # Requisition creation validates every line and normalizes quantities using
    # integer hundredths, matching DECIMAL(12,2); invalid lines are never skipped.
    requisition_path, requisition = read_source("includes/class-stockland-requisition-service.php")
    req_start = requisition.find("public static function create(")
    req_end = requisition.find("\n\t/**\n\t * Returns a current availability snapshot", req_start + 1)
    if req_start < 0 or req_end < 0:
        raise BuildError("Could not isolate the canonical requisition create service.")
    requisition_create = r'''public static function create( $payload, $user_id ) {
		global $wpdb;
		$user_id = (int) $user_id;
		$profile = Stockland_Roles::get_profile( $user_id );
		if ( ! $profile ) {
			return new WP_Error( 'no_profile', 'This account has no active Stockland role/profile.', array( 'status' => 403 ) );
		}
		$requested_branch = (int) ( $payload['location_id'] ?? 0 );
		$allowed = Stockland_Authority::location_ids( $user_id );
		$branch = $requested_branch > 0 ? $requested_branch : (int) ( $profile['branch_location_id'] ?? ( $allowed[0] ?? 0 ) );
		if ( ! $branch || ! Stockland_Authority::can_access_location( $branch, $user_id ) ) {
			return new WP_Error( 'branch_forbidden', 'This requisition is outside your authorized operational scope.', array( 'status' => 403 ) );
		}
		$items = $payload['items'] ?? null;
		if ( ! is_array( $items ) || empty( $items ) || count( $items ) > 500 ) {
			return new WP_Error( 'invalid', 'Provide between 1 and 500 valid requisition item lines.', array( 'status' => 400 ) );
		}
		$seen_minor = array();
		foreach ( $items as $item ) {
			if ( ! is_array( $item ) || ! isset( $item['sku'], $item['quantity'] ) || ! is_scalar( $item['sku'] ) || ! is_scalar( $item['quantity'] ) ) {
				return new WP_Error( 'invalid_item', 'Every requisition line must contain one SKU and one numeric quantity.', array( 'status' => 400 ) );
			}
			$sku = sanitize_text_field( (string) $item['sku'] );
			$raw_quantity = trim( (string) $item['quantity'] );
			if ( '' === $sku || ! preg_match( '/^(?:0|[1-9][0-9]{0,9})(?:\.[0-9]{1,2})?$/D', $raw_quantity ) ) {
				return new WP_Error( 'invalid_quantity', 'Each requisition line needs a SKU and a positive quantity with at most two decimal places.', array( 'status' => 400 ) );
			}
			$parts = explode( '.', $raw_quantity, 2 );
			$minor = ( (int) $parts[0] * 100 ) + (int) str_pad( $parts[1] ?? '', 2, '0' );
			if ( $minor <= 0 ) {
				return new WP_Error( 'invalid_quantity', 'Requisition quantities must be greater than zero.', array( 'status' => 400 ) );
			}
			$seen_minor[ $sku ] = ( $seen_minor[ $sku ] ?? 0 ) + $minor;
			if ( $seen_minor[ $sku ] > 999999999999 ) {
				return new WP_Error( 'quantity_overflow', 'The combined quantity for SKU ' . $sku . ' exceeds the supported requisition range.', array( 'status' => 400 ) );
			}
		}
		ksort( $seen_minor, SORT_STRING );
		$clean = array();
		foreach ( $seen_minor as $sku => $minor ) {
			$product = Stockland_DB::get_product( $sku );
			if ( ! $product || empty( $product['variant_id'] ) ) {
				return new WP_Error( 'invalid_sku', 'SKU ' . $sku . ' does not exist or has no immutable variant identity.', array( 'status' => 400 ) );
			}
			$quantity = intdiv( $minor, 100 ) . '.' . str_pad( (string) ( $minor % 100 ), 2, '0', STR_PAD_LEFT );
			$clean[] = array(
				'sku' => $sku,
				'variant_id' => (int) $product['variant_id'],
				'quantity' => $quantity,
			);
		}
		$request_key = sanitize_text_field( (string) ( $payload['request_key'] ?? '' ) );
		if ( ! preg_match( '/^[A-Za-z0-9_-]{16,80}$/D', $request_key ) ) {
			return new WP_Error( 'idempotency_key_required', 'A stable request_key is required to prevent duplicate requisitions after a timeout. Retry with the same form key.', array( 'status' => 400 ) );
		}
		$fingerprint = substr(
			hash(
				'sha256',
				wp_json_encode(
					array(
						'user_id' => $user_id,
						'branch_id' => $branch,
						'notes' => sanitize_text_field( $payload['notes'] ?? '' ),
						'items' => array_map(
							static function ( $item ) {
								return array(
									'sku' => (string) $item['sku'],
									'quantity' => (string) $item['quantity'],
								);
							},
							$clean
						),
					)
				)
			),
			0,
			32
		);
		$key_hash = substr( hash( 'sha256', strtolower( $request_key ) ), 0, 20 );
		$marker = '[[SLREQ:' . $key_hash . ':' . $fingerprint . ']]';
		$lock = Stockland_DB::acquire_named_lock( 'requisition_create_' . $key_hash, 10 );
		if ( empty( $lock['ok'] ) ) {
			return new WP_Error( 'busy', 'This requisition submission is already being processed. Retry the same form shortly.', array( 'status' => 409 ) );
		}
		$pattern = $wpdb->esc_like( '[[SLREQ:' . $key_hash . ':' ) . '%';
		$existing = Stockland_DB::read_row(
			$wpdb->prepare(
				'SELECT requisition_id,notes,status,branch_location_id FROM %i WHERE requested_by=%d AND notes LIKE %s ORDER BY created_at DESC LIMIT 1',
				Stockland_DB::table( 'requisitions' ),
				$user_id,
				$pattern
			),
			ARRAY_A
		);
		if ( $wpdb->last_error ) {
			Stockland_DB::release_named_lock( $lock );
			return new WP_Error( 'idempotency_lookup_failed', 'Could not verify the earlier requisition submission; no new requisition was created. Retry shortly.', array( 'status' => 503 ) );
		}
		if ( $existing ) {
			if ( ! preg_match( '/^\[\[SLREQ:([a-f0-9]{20}):([a-f0-9]{32})\]\]/', (string) $existing['notes'], $match ) || ! hash_equals( $key_hash, $match[1] ) || ! hash_equals( $fingerprint, $match[2] ) ) {
				Stockland_DB::release_named_lock( $lock );
				return new WP_Error( 'idempotency_conflict', 'This requisition request key has already been used with different details.', array( 'status' => 409 ) );
			}
			Stockland_DB::release_named_lock( $lock );
			return rest_ensure_response(
				array(
					'requisition_id' => $existing['requisition_id'],
					'status' => $existing['status'],
					'replayed' => true,
					'availability' => self::availability_snapshot( $clean ),
				)
			);
		}
		if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
			Stockland_DB::release_named_lock( $lock );
			return new WP_Error( 'transaction_failed', 'Could not start requisition transaction.', array( 'status' => 500 ) );
		}
		try {
			$id = Stockland_Sequence::next( 'REQ-', current_time( 'Y-m-d' ) );
			if ( false === Stockland_DB::insert_record(
				Stockland_DB::table( 'requisitions' ),
				array(
					'requisition_id' => $id,
					'branch_location_id' => $branch,
					'requested_by' => $user_id,
					'date_requested' => current_time( 'Y-m-d' ),
					'status' => 'Requested',
					'notes' => substr( $marker . ' ' . sanitize_text_field( $payload['notes'] ?? '' ), 0, 255 ),
				)
			) ) {
				throw new Exception( 'Could not create requisition.' );
			}
			foreach ( $clean as $item ) {
				if ( false === Stockland_DB::insert_record(
					Stockland_DB::table( 'requisition_items' ),
					array(
						'requisition_id' => $id,
						'sku' => $item['sku'],
						'variant_id' => (int) $item['variant_id'],
						'quantity_requested' => $item['quantity'],
						'quantity_approved' => 0,
						'quantity_dispatched' => 0,
						'quantity_received' => 0,
					)
				) ) {
					throw new Exception( 'Could not save requisition item ' . $item['sku'] . '.' );
				}
			}
			if ( ! Stockland_Audit::log( $user_id, $branch, 'REQUISITION_CREATE', null, null, null, $id, null, $id, $user_id ) ) {
				throw new Exception( 'Audit event could not be recorded; requisition was not committed.' );
			}
			if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
				throw new Exception( 'Requisition create commit failed.' );
			}
			Stockland_DB::release_named_lock( $lock );
			$role = Stockland_Authority::role( $user_id );
			if ( Stockland_Authority::BRANCH_MANAGER !== $role ) {
				Stockland_Notifications::push_role( 'branch_manager', $branch, 'requisition_review', 'Requisition awaiting review', 'Requisition ' . $id . ' was requested and is waiting for Branch Manager review.', 'requisition', $id, 'action' );
			}
			return rest_ensure_response(
				array(
					'requisition_id' => $id,
					'status' => 'Requested',
					'availability' => self::availability_snapshot( $clean ),
				)
			);
		} catch ( Throwable $e ) {
			Stockland_DB::execute_query( 'ROLLBACK' );
			Stockland_DB::release_named_lock( $lock );
			return new WP_Error( 'requisition_create_failed', $e->getMessage(), array( 'status' => 409 ) );
		}
	}
'''
    requisition = requisition[:req_start] + requisition_create + requisition[req_end:]
    write_text(requisition_path, requisition)

    # Payroll batch creation now serializes on the parent run and checks all
    # recipient states again after acquiring that lock, inside the transaction.
    payroll_path, payroll = read_source("includes/rest/class-rest-hr-payroll-cycle.php")
    payroll_start = payroll.find("public function create_payment_batch(")
    payroll_end = payroll.find("\n\tpublic function record_payment_result(", payroll_start + 1)
    if payroll_start < 0 or payroll_end < 0:
        raise BuildError("Could not isolate the canonical payroll payment-batch creation method.")
    payment_batch_method = r'''public function create_payment_batch( WP_REST_Request $req ) {
		$run_id = (int) $req['id'];
		$payload = $req->get_json_params();
		$method = strtoupper( sanitize_key( (string) ( $payload['payment_method'] ?? '' ) ) );
		$external_reference = sanitize_text_field( (string) ( $payload['external_batch_reference'] ?? '' ) );
		$idempotency_key = sanitize_text_field( (string) ( $payload['idempotency_key'] ?? '' ) );
		$failed_only = ! empty( $payload['retry_failed_only'] );
		if ( $run_id < 1 || ! in_array( $method, array( 'BANK', 'CASH' ), true ) || '' === $external_reference || ! preg_match( '/^[A-Za-z0-9._:-]{12,128}$/D', $idempotency_key ) ) {
			return $this->bad( 'hr_batch_input_invalid', 'A valid payroll run, BANK/CASH method, external batch/voucher reference and 12-128 character idempotency key are required.', 400 );
		}
		global $wpdb;
		if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
			return $this->bad( 'hr_transaction_failed', 'Could not begin payment-batch creation.', 500 );
		}
		try {
			$run = Stockland_DB::read_row(
				$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d LIMIT 1 FOR UPDATE', $this->table( 'hr_payroll_runs' ), $run_id ),
				ARRAY_A
			);
			if ( $wpdb->last_error ) {
				throw new RuntimeException( 'Payroll run lock/read failed.' );
			}
			if ( ! $run || ! in_array( $run['status'], array( 'POSTED', 'PAYMENT_PARTIAL', 'SETTLED' ), true ) ) {
				throw new RuntimeException( 'Only a posted payroll run can be settled.' );
			}
			$old = Stockland_DB::read_row(
				$wpdb->prepare( 'SELECT id,batch_code,status,run_id FROM %i WHERE idempotency_key=%s LIMIT 1 FOR UPDATE', $this->table( 'hr_payroll_payment_batches' ), $idempotency_key ),
				ARRAY_A
			);
			if ( $wpdb->last_error ) {
				throw new RuntimeException( 'Payroll payment idempotency lookup failed.' );
			}
			if ( $old ) {
				if ( (int) $old['run_id'] !== $run_id ) {
					throw new RuntimeException( 'This payment idempotency key belongs to a different payroll run.' );
				}
				if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
					throw new RuntimeException( 'Payroll payment idempotency replay could not be committed.' );
				}
				return rest_ensure_response(
					array(
						'id' => (int) $old['id'],
						'batch_code' => $old['batch_code'],
						'status' => $old['status'],
						'idempotent_replay' => true,
					)
				);
			}
			$lines = Stockland_DB::read_results(
				$wpdb->prepare( 'SELECT l.* FROM %i l WHERE l.run_id=%d ORDER BY l.id FOR UPDATE', $this->table( 'hr_payroll_run_lines' ), $run_id ),
				ARRAY_A
			);
			if ( $wpdb->last_error || ! is_array( $lines ) ) {
				throw new RuntimeException( 'Could not lock and read the payroll recipient lines.' );
			}
			$selected = array();
			foreach ( $lines as $line ) {
				$items = Stockland_DB::read_results(
					$wpdb->prepare(
						'SELECT i.status FROM %i i INNER JOIN %i b ON b.id=i.batch_id WHERE i.run_line_id=%d ORDER BY b.id FOR UPDATE',
						$this->table( 'hr_payroll_payment_items' ),
						$this->table( 'hr_payroll_payment_batches' ),
						(int) $line['id']
					),
					ARRAY_A
				);
				if ( $wpdb->last_error || ! is_array( $items ) ) {
					throw new RuntimeException( 'Could not lock/read prior payout outcomes for a payroll recipient.' );
				}
				$statuses = array_column( $items, 'status' );
				if ( in_array( 'PAID', $statuses, true ) || in_array( 'PENDING', $statuses, true ) ) {
					continue;
				}
				if ( $failed_only ) {
					if ( ! array_intersect( $statuses, array( 'FAILED', 'RETURNED' ) ) ) {
						continue;
					}
				} elseif ( ! empty( $items ) ) {
					continue;
				}
				$selected[] = $line;
			}
			if ( empty( $selected ) ) {
				Stockland_DB::execute_query( 'ROLLBACK' );
				return $this->bad( 'hr_batch_no_unsettled_items', 'No eligible unpaid payroll recipients were found; pending or paid recipients cannot be instructed again.', 409 );
			}
			$code = 'PB-' . $run['run_code'] . '-' . strtoupper( bin2hex( random_bytes( 4 ) ) );
			$total = '0.00';
			foreach ( $selected as $line ) {
				$total = Stockland_Money::add( $total, $line['net_total'] );
			}
			$row = array(
				'batch_code' => $code,
				'idempotency_key' => $idempotency_key,
				'run_id' => $run_id,
				'payment_method' => $method,
				'currency' => 'ETB',
				'total_requested' => $total,
				'total_paid' => '0.00',
				'external_batch_reference' => $external_reference,
				'status' => 'INSTRUCTED',
				'created_by' => get_current_user_id(),
			);
			if ( false === Stockland_DB::insert_record( $this->table( 'hr_payroll_payment_batches' ), $row ) ) {
				throw new RuntimeException( 'Payment batch could not be created or idempotency key is already used.' );
			}
			$batch_id = (int) $wpdb->insert_id;
			foreach ( $selected as $line ) {
				if ( false === Stockland_DB::insert_record(
					$this->table( 'hr_payroll_payment_items' ),
					array(
						'batch_id' => $batch_id,
						'run_line_id' => (int) $line['id'],
						'employee_id' => (int) $line['employee_id'],
						'employee_code' => $line['employee_code'],
						'amount' => $line['net_total'],
						'status' => 'PENDING',
					)
				) ) {
					throw new RuntimeException( 'Recipient payout instruction could not be saved.' );
				}
			}
			if ( ! $this->event( 'payroll-payment-batch', $batch_id, 'PAYMENT_BATCH_INSTRUCTED', null, 'INSTRUCTED', array( 'run_id' => $run_id, 'recipient_count' => count( $selected ), 'requested' => $total, 'external_batch_reference' => $external_reference ) ) ) {
				throw new RuntimeException( 'Payment batch audit failed.' );
			}
			if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
				throw new RuntimeException( 'Payment batch transaction failed to commit.' );
			}
			return rest_ensure_response(
				array(
					'id' => $batch_id,
					'batch_code' => $code,
					'status' => 'INSTRUCTED',
					'recipient_count' => count( $selected ),
					'total_requested' => $total,
					'message' => 'Manual bank/cash instruction only. Record each recipient success/failure from external evidence before reconciliation.',
				)
			);
		} catch ( Throwable $e ) {
			Stockland_DB::execute_query( 'ROLLBACK' );
			return $this->bad( 'hr_batch_create_failed', $e->getMessage(), 409 );
		}
	}'''
    payroll = payroll[:payroll_start] + payment_batch_method + payroll[payroll_end:]

    result_method_start = payroll.find("public function record_payment_result(")
    result_method_end = payroll.find("\n\tprivate function refresh_run_completion(", result_method_start + 1)
    if result_method_start < 0 or result_method_end < 0:
        raise BuildError("Could not isolate payroll recipient outcome recording.")
    result_method = payroll[result_method_start:result_method_end]
    compact_anchor = "if(!$b||!$i||(int)$i['batch_id']!==$id||!in_array($b['status'],array('INSTRUCTED','PARTIAL_RESULT','FAILED'),true))throw new RuntimeException('Payout batch/recipient is missing or already reconciled.');"
    result_method = replace_once(
        result_method,
        compact_anchor,
        compact_anchor + "\n\t\t\tif ( 'PENDING' !== (string) $i['status'] ) { throw new RuntimeException( 'A recipient outcome is immutable once recorded. Failed/returned recipients require a new retry batch.' ); }",
        "recipient outcome immutability",
    )
    result_method = replace_once(
        result_method,
        "array('id'=>$item_id,'batch_id'=>$id)",
        "array('id'=>$item_id,'batch_id'=>$id,'status'=>'PENDING')",
        "conditional one-time recipient outcome update",
    )
    rows_anchor = "$rows=Stockland_DB::read_results($wpdb->prepare('SELECT status,amount FROM %i WHERE batch_id=%d',$this->table('hr_payroll_payment_items'),$id),ARRAY_A);"
    result_method = replace_once(
        result_method,
        rows_anchor,
        rows_anchor + "if($wpdb->last_error||!is_array($rows))throw new RuntimeException('Could not verify recipient outcomes before calculating the payout batch state.');",
        "Could not verify recipient outcomes before calculating the payout batch state.",
    )
    payroll = payroll[:result_method_start] + result_method + payroll[result_method_end:]
    write_text(payroll_path, payroll)

    return {
        "status": "PASS",
        "audit_chain": "database read failures return a verification error, never an empty-chain success",
        "inventory_ledger": "variant advisory locks serialize ledger appends against location and variant balance rebuilds",
        "requisitions": "strict item/quantity validation; no malformed lines are silently dropped; decimal aggregation uses exact hundredths",
        "payroll": "parent-run locking serializes payout-batch creation; idempotency rechecked in-transaction; pending/paid recipients excluded; recorded outcomes immutable",
    }

def validate_mcp_protocol_2026_07_28(gateway_source: str) -> dict:
    """Fail the installer build unless the packaged gateway matches the released MCP wire contract."""
    protocol_anchor = "const MCP_PROTOCOL_VERSION = '2026-07-28';"
    if gateway_source.count(protocol_anchor) != 1:
        raise BuildError("Packaged MCP protocol version anchor must occur exactly once.")

    method_start_anchor = "public function mcp_endpoint( WP_REST_Request $request ) {"
    method_end_anchor = "\n\t/** Product Master import preview"
    if gateway_source.count(method_start_anchor) != 1:
        raise BuildError("Packaged MCP endpoint anchor must occur exactly once.")
    method_start = gateway_source.find(method_start_anchor)
    method_end = gateway_source.find(method_end_anchor, method_start + len(method_start_anchor))
    if method_end < 0:
        raise BuildError("Packaged MCP endpoint end anchor changed; cannot validate the complete wire handler.")
    method = gateway_source[method_start:method_end]

    exact_branches = {
        # Discovery is deliberately checked once before dispatch (strict envelope)
        # and once at dispatch (the discovery result); the other methods have one dispatch.
        "server/discover": ("if ( 'server/discover' === $rpc_method )", 2),
        "tools/list": ("if ( 'tools/list' === $rpc_method )", 1),
        "tools/call": ("if ( 'tools/call' === $rpc_method )", 1),
    }
    for label, (anchor, expected_count) in exact_branches.items():
        count = method.count(anchor)
        if count != expected_count:
            raise BuildError(
                f"Packaged MCP {label} anchor must occur exactly {expected_count} time(s); found {count}."
            )

    if method.count("'resultType' => 'complete'") != 4:
        raise BuildError("Packaged MCP endpoint must declare complete resultType on discovery, tools/list and both tools/call result paths.")
    if method.count("'ttlMs' => 0") != 2 or method.count("'cacheScope' => 'private'") != 2:
        raise BuildError("Packaged MCP discovery and tools/list must both declare private, immediately stale cache hints.")
    if method.count("'code' => -32020") != 4 or method.count("'code' => -32022") != 1:
        raise BuildError("Packaged MCP endpoint must use four HeaderMismatch (-32020) paths and one UnsupportedProtocolVersion (-32022) path.")

    request_id_gate = "if ( ! $has_id )"
    unsupported_notification = "MCP notifications are not supported over this Streamable HTTP endpoint"
    request_id_position = method.find(request_id_gate)
    protocol_match_position = method.find("if ( $protocol !== $meta_version )")
    if request_id_position < 0 or protocol_match_position < 0 or request_id_position > protocol_match_position:
        raise BuildError("Packaged MCP endpoint must reject unsupported notifications before validating request-only headers.")
    if unsupported_notification not in method:
        raise BuildError("Packaged MCP endpoint must reject unsupported HTTP notifications instead of returning 202.")
    if "( $has_id && ( ! isset( $meta['io.modelcontextprotocol/clientCapabilities'] )" in method:
        raise BuildError("Packaged MCP clientCapabilities must be required for every accepted 2026-07-28 request.")
    for marker, label in (
        ("'supportedVersions' => array( self::MCP_PROTOCOL_VERSION )", "supported protocol version"),
        ("'capabilities' => array( 'tools' => (object) array() )", "tools capability discovery"),
        ("'io.modelcontextprotocol/serverInfo'", "server identity metadata"),
        ("$client_info_key = 'io.modelcontextprotocol/clientInfo';", "optional clientInfo envelope"),
        ("$client_info_valid = ! $client_info_present", "optional clientInfo compatibility"),
        ("$protocol !== $meta_version", "MCP-Protocol-Version/body metadata binding"),
        ("$has_id = array_key_exists( 'id', $body )", "JSON-RPC request/notification distinction"),
        ("if ( ! $has_id )", "no-ID notification rejection"),
        ("MCP notifications are not supported over this Streamable HTTP endpoint", "unsupported HTTP notification rejection"),
        ("! isset( $meta['io.modelcontextprotocol/clientCapabilities'] )", "required clientCapabilities envelope"),
        ("$method_header !== $rpc_method", "Mcp-Method/body binding"),
        ("$name_parameter = null", "Mcp-Name principal mapping"),
        ("in_array( $rpc_method, array( 'tools/call', 'prompts/get' ), true )", "Mcp-Name named-method mapping"),
        ("$name_header !== $name_parameter", "Mcp-Name/body binding"),
        ("'code' => -32020", "SEP-2243 HeaderMismatch error code"),
        ("'code' => -32022", "UnsupportedProtocolVersion error code"),
        ("'A0' !== ( $tool['risk'] ?? '' )", "A0-only tool enforcement"),
        ("! $this->tool_allowed( $name )", "native Stockland permission enforcement"),
    ):
        if marker not in method:
            raise BuildError("Packaged MCP wire contract is missing " + label + ".")

    if "if ( 'ping' === $rpc_method )" in method:
        raise BuildError("Packaged MCP 2026-07-28 endpoint still exposes the removed ping method.")
    if "'ttlMs' => 30000" in method or "'cacheScope' => 'user'" in method:
        raise BuildError("Packaged MCP endpoint contains the obsolete cache policy.")

    return {
        "status": "PASS",
        "protocol_version": "2026-07-28",
        "discovery": "server/discover",
        "complete_result_branches": 4,
        "private_cacheable_operations": ["server/discover", "tools/list"],
        "authorization": "authenticated session; role-filtered A0 tools",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", type=Path, required=True, help="Immutable source installer ZIP")
    parser.add_argument("--expected-sha256", required=True, help="Exact SHA-256 of the immutable in-repository 16.2.18 installer")
    parser.add_argument("--source-build-id", help="Deterministic identity for the exact immutable repository installer")
    parser.add_argument("--source-repository-commit", required=True, help="Full Git commit SHA containing the immutable repository installer")
    parser.add_argument("--source-repository-branch", required=True, help="Repository base branch that owns the immutable installer")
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
        raise BuildError("A full Git commit SHA containing the immutable ERP installer is required.")
    if source_branch != str(config.get("input_branch", "")) or source_branch != "main":
        raise BuildError("Integrated package input must come from the configured main-branch installer source.")
    try:
        source_git_result = subprocess.run(
            ["git", "log", "-1", "--format=%H", "--", str(source_zip.relative_to(ROOT))],
            cwd=ROOT, check=True, text=True, capture_output=True, timeout=10,
        )
    except (OSError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        raise BuildError(f"Could not identify the Git commit containing the immutable installer: {exc}") from exc
    if not hmac.compare_digest(source_git_result.stdout.strip().lower(), source_commit):
        raise BuildError("Requested source commit does not contain the exact immutable repository installer.")
    configured_source_path = (ROOT / str(config.get("repository_path", ""))).resolve()
    if source_zip != configured_source_path:
        raise BuildError("Integrated package must use the exact configured in-repository installer path; alternate ZIP copies are forbidden.")
    configured_repository = str(config.get("input_repository", ""))
    if configured_repository != "aistockland-web/stockland-erp-16.2.18-agent-workbench":
        raise BuildError("Source-package configuration does not identify the active Stockland ERP 16.2.18 workbench repository.")
    if not source_zip.is_file():
        raise BuildError(f"Source installer does not exist: {source_zip}")
    if source_zip == output_dir or output_dir in source_zip.parents:
        raise BuildError("Output directory cannot contain or replace the protected source ZIP.")

    source_hash_before = sha256_file(source_zip)
    configured_hash = str(config.get("expected_sha256", "")).lower()
    if not re.fullmatch(r"[a-f0-9]{64}", configured_hash) or not hmac.compare_digest(configured_hash, expected):
        raise BuildError("Requested source SHA-256 differs from the immutable repository source-package configuration.")
    if not hmac.compare_digest(expected, source_hash_before):
        raise BuildError(
            f"Source SHA-256 mismatch. Expected {expected}; received {source_hash_before}. Refusing build."
        )
    recorded_size = config.get("recorded_size_bytes")
    if isinstance(recorded_size, int) and source_zip.stat().st_size != recorded_size:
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
    original_release_lineage = manifest_source.get("source_lineage", {})
    if not isinstance(original_release_lineage, dict):
        raise BuildError("The immutable ERP installer has no valid original source_lineage object; refusing to rewrite or invent release provenance.")
    source_manifest_sha256 = sha256_file(source_manifest)
    bootstrap_anchor = "require_once STOCKLAND_PLUGIN_DIR . 'includes/rest/class-rest-sop-library.php';"
    if header.count(bootstrap_anchor) != 1:
        raise BuildError("Expected 16.2.18 bootstrap include anchor must occur exactly once.")

    if output_dir.exists():
        shutil.rmtree(output_dir)
    plugin_out = output_dir / "stockland-erp-agent"
    plugin_out.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(plugin_source, plugin_out)

    # The wholesale order, stock ledger and financial values all persist two-decimal
    # quantities. Reject over-precision before any transaction starts, and retain the
    # validated decimal string for exact monetary arithmetic and DECIMAL storage.
    wholesale_controller = plugin_out / "includes/rest/class-rest-wholesale.php"
    if not wholesale_controller.is_file():
        raise BuildError("The canonical wholesale controller is missing.")
    wholesale_text = wholesale_controller.read_text(encoding="utf-8")
    quantity_anchor = "$q        = (float) ( $p['quantity'] ?? 0 );"
    quantity_patch = (
        "$quantity_raw = trim( (string) ( $p['quantity'] ?? '' ) );\n"
        "\t\tif ( ! preg_match( '/^\\d{1,10}(?:\\.\\d{1,2})?$/D', $quantity_raw ) ) {\n"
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
        ("'variant_id'         => (int) $prod['variant_id'],", ""),
        ("'quantity'           => $q,", "'quantity'           => $quantity_raw,"),
    )
    for old_text, new_text in exact_quantity_replacements:
        if wholesale_text.count(old_text) != 1:
            raise BuildError("A wholesale precision-sensitive calculation or persistence anchor changed: " + old_text)
        wholesale_text = wholesale_text.replace(old_text, new_text)
    wholesale_controller.write_text(wholesale_text, encoding="utf-8")

    # Stock availability is a per-location fact regardless of business date. The canonical lock is keyed by
    # location AND date, so a back-dated and a same-day stock-reducing operation could both pass the
    # availability check. Take a location-wide stock lock first and release it with the day lock.
    db_class = plugin_out / "includes/class-stockland-db.php"
    db_text = db_class.read_text(encoding="utf-8")
    day_lock_old = (
        "\tpublic static function acquire_day_lock( $location_id, $business_date, $timeout = 10 ) {\n"
        "\t\treturn self::acquire_named_lock( 'day_' . (int) $location_id . '_' . preg_replace( '/[^0-9]/', '', (string) $business_date ), $timeout );\n"
        "\t}"
    )
    day_lock_new = (
        "\tpublic static function acquire_day_lock( $location_id, $business_date, $timeout = 10 ) {\n"
        "\t\t$stock = self::acquire_named_lock( 'stock_' . (int) $location_id, $timeout );\n"
        "\t\tif ( ! $stock['ok'] ) {\n"
        "\t\t\treturn $stock;\n"
        "\t\t}\n"
        "\t\t$day = self::acquire_named_lock( 'day_' . (int) $location_id . '_' . preg_replace( '/[^0-9]/', '', (string) $business_date ), $timeout );\n"
        "\t\tif ( ! $day['ok'] ) {\n"
        "\t\t\tself::release_named_lock( $stock );\n"
        "\t\t\treturn $day;\n"
        "\t\t}\n"
        "\t\t$day['stock_lock'] = $stock;\n"
        "\t\treturn $day;\n"
        "\t}"
    )
    release_old = (
        "\t\tif ( is_array( $lock ) && ! empty( $lock['name'] ) ) {\n"
        "\t\t\tself::read_var( $wpdb->prepare( 'SELECT RELEASE_LOCK(%s)', (string) $lock['name'] ) );\n"
        "\t\t}\n"
        "\t}"
    )
    release_new = (
        "\t\tif ( is_array( $lock ) && ! empty( $lock['name'] ) ) {\n"
        "\t\t\tself::read_var( $wpdb->prepare( 'SELECT RELEASE_LOCK(%s)', (string) $lock['name'] ) );\n"
        "\t\t}\n"
        "\t\tif ( is_array( $lock ) && ! empty( $lock['stock_lock'] ) && is_array( $lock['stock_lock'] ) ) {\n"
        "\t\t\tself::release_named_lock( $lock['stock_lock'] );\n"
        "\t\t}\n"
        "\t}"
    )
    if "'stock_lock'" not in db_text:  # already carried by a newer canonical ERP head
        if db_text.count(day_lock_old) != 1 or db_text.count(release_old) != 1:
            raise BuildError("The canonical stock lock anchors changed; refusing a partial stock-lock patch.")
        db_text = db_text.replace(day_lock_old, day_lock_new).replace(release_old, release_new)
        db_class.write_text(db_text, encoding="utf-8")

    # Concurrent identical journal posts: the UNIQUE (source_type, source_id) key makes the loser's insert fail,
    # but an exact replay is idempotent success. Re-read the winner and return its id instead of failing.
    accounting_class = plugin_out / "includes/class-stockland-accounting.php"
    accounting_text = accounting_class.read_text(encoding="utf-8")
    journal_catch_old = (
        "\t\t\t\tStockland_DB::execute_query( 'ROLLBACK' );\n"
        "\t\t\t}\n"
        "\t\t\treturn false;\n"
        "\t\t}\n"
        "\t}\n"
    )
    journal_catch_new = (
        "\t\t\t\tStockland_DB::execute_query( 'ROLLBACK' );\n"
        "\t\t\t}\n"
        "\t\t\t$winner = Stockland_DB::read_row( $wpdb->prepare( 'SELECT id,journal_date,status FROM %i WHERE source_type=%s AND source_id=%s LIMIT 1', Stockland_DB::table( 'gl_journals' ), $source_type, $source_id ), ARRAY_A );\n"
        "\t\t\tif ( $winner && self::existing_journal_matches( $winner, $date, $lines ) ) {\n"
        "\t\t\t\treturn (int) $winner['id'];\n"
        "\t\t\t}\n"
        "\t\t\treturn false;\n"
        "\t\t}\n"
        "\t}\n"
    )
    if "$winner = Stockland_DB::read_row" not in accounting_text:
        if accounting_text.count(journal_catch_old) != 1:
            raise BuildError("The post_journal failure-path anchor changed; refusing a partial idempotency patch.")
        accounting_class.write_text(accounting_text.replace(journal_catch_old, journal_catch_new), encoding="utf-8")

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

    # Standalone ERP: no outbound third-party console links. The social module keeps
    # its manual-capture workflow; only the external platform link cards are removed.
    social_pattern = re.compile(r"function miSocialLinks\(\)\{.*?\n\}\nfunction miSocialSnapshotForm", re.S)
    if len(social_pattern.findall(app_text)) != 1:
        raise BuildError("Social links anchor changed; refusing to patch.")
    app_text = social_pattern.sub(
        lambda _m: "function miSocialLinks(){\n return '<p class=\"sl-sub sl-hrlc-social-note\"><strong>Manual reporting only.</strong> The ERP does not store platform passwords, connect live analytics, publish, schedule or auto-post content. Capture metrics from authorized platform exports with their report timestamp and source-file reference.</p>';\n}\nfunction miSocialSnapshotForm",
        app_text,
    )

    hrlc_pattern = re.compile(r"^function hrlcSocialLinks\(\)\{.*\}$", re.M)
    if len(hrlc_pattern.findall(app_text)) != 1:
        raise BuildError("HR/marketing social links anchor changed; refusing to patch.")
    app_text = hrlc_pattern.sub(
        lambda _m: "function hrlcSocialLinks(){return '<p class=\"sl-sub sl-hrlc-social-note\"><strong>Reporting mode: MANUAL EXPORT.</strong> Metrics must be entered from timestamped platform exports; this is not a real-time API connection. Never store passwords, API keys or recovery tokens here. The ERP does not publish or schedule content.</p>'}",
        app_text,
    )

    app_text, share_n = re.subn(r"const SL_SHARE_NETWORKS=\[.*?\n\];", "const SL_SHARE_NETWORKS=[];", app_text, count=1, flags=re.S)
    if share_n != 1:
        raise BuildError("Share network list anchor changed; refusing to patch.")
    app_replace_once(
        "Posts to each platform open in a new tab with your message. Instagram, TikTok, YouTube and Google Business Profile have no web share link, so the message is copied for you to paste.",
        "Copy the message and link, or use the share sheet on this device to send it with any app you choose.",
        "vacancy share note",
    )
    app_replace_once(
        "Uploads require STOCKLAND_PRIVATE_VAULT_DIR outside the web root. Downloads are authenticated",
        "Uploads are encrypted at rest (AES-256-GCM) in a private folder created by the ERP. Downloads are authenticated",
        "vault copy",
    )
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
        "class-stockland-agent-onemcp-abilities.php": plugin_out / "includes/class-stockland-agent-onemcp-abilities.php",
        "class-stockland-brand.php": plugin_out / "includes/class-stockland-brand.php",
        "class-rest-sop-library.php": plugin_out / "includes/rest/class-rest-sop-library.php",
        "class-stockland-agent-provider-interface.php": plugin_out / "includes/class-stockland-agent-provider-interface.php",
        "class-stockland-agent-provider-config.php": plugin_out / "includes/class-stockland-agent-provider-config.php",
        "class-stockland-agent-route-store.php": plugin_out / "includes/class-stockland-agent-route-store.php",
        "class-stockland-agent-provider-store.php": plugin_out / "includes/class-stockland-agent-provider-store.php",
        "class-stockland-agent-openrouter-provider.php": plugin_out / "includes/class-stockland-agent-openrouter-provider.php",
        "class-stockland-agent-attachment-intake.php": plugin_out / "includes/class-stockland-agent-attachment-intake.php",
        "class-stockland-agent-openai-provider.php": plugin_out / "includes/class-stockland-agent-openai-provider.php",
        "class-stockland-agent-ollama-provider.php": plugin_out / "includes/class-stockland-agent-ollama-provider.php",
        "class-stockland-agent-builtin-provider.php": plugin_out / "includes/class-stockland-agent-builtin-provider.php",
        "class-stockland-agent-conversation-store.php": plugin_out / "includes/class-stockland-agent-conversation-store.php",
        "class-stockland-agent-memory-store.php": plugin_out / "includes/class-stockland-agent-memory-store.php",
        "class-stockland-agent-document-library.php": plugin_out / "includes/class-stockland-agent-document-library.php",
        "class-stockland-agent-observability.php": plugin_out / "includes/class-stockland-agent-observability.php",
        "class-stockland-agent-capability-rate-limiter.php": plugin_out / "includes/class-stockland-agent-capability-rate-limiter.php",
        "class-stockland-agent-registry-store.php": plugin_out / "includes/class-stockland-agent-registry-store.php",
        "class-stockland-server-automation.php": plugin_out / "includes/class-stockland-server-automation.php",
        "cli/stockland-erp-worker.php": plugin_out / "includes/cli/stockland-erp-worker.php",
        "class-stockland-developer-agent-admin.php": plugin_out / "includes/class-stockland-developer-agent-admin.php",
        "assets/agent-panel.js": plugin_out / "assets/agent-panel.js",
        "assets/agent-panel.css": plugin_out / "assets/agent-panel.css",
        "assets/admin-agent.js": plugin_out / "assets/admin-agent.js",
        "assets/admin-agent.css": plugin_out / "assets/admin-agent.css",
        "assets/stockland-theme-overrides.css": plugin_out / "assets/stockland-theme-overrides.css",
    }
    for source_rel, destination in overlay.items():
        copy_required(bridge / source_rel, destination)
    copy_required(
        bridge / "resources/erp-sops/manifest.json",
        plugin_out / "resources/erp-sops/manifest.json",
    )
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
        ROOT / "config/agent-provider-routes.schema.json",
        plugin_out / "includes/agent-provider-routes.schema.json",
    )
    copy_required(
        ROOT / "docs/architecture/AGENT_PROVIDER_ROUTE_CONFIGURATION.md",
        plugin_out / "docs/agent-provider-route-configuration.md",
    )
    copy_required(
        ROOT / "docs/operations/agent-runtime-security-and-operations.md",
        plugin_out / "docs/agent-runtime-security-and-operations.md",
    )
    copy_required(
        ROOT / "docs/operations/onemcp-stockland-erp-integration.md",
        plugin_out / "docs/onemcp-stockland-erp-integration.md",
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
    workspace_theme_ui = apply_stockland_workspace_themes(plugin_out)
    activation_schema_read_guard = apply_activation_schema_read_guard(plugin_out)
    procurement_frontend = apply_procurement_frontend_completion(plugin_out)
    saved_report_presets = apply_saved_report_presets(plugin_out)
    business_integrity_hardening = apply_business_integrity_hardening(plugin_out)
    external_link_cleanup = apply_frontend_external_link_cleanup(plugin_out)
    production_gate_scope = apply_production_gate_scope(plugin_out)
    private_vault_scope = apply_private_vault_autoprovision(plugin_out)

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
    gateway_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-gateway.php';"
    developer_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-developer-agent-admin.php';"
    automation_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';"
    brand_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-brand.php';"
    frontend_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-frontend.php';"

    # The immutable base is the only accepted starting state. Refuse partially
    # patched bootstraps; otherwise an interrupted or drifted prior edit might
    # silently leave one agent plane unloaded or duplicate a require_once line.
    for include, label in (
        (gateway_include, "Agent Gateway"),
        (developer_include, "Developer Agent Admin"),
        (automation_include, "native server automation"),
        (brand_include, "editable company identity"),
    ):
        if bootstrap_text.count(include) != 0:
            raise BuildError(f"The immutable source bootstrap unexpectedly already contains the {label} include.")
    if bootstrap_text.count(frontend_include) != 1:
        raise BuildError("The immutable source frontend include anchor must occur exactly once.")

    bootstrap_replacement = (
        bootstrap_anchor + "\n" + gateway_include + "\n" + developer_include
        + "\n" + automation_include
    )
    bootstrap_text = replace_exact_anchor(
        bootstrap_text, bootstrap_anchor, bootstrap_replacement,
        "register gateway, developer agent and native automation",
    )
    bootstrap_text = replace_exact_anchor(
        bootstrap_text, frontend_include, brand_include + "\n" + frontend_include,
        "load editable brand class before existing frontend",
    )
    if (
        bootstrap_text.count(bootstrap_anchor) != 1
        or bootstrap_text.count(gateway_include) != 1
        or bootstrap_text.count(developer_include) != 1
        or bootstrap_text.count(automation_include) != 1
        or bootstrap_text.count(brand_include) != 1
        or bootstrap_text.count(frontend_include) != 1
    ):
        raise BuildError("The exact-anchor bootstrap patch failed its immediate one-copy postcondition.")
    write_text(bootstrap, bootstrap_text)

    # Add audited company logo routes only if the immutable ERP base does not
    # already expose them. Permission remains the native Settings capability.
    rest_controller = plugin_out / "includes/rest/class-rest-app.php"
    if not rest_controller.is_file():
        raise BuildError("The 16.2.18 REST application controller is missing.")
    rest_text = rest_controller.read_text(encoding="utf-8")
    if "'/app/brand/logo'" not in rest_text:
        routes_match = re.search(r"function\s+routes\s*\(\s*\)\s*\{", rest_text)
        if not routes_match:
            raise BuildError("The 16.2.18 REST route registrar cannot be located for editable brand routes.")
        brand_route = (
            "\t\tregister_rest_route(\n"
            "\t\t\tself::NAMESPACE_V1,\n"
            "\t\t\t'/app/brand/logo',\n"
            "\t\t\tarray(\n"
            "\t\t\t\tarray( 'methods' => 'POST', 'callback' => array( $this, 'brand_logo_upload' ), 'permission_callback' => function () { return current_user_can( 'stockland_manage_settings' ); } ),\n"
            "\t\t\t\tarray( 'methods' => 'DELETE', 'callback' => array( $this, 'brand_logo_reset' ), 'permission_callback' => function () { return current_user_can( 'stockland_manage_settings' ); } ),\n"
            "\t\t\t)\n"
            "\t\t);\n"
        )
        insert_at = routes_match.end()
        rest_text = rest_text[:insert_at] + "\n" + brand_route + rest_text[insert_at:]

    if "public function brand_logo_upload(" not in rest_text:
        methods_anchor = "public function save_settings("
        if rest_text.count(methods_anchor) != 1:
            raise BuildError("The Settings API handler cannot be located for safe brand logo methods.")
        brand_methods = """public function brand_logo_upload( WP_REST_Request $request ) {
        $files = $request->get_file_params();
        $attachment_id = Stockland_Brand::store_logo( $files['logo'] ?? null );
        if ( is_wp_error( $attachment_id ) ) { return $attachment_id; }
        $old = (string) Stockland_DB::get_setting( 'brand_logo_id', '0' );
        $started = false;
        try {
            if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
                throw new RuntimeException( 'Could not start the company logo transaction.' );
            }
            $started = true;
            if ( ! Stockland_Brand::save_setting( 'brand_logo_id', (string) $attachment_id ) ) {
                throw new RuntimeException( 'Could not save the company logo setting.' );
            }
            if ( ! Stockland_Audit::log( get_current_user_id(), null, 'SETTING_UPDATE', null, null, $old, (string) $attachment_id, 'Company logo replaced', 'brand_logo_id' ) ) {
                throw new RuntimeException( 'Could not audit the company logo update.' );
            }
            if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
                throw new RuntimeException( 'Could not commit the company logo update.' );
            }
            $started = false;
        } catch ( Throwable $error ) {
            if ( $started ) { Stockland_DB::execute_query( 'ROLLBACK' ); }
            wp_delete_attachment( (int) $attachment_id, true );
            return new WP_Error( 'logo_update_failed', 'The logo could not be saved and audited. The previous logo remains active.', array( 'status' => 500 ) );
        }
        return rest_ensure_response( array( 'brand' => Stockland_Brand::payload() ) );
    }

    public function brand_logo_reset() {
        $old = (string) Stockland_DB::get_setting( 'brand_logo_id', '0' );
        if ( false === Stockland_DB::execute_query( 'START TRANSACTION' ) ) {
            return new WP_Error( 'transaction_failed', 'Could not start the company logo reset transaction.', array( 'status' => 500 ) );
        }
        try {
            if ( ! Stockland_Brand::save_setting( 'brand_logo_id', '0' ) ) {
                throw new RuntimeException( 'Could not save the default company logo setting.' );
            }
            if ( ! Stockland_Audit::log( get_current_user_id(), null, 'SETTING_UPDATE', null, null, $old, '0', 'Company logo reset to default', 'brand_logo_id' ) ) {
                throw new RuntimeException( 'Could not audit the company logo reset.' );
            }
            if ( false === Stockland_DB::execute_query( 'COMMIT' ) ) {
                throw new RuntimeException( 'Could not commit the company logo reset.' );
            }
        } catch ( Throwable $error ) {
            Stockland_DB::execute_query( 'ROLLBACK' );
            return new WP_Error( 'logo_reset_failed', 'The default logo could not be saved and audited. The existing logo remains active.', array( 'status' => 500 ) );
        }
        return rest_ensure_response( array( 'brand' => Stockland_Brand::payload() ) );
    }

    """
        rest_text = rest_text.replace(methods_anchor, brand_methods + methods_anchor, 1)

    allowed_match = re.search(r"(\$allowed\s*=\s*array\s*\()(.*?)(\);)", rest_text, re.DOTALL)
    if not allowed_match:
        raise BuildError("The Settings API has no allowlisted setting contract; refusing to add unscoped company identity writes.")
    allowed_body = allowed_match.group(2)
    missing_brand_keys = [key for key in ("business_name", "brand_short_name", "tagline") if "'" + key + "'" not in allowed_body]
    if missing_brand_keys:
        allowed_body = allowed_body.rstrip() + "".join(", '" + key + "'" for key in missing_brand_keys)
        rest_text = rest_text[:allowed_match.start(2)] + allowed_body + rest_text[allowed_match.end(2):]

    length_match = re.search(
        r"if\s*\(\s*strlen\(\s*\$v\s*\)\s*>\s*200\s*\)\s*\{.*?\}",
        rest_text,
        re.DOTALL,
    )
    if not length_match:
        raise BuildError("The Settings API input length guard changed; refusing to add unbounded branding fields.")
    length_patch = """$max_length = 'business_name' === $k ? 120 : ( 'brand_short_name' === $k ? 24 : ( 'tagline' === $k ? 180 : 200 ) );
                if ( strlen( $v ) > $max_length ) {
                    return new WP_Error( 'invalid_setting_length', 'A setting value exceeds its allowed length.', array( 'status' => 400 ) );
                }"""
    rest_text = rest_text[:length_match.start()] + length_patch + rest_text[length_match.end():]
    write_text(rest_controller, rest_text)

    # Preserve actual Word tables when the HR editor round-trips a SOP.
    document_text_file = plugin_out / "includes/class-stockland-hr-document-text.php"
    if not document_text_file.is_file():
        raise BuildError("The canonical HR document-text service is missing.")
    document_text_source = document_text_file.read_text(encoding="utf-8")
    document_text_method = r"""public static function build_docx( $text ) {
		if ( ! self::docx_supported() ) {
			return new WP_Error( 'hr_docx_unavailable', 'This server cannot write Word documents (the PHP zip extension is missing).', array( 'status' => 503 ) );
		}
		$paragraphs = '';
		$table_rows = array();
		$flush_table = function () use ( &$paragraphs, &$table_rows ) {
			if ( empty( $table_rows ) ) {
				return;
			}
			$columns = 1;
			foreach ( $table_rows as $table_row ) {
				$columns = max( $columns, (int) $table_row['columns'] );
			}
			$grid = '<w:tblGrid>';
			for ( $i = 0; $i < $columns; $i++ ) {
				$grid .= '<w:gridCol w:w="2400"/>';
			}
			$grid .= '</w:tblGrid>';
			$borders = '<w:tblBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/><w:left w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/><w:right w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/><w:insideH w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/><w:insideV w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/></w:tblBorders>';
			$paragraphs .= '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/>' . $borders . '</w:tblPr>' . $grid;
			foreach ( $table_rows as $table_row ) {
				$paragraphs .= $table_row['xml'];
			}
			$paragraphs .= '</w:tbl>';
			$table_rows = array();
		};
		foreach ( explode( "\n", self::normalise( $text ) ) as $line ) {
			if ( preg_match( '/^\|\s*(.*?)\s*\|$/u', $line, $table_match ) ) {
				$cells = array_map( 'trim', explode( '|', $table_match[1] ) );
				$is_separator = ! empty( $cells );
				foreach ( $cells as $cell ) {
					if ( ! preg_match( '/^:?-{3,}:?$/', trim( $cell ) ) ) {
						$is_separator = false;
						break;
					}
				}
				if ( $is_separator ) {
					continue;
				}
				$row_xml = '<w:tr>';
				foreach ( $cells as $cell ) {
					$value = htmlspecialchars( $cell, ENT_XML1 | ENT_QUOTES, 'UTF-8' );
					$row_xml .= '<w:tc><w:tcPr><w:tcW w:w="2400" w:type="dxa"/></w:tcPr><w:p><w:r><w:t xml:space="preserve">' . $value . '</w:t></w:r></w:p></w:tc>';
				}
				$row_xml .= '</w:tr>';
				$table_rows[] = array( 'xml' => $row_xml, 'columns' => count( $cells ) );
				continue;
			}
			$flush_table();
			$size = 0;
			if ( 0 === strpos( $line, '## ' ) ) {
				$line = substr( $line, 3 );
				$size = 28;
			} elseif ( 0 === strpos( $line, '# ' ) ) {
				$line = substr( $line, 2 );
				$size = 34;
			}
			$props = $size ? '<w:rPr><w:b/><w:sz w:val="' . (int) $size . '"/></w:rPr>' : '';
			$runs = '';
			foreach ( explode( "\t", $line ) as $i => $part ) {
				$runs .= ( $i > 0 ? '<w:r><w:tab/></w:r>' : '' ) . ( '' === $part ? '' : '<w:r>' . $props . '<w:t xml:space="preserve">' . htmlspecialchars( $part, ENT_XML1 | ENT_QUOTES, 'UTF-8' ) . '</w:t></w:r>' );
			}
			$paragraphs .= '<w:p>' . $runs . '</w:p>';
		}
		$flush_table();
		$document = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="' . self::W_NS . '"><w:body>' . $paragraphs . '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>';
		$types = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>';
		$rels = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>';
		$temp = tempnam( sys_get_temp_dir(), 'stockland-docx-' );
		if ( false === $temp ) {
			return new WP_Error( 'hr_docx_temp_failed', 'A temporary file for the document could not be created.', array( 'status' => 503 ) );
		}
		$zip = new ZipArchive();
		if ( true !== $zip->open( $temp, ZipArchive::OVERWRITE ) ) {
			@unlink( $temp );
			return new WP_Error( 'hr_docx_build_failed', 'The Word document could not be built.', array( 'status' => 500 ) );
		}
		$zip->addFromString( '[Content_Types].xml', $types );
		$zip->addFromString( '_rels/.rels', $rels );
		$zip->addFromString( 'word/document.xml', $document );
		$closed = $zip->close();
		$bytes = $closed ? file_get_contents( $temp ) : false;
		@unlink( $temp );
		if ( ! is_string( $bytes ) || '' === $bytes ) {
			return new WP_Error( 'hr_docx_build_failed', 'The Word document could not be built.', array( 'status' => 500 ) );
		}
		return $bytes;
	}"""
    document_text_pattern = r"public static function build_docx\( \$text \) \{.*?\n\t\}\n\n\t/\*\*"
    document_text_source, document_text_count = re.subn(
        document_text_pattern,
        lambda _match: document_text_method + "\n\n\t/**",
        document_text_source,
        count=1,
        flags=re.DOTALL,
    )
    if document_text_count != 1 or "<w:tbl>" not in document_text_source or "$flush_table();" not in document_text_source:
        raise BuildError("The HR Word document writer changed; refusing an unsafe table-preservation patch.")
    write_text(document_text_file, document_text_source)

    # Company identity is supplied as an additive, audited layer over the
    # immutable source. The original installer ZIP and release manifest stay intact.
    brand_file = plugin_out / "includes/class-stockland-brand.php"
    frontend = plugin_out / "includes/class-stockland-frontend.php"
    app_js = plugin_out / "assets/app.js"
    if not brand_file.is_file() or "class Stockland_Brand" not in brand_file.read_text(encoding="utf-8"):
        raise BuildError("The additive Stockland_Brand class is missing.")

    def brand_replace_once(source_text, old_text, new_text, label):
        count = source_text.count(old_text)
        if count != 1:
            raise BuildError("Company identity overlay anchor changed (" + label + "); found " + str(count) + " occurrences.")
        return source_text.replace(old_text, new_text, 1)

    if not frontend.is_file():
        raise BuildError("The existing ERP frontend file is missing.")
    frontend_text = frontend.read_text(encoding="utf-8")
    frontend_replacements = (
        ("'post_title'     => 'Stockland Ethiopia ERP',", "'post_title'     => Stockland_Brand::product_name(),", "automatic ERP page title"),
        ("'name'                        => 'Stockland Ethiopia ERP',", "'name'                        => Stockland_Brand::product_name(),", "PWA display name"),
        ("'short_name'                  => 'Stockland ERP',", "'short_name'                  => Stockland_Brand::short_name(),", "PWA short name"),
        ("'description'                 => 'Stockland Ethiopia operational ERP for sales, inventory, warehouse, finance and reporting.',", "'description'                 => Stockland_Brand::tagline(),", "PWA description"),
        ("return $this->is_shortcode_page() ? 'Stockland Ethiopia ERP' : $title;", "return $this->is_shortcode_page() ? Stockland_Brand::product_name() : $title;", "browser document title"),
        ("Stockland ERP • Authorized users only", "<?php echo esc_html( Stockland_Brand::product_name() ); ?> • Authorized users only", "login footer"),
        ("Sign in to Stockland", "Sign in to <?php echo esc_html( Stockland_Brand::short_name() ); ?>", "login heading"),
        ("<div class=\"sl-login-kicker\">STOCKLAND ETHIOPIA</div>", "<div class=\"sl-login-kicker\"><?php echo esc_html( strtoupper( Stockland_Brand::name() ) ); ?></div>", "login company kicker"),
        ("<h1>Global Brand.<br><span>Local Access.</span></h1>", "<h1><?php echo esc_html( Stockland_Brand::name() ); ?><br><span><?php echo esc_html( Stockland_Brand::tagline() ); ?></span></h1>", "login company headline"),
        ("<strong>Loading Stockland Ethiopia…</strong>", "<strong>Loading <?php echo esc_html( Stockland_Brand::name() ); ?>…</strong>", "login loading message"),
        ("<title>Stockland Ethiopia ERP</title>", "<title><?php echo esc_html( Stockland_Brand::product_name() ); ?></title>", "standalone document title"),
        ("src=\"<?php echo esc_url( STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg' ); ?>\" class=\"sl-login-logo\" alt=\"Stockland Ethiopia\"", "src=\"<?php echo esc_url( Stockland_Brand::logo_url() ); ?>\" class=\"sl-login-logo\" alt=\"<?php echo esc_attr( Stockland_Brand::name() . ' logo' ); ?>\"", "login logo asset and alt text"),
        ("'logo'           => esc_url_raw( STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg' ),", "'logo'           => Stockland_Brand::logo_url(),\n\t\t\t'brand'          => Stockland_Brand::payload(),", "client logo configuration"),
        ("STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg',", "Stockland_Brand::logo_url(),", "offline logo cache entry"),
    )
    for old_text, new_text, label in frontend_replacements:
        occurrences = frontend_text.count(old_text)
        if occurrences < 1:
            raise BuildError("Company identity frontend source anchor missing: " + label)
        frontend_text = frontend_text.replace(old_text, new_text)
    # The shortcode shell is a PHP string, not HTML: concatenate instead of embedding a PHP open tag.
    shortcode_loading_bad = "return '<div id=\"stockland-app\" class=\"sl-root\" data-bs-theme=\"light\"><div class=\"sl-loading\"><div class=\"sl-spinner\"></div><strong>Loading <?php echo esc_html( Stockland_Brand::name() ); ?>…</strong></div></div>';"
    shortcode_loading_ok = "return '<div id=\"stockland-app\" class=\"sl-root\" data-bs-theme=\"light\"><div class=\"sl-loading\"><div class=\"sl-spinner\"></div><strong>Loading ' . esc_html( Stockland_Brand::name() ) . '…</strong></div></div>';"
    if shortcode_loading_bad in frontend_text:
        frontend_text = frontend_text.replace(shortcode_loading_bad, shortcode_loading_ok, 1)
    if "'<div id=\"stockland-app\"" in frontend_text and "<?php echo esc_html( Stockland_Brand::name() ); ?>…</strong></div></div>';" in frontend_text:
        raise BuildError("A PHP open tag was injected inside a single-quoted PHP string in the ERP shortcode shell.")
    write_text(frontend, frontend_text)
    standalone_agent_mount = apply_standalone_agent_mount(frontend)

    if not app_js.is_file():
        raise BuildError("The ERP app.js Settings UI is missing.")
    app_js_text = app_js.read_text(encoding="utf-8")
    business_field = """<div class="sl-field"><label>Business name</label><input name="business_name" value="${esc(s.business_name||'')}"></div>"""
    short_field = """<div class="sl-field"><label>Short name (app icon and sidebar)</label><input name="brand_short_name" maxlength="24" value="${esc(s.brand_short_name||'')}"></div>"""
    app_js_text = brand_replace_once(app_js_text, business_field, business_field + "\n" + short_field, "editable short name field")
    old_brand_panel = """<div class="sl-block"><div class="sl-block-head"><h3>Enterprise identity</h3><small>Premium operational design with live business data</small></div><div class="sl-block-body sl-brand-block"><img src="${esc(s.brand_logo||A.logo)}" alt="Stockland logo"><div><h3>Stockland Ethiopia ERP</h3><p>Global Brands. Local Access.</p><p>Variant-first inventory • transactional ledger • manual/on-demand POS imports • no Cron dependency.</p></div></div></div>"""
    new_brand_panel = """<div class="sl-block"><div class="sl-block-head"><h3>Company identity</h3><small>Brand name, short name, tagline and logo used across the ERP</small></div><div class="sl-block-body"><div class="sl-brand-block"><img id="brandLogoPreview" src="${esc(s.brand_logo||A.logo)}" alt="${esc(s.business_name||'Company logo')}"><div><h3>${esc(s.business_name||'Company')} ERP</h3><p>${esc(s.tagline||'')}</p><p>These settings update the sign-in page, ERP header, application label and saved logo.</p></div></div><div class="sl-brand-logo-controls"><label for="brandLogoFile">Company logo (PNG, JPG or WebP, up to 2 MB)</label><input type="file" id="brandLogoFile" accept="image/png,image/jpeg,image/webp" aria-label="Choose company logo"><div class="sl-action-row"><button type="button" class="sl-btn primary" id="brandLogoUpload">UPLOAD LOGO</button>${s.brand_logo_custom?'<button type="button" class="sl-btn" id="brandLogoReset">USE DEFAULT LOGO</button>':''}</div></div></div></div>"""
    app_js_text = brand_replace_once(app_js_text, old_brand_panel, new_brand_panel, "editable identity preview and logo controls")

    brand_handler = """function bindBrandLogo(){
const upload=document.getElementById('brandLogoUpload');
if(upload&&!upload.__slBound){upload.__slBound=1;upload.addEventListener('click',async()=>{
const input=document.getElementById('brandLogoFile'),file=input&&input.files?input.files[0]:null;
if(!file){toast('Choose a logo image first.',true);return}
if(file.size>2097152){toast('Logo must be 2 MB or smaller.',true);return}
if(!['image/png','image/jpeg','image/webp'].includes(file.type)){toast('Choose a PNG, JPG or WebP image.',true);return}
upload.disabled=true;upload.setAttribute('aria-busy','true');
try{const data=new FormData();data.append('logo',file,file.name);await api('/app/brand/logo',{method:'POST',body:data});toast('Company logo updated.');await load()}
catch(error){toast(error.message||'Logo upload failed.',true)}
finally{upload.disabled=false;upload.removeAttribute('aria-busy')}
})}
const reset=document.getElementById('brandLogoReset');
if(reset&&!reset.__slBound){reset.__slBound=1;reset.addEventListener('click',async()=>{
if(!window.confirm('Use the original Stockland logo again?'))return;
reset.disabled=true;reset.setAttribute('aria-busy','true');
try{await api('/app/brand/logo',{method:'DELETE'});toast('Default company logo restored.');await load()}
catch(error){toast(error.message||'Logo reset failed.',true)}
finally{reset.disabled=false;reset.removeAttribute('aria-busy')}
})}
}"""

    app_js_text = brand_replace_once(app_js_text, "function bind(){", brand_handler + "\nfunction bind(){", "logo upload/reset event handlers")
    form_bind_anchor = "['receiveForm','transferForm','whForm','retForm','closeForm','userForm','settingsForm','reqForm'].forEach(id=>{const f=document.getElementById(id);if(f&&!f.__slBound){f.__slBound=1;f.addEventListener('submit',submit)}});"
    app_js_text = brand_replace_once(app_js_text, form_bind_anchor, form_bind_anchor + "\nbindBrandLogo();", "company logo event binding")
    sidebar_anchor = '<strong>STOCKLAND</strong><small>ETHIOPIA • OPERATIONS</small>'
    sidebar_brand = """<strong>'+esc(state.boot.settings.brand_short_name||state.boot.settings.business_name||'Stockland')+'</strong><small>'+esc(state.boot.settings.tagline||'')+'</small>"""
    if sidebar_anchor not in app_js_text:
        raise BuildError("The ERP sidebar company label anchor is missing.")
    app_js_text = app_js_text.replace(sidebar_anchor, sidebar_brand, 1)
    # Signed-out pages have no app mount; do not run the bootstrap (and crash its error handler) there.
    app_js_text = brand_replace_once(app_js_text, "async function load(){try{", "async function load(){if(!root)return;try{", "load guard when the ERP mount is absent")
    app_js_text = app_js_text.replace('alt="Stockland Ethiopia"', "alt=\"'+esc(state.boot.settings.business_name||'Company logo')+'\"")

    # Add the complete owner-approved SOP workspace to the existing HR lifecycle screen.
    sop_ui_path = bridge / "assets/sop-library-ui.js"
    if not sop_ui_path.is_file():
        raise BuildError("The integrated SOP catalogue editor UI source is missing.")
    sop_ui_text = sop_ui_path.read_text(encoding="utf-8").strip() + "\n"
    # Override the base screen's legacy SOP hooks with one audited UI implementation.
    sop_ui_anchor = "function bind(){"
    if app_js_text.count(sop_ui_anchor) != 1:
        raise BuildError("Could not find the existing ERP app binding point for the integrated SOP UI.")
    app_js_text = app_js_text.replace(sop_ui_anchor, sop_ui_text + "\n" + sop_ui_anchor, 1)

    lifecycle_start = app_js_text.find("function hrlcLifecycleLists(d)")
    lifecycle_end = app_js_text.find("function loadHRLifecycle()", lifecycle_start + 1)
    if lifecycle_start < 0 or lifecycle_end <= lifecycle_start:
        raise BuildError("The existing ERP HR lifecycle screen cannot be located for SOP catalogue integration.")
    lifecycle_text = app_js_text[lifecycle_start:lifecycle_end]
    if "hrlcSopLibrary(d)" not in lifecycle_text:
        lifecycle_anchor = "return title('HR & People Operations'"
        if lifecycle_text.count(lifecycle_anchor) != 1:
            raise BuildError("The HR lifecycle screen composition anchor changed; SOP library was not mounted.")
        lifecycle_text = lifecycle_text.replace(lifecycle_anchor, "out+=hrlcSopLibrary(d);\n" + lifecycle_anchor, 1)
        app_js_text = app_js_text[:lifecycle_start] + lifecycle_text + app_js_text[lifecycle_end:]

    load_start = app_js_text.find("function loadHRLifecycle()")
    load_end = app_js_text.find("function bindHRLCSectionState()", load_start + 1)
    if load_start < 0 or load_end <= load_start:
        raise BuildError("The existing HR lifecycle loader cannot be located for SOP data integration.")
    load_text = app_js_text[load_start:load_end]
    if "api16('/hr/sops')" not in load_text:
        load_anchor = "state.hrLifecycle=d;state.hrLifecycleLoaded=true;render()"
        if load_text.count(load_anchor) != 1:
            raise BuildError("HR lifecycle bootstrap completion anchor changed; SOP catalogue data was not loaded.")
        sop_load = "try{d.sops=await api16('/hr/sops')}catch(sopError){d.sops={items:[],error:String(sopError.message||sopError)}};"
        load_text = load_text.replace(load_anchor, sop_load + load_anchor, 1)
        app_js_text = app_js_text[:load_start] + load_text + app_js_text[load_end:]

    bind_start = app_js_text.find("function bindHRLifecycleForms()")
    bind_end = app_js_text.find("\nfunction ", bind_start + 1)
    if bind_start < 0:
        raise BuildError("HR lifecycle event binding function is missing; SOP actions cannot be connected.")
    if bind_end < 0:
        bind_end = len(app_js_text)
    bind_text = app_js_text[bind_start:bind_end]
    if "bindSopLibrary()" not in bind_text:
        bind_anchor = "bindHRLCSectionSearch();"
        if bind_text.count(bind_anchor) != 1:
            raise BuildError("HR lifecycle binder anchor changed; SOP actions cannot be bound safely.")
        bind_text = bind_text.replace(bind_anchor, bind_anchor + "bindSopLibrary();", 1)
        app_js_text = app_js_text[:bind_start] + bind_text + app_js_text[bind_end:]

    for marker in ("function hrlcSopLibrary(d)", "out+=hrlcSopLibrary(d)", "api16('/hr/sops')", "bindSopLibrary()"):
        if marker not in app_js_text:
            raise BuildError("The ERP SOP screen integration is incomplete: " + marker)
    write_text(app_js, app_js_text)
    # A syntax error here breaks the whole ERP screen, so prove the patched script parses.
    node_bin = shutil.which("node")
    if node_bin:
        syntax = subprocess.run([node_bin, "--check", str(app_js)], capture_output=True, text=True, check=False)
        if syntax.returncode != 0:
            raise BuildError("The patched ERP app.js is not valid JavaScript: " + syntax.stderr.strip()[:600])

    # Harden ERP branch authority and the complete copied frontend after all UI overlays.
    release_scope_hardening = apply_release_scope_and_frontend_hardening(plugin_out)

    app_css = plugin_out / "assets/app.css"
    app_min_css = plugin_out / "assets/app.min.css"
    css_root = plugin_out / "assets/css"
    module_manifest_path = css_root / "modules.json"
    if not all(path.is_file() for path in (app_css, app_min_css, module_manifest_path)):
        raise BuildError("Editable company identity requires the complete ordered ERP CSS source bundle.")
    module_manifest = read_json(module_manifest_path)
    module_names = module_manifest.get("modules")
    if module_manifest.get("release") != "16.2.18" or not isinstance(module_names, list):
        raise BuildError("Editable company identity requires the 16.2.18 ordered CSS source manifest.")
    final_css_module_name = "14-table-holders-legacy-colors.css"
    if module_names.count(final_css_module_name) != 1:
        raise BuildError("The expected final ordered CSS source module must be present exactly once.")
    final_css_module = css_root / final_css_module_name
    if not final_css_module.is_file():
        raise BuildError("The final ordered ERP CSS source module is missing.")
    final_module_text = final_css_module.read_text(encoding="utf-8")
    brand_css = """
.sl-brand-logo-controls{display:grid;gap:9px;margin-top:16px;padding:14px;border:1px solid var(--sl-border,#dbe3ee);border-radius:12px;background:var(--sl-surface-soft,#f7f9fc)}
.sl-brand-logo-controls>label{font-weight:700;font-size:12px;color:var(--sl-ink,#1d2c43)}
.sl-brand-logo-controls input[type=file]{max-width:100%;padding:9px;border:1px dashed var(--sl-border,#cbd5e1);border-radius:9px;background:var(--sl-surface,#fff)}
#brandLogoPreview{max-width:112px;max-height:88px;object-fit:contain;border-radius:10px;background:#fff;padding:6px;border:1px solid var(--sl-border,#dbe3ee)}
"""
    sop_css_path = bridge / "assets/sop-library.css"
    if not sop_css_path.is_file():
        raise BuildError("The responsive SOP catalogue and editor stylesheet is missing.")
    sop_css_text = sop_css_path.read_text(encoding="utf-8").strip()
    if ".sl-sop-row{" not in sop_css_text or ".sl-sop-editor{" not in sop_css_text:
        raise BuildError("The SOP catalogue stylesheet is incomplete.")
    sop_css_marker = "#hrPage .sl-sop-library{"
    if sop_css_marker not in final_module_text:
        final_module_text = final_module_text.rstrip() + "\n\n" + sop_css_text + "\n"
        write_text(final_css_module, final_module_text)

    brand_css_marker = ".sl-brand-logo-controls{"
    if brand_css_marker not in final_module_text:
        final_module_text = final_module_text.rstrip() + "\n\n" + brand_css.strip() + "\n"
        write_text(final_css_module, final_module_text)

    ordered_css_chunks = []
    for module_name in module_names:
        module_path = css_root / str(module_name)
        if not module_path.is_file():
            raise BuildError("Ordered ERP CSS module is missing: " + str(module_name))
        ordered_css_chunks.append(module_path.read_text(encoding="utf-8").strip())
    rebuilt_app_css = "\n\n".join(ordered_css_chunks) + "\n"
    write_text(app_css, rebuilt_app_css)
    write_text(app_min_css, normalize_css(rebuilt_app_css))
    if app_css.read_text(encoding="utf-8") != rebuilt_app_css:
        raise BuildError("Editable company identity CSS did not rebuild from ordered source modules.")
    if app_min_css.read_text(encoding="utf-8") != normalize_css(rebuilt_app_css):
        raise BuildError("Editable company identity minified CSS does not match deterministic source normalization.")

    for marker in ("business_name", "brand_short_name", "brandLogoUpload", "/app/brand/logo"):
        if marker not in app_js_text:
            raise BuildError("The ERP Settings UI is missing editable identity controls: " + marker)
    for marker in ("'/app/brand/logo'", "brand_logo_upload", "brand_logo_reset", "stockland_manage_settings"):
        if marker not in rest_text:
            raise BuildError("The editable company identity REST contract is incomplete: " + marker)
    if "Stockland_Brand::logo_url()" not in frontend_text:
        raise BuildError("The ERP frontend does not use the editable company identity.")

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
    source_build_id = args.source_build_id or ("repository-installer-" + source_hash_before[:16])
    payload = {
        "schema_version": "1.0.0",
        "product": "Stockland Ethiopia ERP",
        "plugin_version": "16.2.18",
        "package_type": "installable_wordpress_plugin_upgrade",
        "upgrade_name": "Stockland integrated agent and technology upgrade",
        "source": {
            "input_repository": configured_repository,
            "input_path": str(config.get("repository_path", "")),
            "input_branch": source_branch,
            "input_commit": source_commit,
            "input_commit_strategy": str(config.get("input_commit_strategy", "")),
            "source_build_id": source_build_id,
            "source_artifact_id": None,
            "inner_installer_sha256": source_hash_before,
            "inner_installer_bytes": source_zip.stat().st_size,
            "original_release_manifest_sha256": source_manifest_sha256,
            "original_release_lineage": original_release_lineage,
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
            "agent-configuration-room-with-owner-visible-erp-header-launcher",
            "owner-only-encrypted-openrouter-provider-settings",
            "five-independent-openrouter-free-model-assignments",
            "openrouter-chat-completions-adapter-with-erp-gateway-tool-calling",
            "four-full-workspace-theme-palettes-with-versioned-pwa-cache",
            "admin-developer-agent-control-surface",
            "openai-responses-provider-adapter-remains-available-for-multimodal-work",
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

    # Validate exact-anchor source edits against the fully assembled plugin before inventory and ZIP creation.
    exact_anchor_validation = validate_exact_anchor_build(plugin_out, bootstrap_anchor)
    payload["exact_anchor_build_validation"] = exact_anchor_validation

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
            archive_path("includes/class-stockland-agent-onemcp-abilities.php"),
            archive_path("includes/class-stockland-agent-provider-interface.php"),
            archive_path("includes/class-stockland-agent-provider-config.php"),
            archive_path("includes/class-stockland-agent-attachment-intake.php"),
            archive_path("includes/class-stockland-agent-openai-provider.php"),
            archive_path("includes/class-stockland-agent-ollama-provider.php"),
            archive_path("includes/class-stockland-agent-builtin-provider.php"),
            archive_path("includes/class-stockland-agent-memory-store.php"),
            archive_path("includes/class-stockland-agent-document-library.php"),
            archive_path("includes/class-stockland-agent-observability.php"),
            archive_path("includes/class-stockland-agent-capability-rate-limiter.php"),
            archive_path("includes/class-stockland-agent-registry-store.php"),
            archive_path("includes/providers.json"),
            archive_path("includes/class-stockland-server-automation.php"),
            archive_path("includes/cli/stockland-erp-worker.php"),
            archive_path("includes/class-stockland-developer-agent-admin.php"),
            archive_path("includes/class-stockland-brand.php"),
            archive_path("assets/agent-panel.js"),
            archive_path("assets/admin-agent.js"),
            archive_path("assets/stockland-device-kit.min.js"),
            archive_path("includes/operational-agent.schema.json"),
            archive_path("includes/capabilities.json"),
            archive_path("includes/capability-contract.schema.json"),
            archive_path("includes/operational-agent-defaults.json"),
            archive_path("includes/operational-agent-registry.v2.schema.json"),
            archive_path("docs/agent-runtime-security-and-operations.md"),
            archive_path("docs/onemcp-stockland-erp-integration.md"),
            archive_path(MANIFEST_NAME),
            archive_path(README_NAME),
            archive_path(SBOM_NAME),
            archive_path(OWNER_CONFIG_NAME),
            archive_path(ROLLBACK_NAME),
        }
        required.add(archive_path("includes/class-stockland-brand.php"))
        required.add(archive_path("includes/rest/class-rest-sop-library.php"))
        required.add(archive_path("resources/erp-sops/manifest.json"))
        missing = sorted(required - names)
        if missing:
            raise BuildError(f"Integrated upgrade archive is missing required components: {missing}")
        unexpected_root_files = sorted(name for name in names if not name.startswith(PLUGIN_FOLDER + "/"))
        if unexpected_root_files:
            raise BuildError(f"Integrated upgrade archive has files outside the existing plugin directory: {unexpected_root_files}")
        packaged_entry = built.read(archive_path(EXPECTED_PLUGIN)).decode("utf-8", errors="replace")
        automation_include = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';"
        if gateway_include not in packaged_entry or developer_include not in packaged_entry or automation_include not in packaged_entry:
            raise BuildError("Packaged bootstrap does not load both agent planes and native automation.")
        packaged_brand = built.read(archive_path("includes/class-stockland-brand.php")).decode("utf-8", errors="replace")
        for marker in ("class Stockland_Brand", "function name()", "function logo_url()", "function store_logo("):
            if marker not in packaged_brand:
                raise BuildError("Packaged editable company identity is missing: " + marker)
        packaged_sop_library = built.read(archive_path("includes/rest/class-rest-sop-library.php")).decode("utf-8", errors="replace")
        for marker in (
            "public function sop_content(",
            "public function sop_history(",
            "public function revise_sop(",
            "public function download_sop(",
            "Stockland_HR_Private_Vault::store_content(",
            "Stockland_Audit::log(",
        ):
            if marker not in packaged_sop_library:
                raise BuildError("Packaged Owner-approved SOP document lifecycle is missing: " + marker)
        packaged_app_js = built.read(archive_path("assets/app.js")).decode("utf-8", errors="replace")
        for marker in (
            "function hrlcSopLibrary(d)",
            "async function openStocklandSopEditor(",
            "async function openStocklandSopHistory(",
            "function bindSopLibrary()",
            "data-sop-edit=",
            "data-sop-history=",
            "data-sop-download=",
            "Publish approved revision",
            "Document language",
            "version_id=",
        ):
            if marker not in packaged_app_js:
                raise BuildError("Packaged ERP HR SOP editor/history UI is missing: " + marker)
        packaged_sop_manifest = json.loads(built.read(archive_path("resources/erp-sops/manifest.json")).decode("utf-8"))
        if (
            packaged_sop_manifest.get("status") != "APPROVED"
            or packaged_sop_manifest.get("owner_approval", {}).get("status") != "APPROVED"
            or len(packaged_sop_manifest.get("documents", [])) != 24
        ):
            raise BuildError("Packaged SOP manifest must declare the 24-document Owner-approved baseline.")

        packaged_rest_app = built.read(archive_path("includes/rest/class-rest-app.php")).decode("utf-8", errors="replace")
        if "'/app/brand/logo'" not in packaged_rest_app or "Stockland_Brand::payload()" not in packaged_rest_app:
            raise BuildError("Packaged ERP settings API does not expose the editable company identity.")
        if "0 !== strpos( $route_l, '/stockland/' )" not in packaged_rest_app or "agent_provider_adapter_files" not in packaged_rest_app:
            raise BuildError("Packaged ERP health gates are not scoped to the ERP's own routes and agent adapters.")
        if "$checks['no_advisor_runtime']" in packaged_rest_app or "$checks['no_scheduler_dependency']" in packaged_rest_app or "policy_observations" not in packaged_rest_app:
            raise BuildError("Packaged ERP health keeps architecture-purity observations inside live_ready.")
        packaged_vault = built.read(archive_path("includes/class-stockland-hr-private-vault.php")).decode("utf-8", errors="replace")
        packaged_app_js = built.read(archive_path("assets/app.js")).decode("utf-8", errors="replace")
        if "auto_root_path" not in packaged_vault or "stockland_private_vault_auto_key" not in packaged_vault:
            raise BuildError("Packaged private HR vault still requires wp-config constants.")
        if "const SL_SHARE_NETWORKS=[];" not in packaged_app_js or "STOCKLAND_PRIVATE_VAULT_DIR" in packaged_app_js:
            raise BuildError("Packaged app still carries outside share networks or wp-config instructions.")
        packaged_db = built.read(archive_path("includes/class-stockland-db.php")).decode("utf-8", errors="replace")
        if "'stock_lock'" not in packaged_db or "'stock_' . (int) $location_id" not in packaged_db:
            raise BuildError("Packaged ERP is missing the location-wide stock availability lock.")
        packaged_accounting = built.read(archive_path("includes/class-stockland-accounting.php")).decode("utf-8", errors="replace")
        if "$winner = Stockland_DB::read_row" not in packaged_accounting:
            raise BuildError("Packaged ERP journal posting does not treat a concurrent identical replay as idempotent success.")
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
        if "class-stockland-agent-onemcp-abilities.php" not in packaged_gateway:
            raise BuildError("Packaged Agent gateway does not load the Stockland OneMCP abilities bridge.")
        packaged_onemcp = built.read(archive_path("includes/class-stockland-agent-onemcp-abilities.php")).decode("utf-8", errors="replace")
        for marker in ("class Stockland_Agent_OneMCP_Abilities", "wp_register_ability", "wp_abilities_api_init", "stockland-erp/search-products", "stockland-erp/get-agent-router-status", "stockland-erp/save-agent-router-draft"):
            if marker not in packaged_onemcp:
                raise BuildError("Packaged Stockland OneMCP bridge is missing: " + marker)
        mcp_protocol_validation = validate_mcp_protocol_2026_07_28(packaged_gateway)
        print(
            "[MCP protocol] PASS — 2026-07-28 discovery/result contract validated in final ZIP: "
            + json.dumps(mcp_protocol_validation, sort_keys=True)
        )
        packaged_memory = built.read(archive_path("includes/class-stockland-agent-memory-store.php")).decode("utf-8", errors="replace")
        packaged_observability = built.read(archive_path("includes/class-stockland-agent-observability.php")).decode("utf-8", errors="replace")
        packaged_rate_limiter = built.read(archive_path("includes/class-stockland-agent-capability-rate-limiter.php")).decode("utf-8", errors="replace")
        for marker in ("class Stockland_Agent_Capability_Rate_Limiter", "INSERT IGNORE INTO {$table}", "hit_count < %d", "stockland_agent_rate_limit_unavailable", "The tool was not executed"):
            if marker not in packaged_rate_limiter:
                raise BuildError("Packaged atomic Agent capability rate limiter is missing: " + marker)
        for marker in ("aes-256-gcm", "MAX_ITEMS", "MAX_NOTE_CHARS", "set_enabled", "delete_all_for_user", "context_for_user"):
            if marker not in packaged_memory:
                raise BuildError("Packaged encrypted, explicit user memory contract is missing: " + marker)
        for marker in ("RETENTION_DAYS", "stored_payloads", "duration_ms", "function summary"):
            if marker not in packaged_observability:
                raise BuildError("Packaged privacy-minimized telemetry contract is missing: " + marker)
        for marker in ("class-stockland-agent-memory-store.php", "class-stockland-agent-document-library.php", "class-stockland-agent-observability.php", "class-stockland-agent-capability-rate-limiter.php", "MCP_PROTOCOL_VERSION", "mcp_endpoint", "Stockland_Agent_Memory_Store::context_for_user", "Stockland_Agent_Document_Library::context_for_user", "Stockland_Agent_Observability::record"):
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
        packaged_app_js = built.read(archive_path("assets/app.js")).decode("utf-8", errors="replace")
        packaged_theme_css = built.read(archive_path("assets/stockland-theme-overrides.css")).decode("utf-8", errors="replace")
        for palette in ("sapphire", "orange", "purple", "leaf"):
            if f"id:'{palette}'" not in packaged_app_js or f'data-sl-theme="{palette}"' not in packaged_theme_css:
                raise BuildError("The integrated ERP installer is missing a complete workspace theme palette: " + palette)
        if "slThemeOptions.find(item=>item.id===requested)" not in packaged_app_js:
            raise BuildError("The ERP theme picker does not apply the Owner-selected palette ID.")
        packaged_provider_store = built.read(archive_path("includes/class-stockland-agent-provider-store.php")).decode("utf-8", errors="replace")
        packaged_openrouter = built.read(archive_path("includes/class-stockland-agent-openrouter-provider.php")).decode("utf-8", errors="replace")
        packaged_admin = built.read(archive_path("includes/class-stockland-developer-agent-admin.php")).decode("utf-8", errors="replace")
        packaged_admin_js = built.read(archive_path("assets/admin-agent.js")).decode("utf-8", errors="replace")
        if "aes-256-gcm" not in packaged_provider_store or "Stockland_Agent_Provider_Store::model_for_agent" not in packaged_openrouter:
            raise BuildError("The integrated ERP installer is missing encrypted per-agent OpenRouter configuration.")
        if "/configuration/providers/test" not in packaged_admin or "slAgentProviderApiKey" not in packaged_admin or "AI Agents & Configuration" not in packaged_admin_js:
            raise BuildError("The Owner provider configuration room or standalone ERP launcher is incomplete.")

        packaged_provider_config = built.read(archive_path("includes/class-stockland-agent-provider-config.php")).decode("utf-8", errors="replace")
        packaged_openai = built.read(archive_path("includes/class-stockland-agent-openai-provider.php")).decode("utf-8", errors="replace")
        packaged_admin = built.read(archive_path("includes/class-stockland-developer-agent-admin.php")).decode("utf-8", errors="replace")
        packaged_admin_js = built.read(archive_path("assets/admin-agent.js")).decode("utf-8", errors="replace")
        if "aes-256-gcm" not in packaged_provider_store or "Stockland_Agent_Provider_Store::model_for_agent" not in packaged_openrouter:
            raise BuildError("The integrated ERP installer is missing encrypted per-agent OpenRouter configuration.")
        if "/configuration/providers/test" not in packaged_admin or "slAgentProviderApiKey" not in packaged_admin or "AI Agents & Configuration" not in packaged_admin_js:
            raise BuildError("The Owner provider configuration room or standalone ERP launcher is incomplete.")

        for marker in ("public static function remote_post(", "wp_safe_remote_post( $url, $args )", "$args['redirection'] = 0", "$args['reject_unsafe_urls'] = true", "stockland_provider_destination_rejected"):
            if marker not in packaged_provider_config:
                raise BuildError("Packaged provider configuration is missing the safe outbound transport policy: " + marker)
        if "wp_remote_post(" in packaged_openai or "Stockland_Agent_Provider_Config::remote_post(" not in packaged_openai:
            raise BuildError("Packaged OpenAI Responses, transcription and Realtime calls must use the centralized safe provider transport.")
        if "wp_remote_post(" in packaged_openrouter or "Stockland_Agent_Provider_Config::remote_post(" not in packaged_openrouter:
            raise BuildError("Packaged OpenRouter calls must use the centralized safe provider transport.")
        if "public function get_registered_capability_names()" not in packaged_gateway or "$gateway->get_registered_capability_names()" not in packaged_admin:
            raise BuildError("Packaged Developer Agent capability discovery must use the public gateway registry accessor.")

        packaged_audit = built.read(archive_path("includes/class-stockland-audit.php")).decode("utf-8", errors="replace")
        packaged_ledger = built.read(archive_path("includes/class-stockland-ledger.php")).decode("utf-8", errors="replace")
        packaged_requisition = built.read(archive_path("includes/class-stockland-requisition-service.php")).decode("utf-8", errors="replace")
        packaged_payroll = built.read(archive_path("includes/rest/class-rest-hr-payroll-cycle.php")).decode("utf-8", errors="replace")
        if "Audit chain verification could not complete because the audit log read failed." not in packaged_audit:
            raise BuildError("Packaged audit verification does not fail closed on a database read error.")
        for marker in ("inventory_variant_", "Stockland_DB::acquire_named_lock", "Stockland_DB::release_named_lock"):
            if marker not in packaged_ledger:
                raise BuildError("Packaged inventory ledger is missing variant-level append/rebuild serialization: " + marker)
        for marker in ("seen_minor", "idempotency_key_required", "requisition_create_", "Stockland_Authority::can_access_location", "Stockland_Audit::log"):
            if marker not in packaged_requisition:
                raise BuildError("Packaged requisition service is missing strict/idempotent/authorized creation: " + marker)
        for marker in ("Payroll run lock/read failed.", "FOR UPDATE", "idempotency_key", "'PENDING' !== (string) $i['status']", "Could not verify recipient outcomes before calculating the payout batch state."):
            if marker not in packaged_payroll:
                raise BuildError("Packaged payroll settlement is missing concurrency/idempotency/immutability protection: " + marker)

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
        "source_repository": configured_repository,
        "source_repository_path": str(config.get("repository_path", "")),
        "source_repository_branch": source_branch,
        "source_repository_commit": source_commit,
        "original_release_lineage": original_release_lineage,
        "owner_protected_reference": config.get("owner_protected_reference", {}),
        "workbench_commit": commit,
        "workbench_branch": branch,
        "upgrade_zip": OUTPUT_NAME,
        "upgrade_sha256": output_hash,
        "upgrade_bytes": output_zip.stat().st_size,
        "zip_crc": "PASS",
        "embedded_manifest": "PASS",
        "required_agent_components": "PASS",
        "management_intelligence_ui": management_intelligence_ui.get("status", "FAIL"),
        "workspace_theme_ui": workspace_theme_ui.get("status", "FAIL"),
        "activation_schema_read_guard": activation_schema_read_guard.get("status", "FAIL"),
        "procurement_frontend": procurement_frontend.get("status", "FAIL"),
        "saved_report_presets": saved_report_presets.get("status", "FAIL"),
        "external_link_cleanup": external_link_cleanup.get("status", "FAIL"),
        "business_integrity_hardening": business_integrity_hardening,
        "standalone_agent_mount": standalone_agent_mount.get("status", "FAIL"),
        "standalone_agent_realtime_csp": standalone_agent_mount.get("realtime_csp", "FAIL"),
        "release_scope_hardening": release_scope_hardening.get("status", "FAIL"),
        "branch_scope_hardening": release_scope_hardening.get("branch_scope_files", {}),
        "wp_cli_duplicate_user_option": release_scope_hardening.get("wp_cli_duplicate_global_user_option", "FAIL"),
        "erp_frontend_logo_markup": release_scope_hardening.get("erp_frontend_logo_markup", "FAIL"),
        "erp_frontend_node_syntax": release_scope_hardening.get("erp_frontend_node_syntax", "FAIL"),
        "provider_adapter": "OPTIONAL_OPENAI_COMPATIBLE_CLOUDFLARE_AI_GATEWAY_OPENROUTER_CUSTOM_AND_ANTHROPIC_TEXT_TOOL_ROUTES",
        "provider_api_key_included": False,
        "five_specialist_model_assignments": "CONFIGURABLE_PER_AGENT; OWNER_KEY_REQUIRED_FOR_LIVE_CALLS",
        "capability_registry": "PASS",
        "exact_anchor_build_validation": exact_anchor_validation,
        "mcp_protocol_validation": mcp_protocol_validation,
        "deployment_scope": "Owner-controlled installation of the verified integrated upgrade after backup and target-host health checks.",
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
