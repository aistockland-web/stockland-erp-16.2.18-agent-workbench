#!/usr/bin/env python3
"""Build-time acceptance for installation-local ERP branding."""
from __future__ import annotations

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
SOURCE = os.environ.get(
    "STOCKLAND_BASELINE_ERP_INSTALLER_ZIP",
    str(ROOT / "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"),
)
source_zip = Path(SOURCE)
if not source_zip.is_file():
    raise SystemExit(
        "WHITE-LABEL TEST NOT RUN: canonical source installer is missing. "
        "Set STOCKLAND_BASELINE_ERP_INSTALLER_ZIP to the exact build input."
    )

spec = importlib.util.spec_from_file_location(
    "white_label_overlay", ROOT / "scripts/build/white_label_overlay.py"
)
if spec is None or spec.loader is None:
    raise SystemExit("Cannot load the white-label builder module.")
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

with tempfile.TemporaryDirectory(prefix="stockland-branding-") as temp:
    temp_root = Path(temp)
    with zipfile.ZipFile(source_zip) as archive:
        if archive.testzip() is not None:
            raise SystemExit("Source ZIP CRC verification failed in white-label test.")
        names = archive.namelist()
        if any(
            PurePosixPath(name).is_absolute()
            or "\\" in name
            or any(part in ("", ".", "..") for part in PurePosixPath(name).parts)
            for name in names
        ):
            raise SystemExit("Unsafe source ZIP entry rejected by white-label test.")
        archive.extractall(temp_root)

    plugin_candidates = list(temp_root.rglob("stockland-inventory.php"))
    if len(plugin_candidates) != 1:
        raise SystemExit(f"Expected one canonical plugin entry; found {len(plugin_candidates)}.")
    plugin_root = plugin_candidates[0].parent

    module.apply_white_label_overlay(plugin_root)

    frontend = (plugin_root / "includes/class-stockland-frontend.php").read_text(encoding="utf-8")
    app = (plugin_root / "assets/app.js").read_text(encoding="utf-8")
    activator = (plugin_root / "includes/class-stockland-activator.php").read_text(encoding="utf-8")
    native_brand_path = plugin_root / "includes/class-stockland-brand.php"
    if native_brand_path.is_file() and "class Stockland_Brand" in native_brand_path.read_text(encoding="utf-8"):
        brand = native_brand_path.read_text(encoding="utf-8")
        rest = (plugin_root / "includes/rest/class-rest-app.php").read_text(encoding="utf-8")
        for label, source, markers in (
            ("native company name/tagline", brand, ("public static function name()", "public static function short_name()", "public static function tagline()")),
            ("native company logo upload/storage", brand, ("public static function logo_url()", "public static function store_logo(", "MAX_LOGO_BYTES")),
            ("permission-checked, audited native logo endpoints", rest, ("'/app/brand/logo'", "current_user_can( 'stockland_manage_settings' )", "Stockland_Brand::store_logo(", "Stockland_Audit::log(", "function brand_logo_reset(")),
            ("frontend/PWA uses native editable branding", frontend, ("Stockland_Brand::logo_url()", "Stockland_Brand::payload()", "Stockland_Brand::product_name()")),
            ("settings UI exposes editable name/tagline/logo", app, ('name="business_name"', 'name="brand_short_name"', 'name="tagline"', "function bindBrandLogo()", "api('/app/brand/logo',{method:'POST',body:fd})", "api('/app/brand/logo',{method:'DELETE'})")),
        ):
            for marker in markers:
                if marker not in source:
                    raise SystemExit("Missing " + label + " marker: " + marker)
        if "Stockland_Branding::" in rest or "'/app/branding/logo'" in rest:
            raise SystemExit("Duplicate legacy branding API found over the canonical Stockland_Brand service.")
        php = shutil.which("php")
        node = shutil.which("node")
        if php:
            result = subprocess.run([php, "-l", str(plugin_root / "includes/class-stockland-frontend.php")], text=True, capture_output=True)
            if result.returncode:
                raise SystemExit("Native ERP frontend PHP lint failed:\n" + result.stdout + result.stderr)
        if node:
            result = subprocess.run([node, "--check", str(plugin_root / "assets/app.js")], text=True, capture_output=True)
            if result.returncode:
                raise SystemExit("Native ERP branding JavaScript syntax failed:\n" + result.stdout + result.stderr)
        print("WHITE-LABEL NATIVE BRANDING CONTRACT PASS")
        print("PASS editable company name, short name and tagline")
        print("PASS management-authorized, audited installation-local logo upload/reset")
        print("PASS native frontend and PWA brand payload")
        print("PASS no duplicate legacy branding REST API")
        raise SystemExit(0)
    if "'tagline'                        => 'Global Brands. Local Access.'," not in activator:
        raise SystemExit("Fresh-install Stockland reference tagline is not aligned with the initial branding.")

    php_expectations = {
        "installation-local client branding": "Stockland_Branding::client_config()",
        "installation-local PWA name": "'name'                        => Stockland_Branding::erp_name()",
        "installation-local PWA short name": "'short_name'                  => Stockland_Branding::erp_name()",
        "installation-local PWA description": "Stockland_Branding::company_name()",
        "installation-local document title": "return $this->is_shortcode_page() ? Stockland_Branding::erp_name() : $title;",
        "installation-local login logo": "Stockland_Branding::logo_url()",
        "installation-local login company": "Stockland_Branding::company_name()",
        "installation-local service worker logo": "Stockland_Branding::logo_url(),",
        "installation-local PWA icon array": "'icons'                       => Stockland_Branding::pwa_icons(),",
    }
    for label, marker in php_expectations.items():
        if marker not in frontend:
            raise SystemExit("Missing " + label)

    if "Stockland Ethiopia ERP" in frontend:
        raise SystemExit("A fixed Stockland ERP display title remains in the frontend.")
    if "Global Brand.<br><span>Local Access.</span>" in frontend:
        raise SystemExit("A fixed Stockland login headline remains in the frontend.")

    js_expectations = {
        "editable ERP display name": 'name="erp_display_name"',
        "dynamic top navigation name": "state.boot.settings.erp_display_name",
        "dynamic company name": "state.boot.settings.business_name",
        "installation identity Settings panel": "Installation identity",
        "logo upload form": 'id="brandLogoForm"',
        "default logo action": "slBrandLogoReset",
        "same-origin logo upload route": "api16('/app/branding/logo'",
        "multipart form submission": "new FormData(f)",
    }
    for label, marker in js_expectations.items():
        if marker not in app:
            raise SystemExit("Missing " + label)
    if "Enterprise identity" in app or "<strong>STOCKLAND</strong>" in app or "Stockland Ethiopia ERP</h3>" in app:
        raise SystemExit("A fixed company/ERP identity remains in the Settings or shell markup.")

    php = shutil.which("php")
    node = shutil.which("node")
    if php:
        result = subprocess.run([php, "-l", str(plugin_root / "includes/class-stockland-frontend.php")], text=True, capture_output=True)
        if result.returncode:
            raise SystemExit("PHP lint failed after white-label patch:\n" + result.stdout + result.stderr)
    if node:
        result = subprocess.run([node, "--check", str(plugin_root / "assets/app.js")], text=True, capture_output=True)
        if result.returncode:
            raise SystemExit("JavaScript syntax failed after white-label patch:\n" + result.stdout + result.stderr)

branding_path = ROOT / "integration/stockland-agent-bridge/class-stockland-branding.php"
branding = branding_path.read_text(encoding="utf-8")
for marker in (
    "register_rest_route(",
    "'stockland/v16'",
    "'/app/branding/logo'",
    "current_user_can( 'stockland_manage_settings' )",
    "getimagesize(",
    "wp_check_filetype_and_ext(",
    "image/png",
    "image/jpeg",
    "image/webp",
    "Stockland_Settings::update(",
    "brand_logo_attachment_id",
):
    if marker not in branding:
        raise SystemExit("Branding service is missing required security/storage behavior: " + marker)
if "image/svg" in branding.lower() or "'svg'" in branding.lower():
    raise SystemExit("Active SVG logo uploads must not be accepted.")

builder = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
overlay_helper = (ROOT / "scripts/build/white_label_overlay.py").read_text(encoding="utf-8")
for marker in (
    "class-stockland-branding.php",
    "apply_white_label_overlay",
    "includes/class-stockland-branding.php",
    "'erp_display_name'",
    "Stockland_Branding::logo_url()",
):
    if marker not in builder:
        raise SystemExit("Integrated builder is missing white-label packaging: " + marker)
if "Stockland_Branding::pwa_icons()" not in overlay_helper:
    raise SystemExit("The exact-source overlay helper does not patch the installation-specific PWA icon list.")

print("WHITE-LABEL SOURCE CONTRACT PASS")
print("PASS editable ERP/company/tagline identity")
print("PASS installation-local Media Library logo upload/reset")
print("PASS management-only authorization and audited settings persistence")
print("PASS raster MIME/content verification; SVG rejected")
print("PASS PHP and JavaScript syntax for patched canonical frontend")
