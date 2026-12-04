"""Deterministic white-label patch for the canonical Stockland ERP 16.2.18 source."""
from __future__ import annotations
import shutil
import subprocess
from pathlib import Path

class WhiteLabelBuildError(RuntimeError):
    pass

def replace_exact(text: str, old: str, new: str, expected: int, label: str) -> str:
    count = text.count(old)
    if count != expected:
        raise WhiteLabelBuildError(f"{label}: expected {expected} exact source anchor(s), found {count}.")
    return text.replace(old, new)

def apply_white_label_overlay(plugin_root: Path) -> None:
    frontend = plugin_root / "includes/class-stockland-frontend.php"
    if not frontend.is_file():
        raise WhiteLabelBuildError("The canonical standalone ERP frontend file is missing.")
    php = frontend.read_text(encoding="utf-8")
    plugin_root = frontend.parent.parent
    native_brand_file = plugin_root / "includes/class-stockland-brand.php"
    if native_brand_file.is_file():
        brand = native_brand_file.read_text(encoding="utf-8")
        rest_path = plugin_root / "includes/rest/class-rest-app.php"
        app_path = plugin_root / "assets/app.js"
        if not rest_path.is_file() or not app_path.is_file():
            raise WhiteLabelBuildError("The canonical native branding controller or application asset is missing.")
        rest = rest_path.read_text(encoding="utf-8")
        app = app_path.read_text(encoding="utf-8")
        brand_contract = (
            "class Stockland_Brand",
            "DEFAULT_NAME",
            "DEFAULT_SHORT",
            "DEFAULT_TAGLINE",
            "public static function name()",
            "public static function short_name()",
            "public static function tagline()",
            "public static function logo_url()",
            "public static function payload()",
            "public static function store_logo(",
        )
        rest_contract = (
            "'/app/brand/logo'",
            "current_user_can( 'stockland_manage_settings' )",
            "Stockland_Brand::store_logo(",
            "Stockland_Brand::save_setting(",
            "Stockland_Brand::logo_url()",
            "Stockland_Audit::log(",
            "function brand_logo_reset(",
        )
        app_contract = (
            "function bindBrandLogo()",
            "api('/app/brand/logo',{method:'POST',body:fd})",
            "api('/app/brand/logo',{method:'DELETE'})",
            "name=\"business_name\"",
            "name=\"brand_short_name\"",
            "name=\"tagline\"",
            "brand_logo_custom",
        )
        for label, source, contract in (
            ("native Stockland_Brand class", brand, brand_contract),
            ("native permission/audit-protected logo REST route", rest, rest_contract),
            ("native installation branding Settings UI", app, app_contract),
            ("dynamic ERP frontend identity", php, ("Stockland_Brand::logo_url()", "Stockland_Brand::payload()", "Stockland_Brand::product_name()")),
        ):
            for marker in contract:
                if marker not in source:
                    raise WhiteLabelBuildError(label + " is missing required marker: " + marker)
        if "Stockland_Branding::" in rest or "'/app/branding/logo'" in rest:
            raise WhiteLabelBuildError("The duplicate legacy branding REST API must not overlay the native Stockland_Brand API.")
        php_bin = shutil.which("php")
        node_bin = shutil.which("node")
        if php_bin:
            result = subprocess.run([php_bin, "-l", str(frontend)], text=True, capture_output=True)
            if result.returncode:
                raise WhiteLabelBuildError("Native ERP frontend PHP lint failed:\n" + result.stdout + result.stderr)
        if node_bin:
            result = subprocess.run([node_bin, "--check", str(app_path)], text=True, capture_output=True)
            if result.returncode:
                raise WhiteLabelBuildError("Native ERP branding JavaScript syntax failed:\n" + result.stdout + result.stderr)
        return
    php_replacements = (
        ("'logo'           => esc_url_raw( STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg' ),",
         "'logo'           => Stockland_Branding::logo_url(),\n\t\t\t'branding'       => Stockland_Branding::client_config(),", 1, "client configuration logo"),
        ("'post_title'     => 'Stockland Ethiopia ERP',",
         "'post_title'     => Stockland_Branding::erp_name(),", 1, "created ERP entry page title"),
        ("esc_html__( 'Stockland ERP' )",
         "esc_html( Stockland_Branding::erp_name() )", 1, "WordPress login error title"),

        ("'name'                        => 'Stockland Ethiopia ERP',", "'name'                        => Stockland_Branding::erp_name(),", 1, "PWA name"),
        ("'short_name'                  => 'Stockland ERP',", "'short_name'                  => Stockland_Branding::erp_name(),", 1, "PWA short name"),
        ("'description'                 => 'Stockland Ethiopia operational ERP for sales, inventory, warehouse, finance and reporting.',",
         "'description'                 => Stockland_Branding::company_name() . ' — ' . Stockland_Branding::erp_name(),", 1, "PWA description"),
        ("return $this->is_shortcode_page() ? 'Stockland Ethiopia ERP' : $title;",
         "return $this->is_shortcode_page() ? Stockland_Branding::erp_name() : $title;", 1, "document title"),
        ("<title>Stockland Ethiopia ERP</title>", "<title><?php echo esc_html( Stockland_Branding::erp_name() ); ?></title>", 1, "standalone title"),
        ("<img src=\"<?php echo esc_url( STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg' ); ?>\" class=\"sl-login-logo\" alt=\"Stockland Ethiopia\">",
         "<img src=\"<?php echo esc_url( Stockland_Branding::logo_url() ); ?>\" class=\"sl-login-logo\" alt=\"<?php echo esc_attr( Stockland_Branding::company_name() ); ?>\">", 2, "login logo"),
        ('<div class="sl-login-kicker">STOCKLAND ETHIOPIA</div>',
         '<div class="sl-login-kicker"><?php echo esc_html( strtoupper( Stockland_Branding::company_name() ) ); ?></div>', 2, "login company label"),
        ('<h1>Global Brand.<br><span>Local Access.</span></h1>',
         '<h1><?php echo esc_html( Stockland_Branding::erp_name() ); ?></h1>', 2, "login title"),
        ('<h2>Sign in to Stockland</h2>',
         '<h2>Sign in to <?php echo esc_html( Stockland_Branding::erp_name() ); ?></h2>', 2, "login title"),
        ('<small>Stockland ERP • Authorized users only</small>',
         '<small><?php echo esc_html( Stockland_Branding::erp_name() ); ?> • Authorized users only</small>', 2, "login footer"),
        ('<strong>Loading Stockland Ethiopia…</strong>',
         '<strong>Loading <?php echo esc_html( Stockland_Branding::erp_name() ); ?>…</strong>', 2, "loading title"),
    )
    for old, new, expected, label in php_replacements:
        php = replace_exact(php, old, new, expected, label)
    # The PWA manifest uses the uploaded logo for this installation, falling back to the packaged icon set.
    pwa_icons_anchor = """'icons'                       => array(
				array(
					'src'     => STOCKLAND_PLUGIN_URL . 'assets/icon-192.png',
					'sizes'   => '192x192',
					'type'    => 'image/png',
					'purpose' => 'any',
				),
				array(
					'src'     => STOCKLAND_PLUGIN_URL . 'assets/icon-512.png',
					'sizes'   => '512x512',
					'type'    => 'image/png',
					'purpose' => 'any',
				),
				array(
					'src'     => STOCKLAND_PLUGIN_URL . 'assets/icon-512-maskable.png',
					'sizes'   => '512x512',
					'type'    => 'image/png',
					'purpose' => 'maskable',
				),
			),"""
    php = replace_exact(php, pwa_icons_anchor, "'icons'                       => Stockland_Branding::pwa_icons(),", 1, "PWA application icons")
    start = php.find("$assets    = array(")
    end = php.find(");", start)
    if start < 0 or end < 0:
        raise WhiteLabelBuildError("The service-worker asset list is missing.")
    asset_block = php[start:end]
    asset_block = replace_exact(asset_block, "STOCKLAND_PLUGIN_URL . 'assets/stockland-logo.jpg',",
                                 "Stockland_Branding::logo_url(),", 1, "service-worker logo")
    php = php[:start] + asset_block + php[end:]
    frontend.write_text(php, encoding="utf-8")

    activator = plugin_root / "includes/class-stockland-activator.php"
    if not activator.is_file():
        raise WhiteLabelBuildError("The canonical ERP activation/default-settings file is missing.")
    activation_php = activator.read_text(encoding="utf-8")
    activation_php = replace_exact(
        activation_php,
        "'tagline'                        => 'Brand Apparel — Central Warehouse & Branch Retail',",
        "'tagline'                        => 'Global Brands. Local Access.',",
        1,
        "Stockland reference tagline default"
    )
    activator.write_text(activation_php, encoding="utf-8")

    app_js = plugin_root / "assets/app.js"
    if not app_js.is_file():
        raise WhiteLabelBuildError("The canonical ERP application JavaScript file is missing.")
    js = app_js.read_text(encoding="utf-8")
    dollar = chr(36)
    js = replace_exact(
        js, '<div class="sl-field"><label>Business name</label>',
        '<div class="sl-field"><label>ERP display name</label><input name="erp_display_name" maxlength="200" value="' + dollar + "{esc(s.erp_display_name||'Stockland ERP')}" + '"></div>\n<div class="sl-field"><label>Business name</label>',
        1, "ERP display name field"
    )
    js = replace_exact(
        js, "<strong>STOCKLAND</strong><small>ETHIOPIA • OPERATIONS</small>",
        "<strong>'+esc(state.boot.settings.erp_display_name||'Stockland ERP')+'</strong><small>'+esc(state.boot.settings.business_name||'Stockland Ethiopia')+'</small>",
        1, "desktop navigation brand"
    )
    js = replace_exact(
        js, "<strong>STOCKLAND</strong><small>ETHIOPIA • ERP</small>",
        "<strong>'+esc(state.boot.settings.erp_display_name||'Stockland ERP')+'</strong><small>'+esc(state.boot.settings.business_name||'Stockland Ethiopia')+'</small>",
        1, "mobile navigation brand"
    )
    js = replace_exact(
        js, "<h1>'+esc(state.boot.settings.business_name)+'</h1><small>'+esc(state.boot.settings.tagline)+'</small>",
        "<h1>'+esc(state.boot.settings.erp_display_name||'Stockland ERP')+'</h1><small>'+esc(state.boot.settings.business_name||'Stockland Ethiopia')+'</small>",
        1, "top navigation title"
    )
    js = replace_exact(
        js, 'alt="Stockland Ethiopia"',
        "alt=\"'+esc(state.boot.settings.business_name||'Company logo')+'\"",
        3, "installation logo alternative text"
    )
    logo_preview = '<div class="sl-block"><div class="sl-block-head"><h3>Enterprise identity</h3><small>Premium operational design with live business data</small></div><div class="sl-block-body sl-brand-block"><img src="' + dollar + '{esc(s.brand_logo||A.logo)}" alt="Stockland logo"><div><h3>Stockland Ethiopia ERP</h3><p>Global Brands. Local Access.</p><p>Variant-first inventory • transactional ledger • manual/on-demand POS imports • no Cron dependency.</p></div></div></div>'
    logo_panel = '<div class="sl-block"><div class="sl-block-head"><h3>Installation identity</h3><small>Local company name, ERP name and logo for this installation</small></div><div class="sl-block-body sl-brand-block"><img id="slBrandLogoPreview" src="' + dollar + '{esc(s.brand_logo||A.logo)}" alt="' + dollar + "{esc(s.business_name||'Company logo')}" + '"><div><h3>' + dollar + "{esc(s.erp_display_name||'Stockland ERP')}" + '</h3><p>' + dollar + "{esc(s.business_name||'Stockland Ethiopia')}" + '</p><p>' + dollar + "{esc(s.tagline||'')}" + '</p><form id="brandLogoForm" class="sl-form" enctype="multipart/form-data"><div class="sl-field full"><label for="slBrandLogoFile">Upload company logo (PNG, JPEG or WebP; maximum 5 MB)</label><input id="slBrandLogoFile" name="logo" type="file" accept="image/png,image/jpeg,image/webp" required></div><div class="sl-field full"><button class="sl-btn primary" type="submit">UPLOAD LOGO</button><button class="sl-btn" type="button" id="slBrandLogoReset">USE PACKAGED DEFAULT</button><span class="sl-sub">This logo is stored in this installation’s Media Library; it does not affect another company installation.</span></div></form></div></div></div>'
    js = replace_exact(js, logo_preview, logo_panel, 1, "installation identity Settings panel")
    js = replace_exact(
        js, "['receiveForm','transferForm','whForm','retForm','closeForm','userForm','settingsForm','reqForm']",
        "['receiveForm','transferForm','whForm','retForm','closeForm','userForm','settingsForm','brandLogoForm','reqForm']",
        1, "form binding list"
    )
    submit_anchor = "try{\nif(f.id==='userForm')"
    submit_handling = (
        "try{\n"
        "if(f.id==='brandLogoForm'){const file=fd.get('logo');if(!(file instanceof File)||!file.size)throw new Error('Choose a logo image first.');const saved=await api16('/app/branding/logo',{method:'POST',body:fd});successMessage=saved.message||'Company logo updated';toast(successMessage);await load();return}\n"
        "if(f.id==='userForm')"
    )
    js = replace_exact(js, submit_anchor, submit_handling, 1, "form submit dispatcher")
    reset_anchor = "if($('#refresh'))$('#refresh').onclick=()=>load();\n    document.querySelectorAll('.sl-nav [data-view], [data-view]')"
    remove_logo = (
        "if($('#slBrandLogoReset'))$('#slBrandLogoReset').onclick=async()=>{"
        "try{const fd=new FormData();fd.set('remove_logo','1');"
        "const saved=await api16('/app/branding/logo',{method:'POST',body:fd});"
        "toast(saved.message||'Default logo restored');await load()"
        "}catch(err){toast(err.message,true)}};\n    document.querySelectorAll('.sl-nav [data-view], [data-view]')"
    )
    js = replace_exact(js, reset_anchor, reset_anchor.replace("\n    document.querySelectorAll('.sl-nav [data-view], [data-view]')", "") + remove_logo, 1, "default logo reset binding")
    app_js.write_text(js, encoding="utf-8")
