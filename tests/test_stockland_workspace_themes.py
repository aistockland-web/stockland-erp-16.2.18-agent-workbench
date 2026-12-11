"""Regression checks for the integrated four-palette ERP workspace theme layer."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
THEME_CSS = (ROOT / "integration/stockland-agent-bridge/assets/stockland-theme-overrides.css").read_text(encoding="utf-8")
BUILDER = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
BROWSER_E2E = (ROOT / "scripts/qa/browser/agent-assistant-e2e.js").read_text(encoding="utf-8")

PALETTES = {
    "sapphire": ("#edf2fa", "#f5f8fd", "#295ff3"),
    "orange": ("#f7efe7", "#fff8f1", "#df741b"),
    "purple": ("#f1edf8", "#faf7ff", "#8053d7"),
    "leaf": ("#edf5ef", "#f7fbf8", "#25834d"),
}


class StocklandWorkspaceThemeTests(unittest.TestCase):
    def test_all_four_palettes_override_legacy_body_theme_tokens(self):
        for palette, (background, canvas, accent) in PALETTES.items():
            selector = f'html[data-sl-theme="{palette}"] body[data-sl-theme="{palette}"]'
            self.assertIn(selector, THEME_CSS, f"{palette} must outrank the legacy body[data-sl-theme] selector")
            start = THEME_CSS.index(selector)
            end = THEME_CSS.index("}", start)
            block = THEME_CSS[start:end]
            self.assertIn(f"--sl-bg:{background}", block)
            self.assertIn(f"--sl-canvas:{canvas}", block)
            self.assertIn(f"--sl-cobalt:{accent}", block)

    def test_theme_builder_applies_the_requested_palette_not_first_option(self):
        self.assertIn("slThemeOptions.find(item=>item.id===requested)", BUILDER)
        for palette in PALETTES:
            self.assertIn(f"id:'{palette}'", BUILDER)
        self.assertIn("apply_stockland_workspace_themes(plugin_out)", BUILDER)

    def test_theme_stylesheet_is_enqueued_without_a_script_handle_dependency(self):
        start = BUILDER.index('style_enqueue = """wp_enqueue_style(')
        block_start = BUILDER.index('"""', start) + 3
        block_end = BUILDER.index('"""', block_start)
        enqueue = BUILDER[block_start:block_end]
        self.assertIn("'stockland-theme-overrides'", enqueue)
        self.assertIn('array(),', enqueue)
        self.assertNotIn("'stockland-app'", enqueue)

    def test_theme_stylesheet_is_linked_on_standalone_document_route(self):
        anchor = '''<link rel="stylesheet" href="<?php echo esc_url( self::asset_url( $css ) ); ?>">'''
        theme_link = '''<link rel="stylesheet" href="<?php echo esc_url( self::asset_url( 'assets/stockland-theme-overrides.css' ) ); ?>">'''
        self.assertIn("standalone_css_anchor =", BUILDER)
        self.assertIn("standalone_theme_link =", BUILDER)
        self.assertIn("frontend.replace(standalone_css_anchor, standalone_css_anchor", BUILDER)
        self.assertIn(anchor, BUILDER)
        self.assertIn(theme_link, BUILDER)

    def test_four_palette_tokens_are_applied_to_the_full_workspace(self):
        self.assertIn("#stockland-app .sl-main,#stockland-app .sl-content{background:var(--sl-bg)!important}", THEME_CSS)
        self.assertIn("#stockland-app .sl-sidebar{background:linear-gradient", THEME_CSS)
        self.assertIn("#stockland-app input:not([type=\"checkbox\"])", THEME_CSS)
        self.assertIn("#stockland-app .sl-table thead th", THEME_CSS)
        self.assertIn("body .sl-overlay", THEME_CSS)

    def test_browser_e2e_asserts_both_sidebar_gradient_colours_for_each_theme(self):
        self.assertIn("sidebarStart: '#2563eb'", BROWSER_E2E)
        self.assertIn("sidebarEnd: '#10234a'", BROWSER_E2E)
        self.assertIn("sidebarStart: '#ea580c'", BROWSER_E2E)
        self.assertIn("sidebarEnd: '#431407'", BROWSER_E2E)
        self.assertIn("sidebarStart: '#7c3aed'", BROWSER_E2E)
        self.assertIn("sidebarEnd: '#24143c'", BROWSER_E2E)
        self.assertIn("sidebarStart: '#16a34a'", BROWSER_E2E)
        self.assertIn("sidebarEnd: '#0c2818'", BROWSER_E2E)
        self.assertIn("sidebarBackgroundImage: q('#stockland-theme-e2e-fixture .sl-sidebar').backgroundImage", BROWSER_E2E)
        self.assertIn("sidebarBackgroundImage.includes(toRgb(target.sidebarStart))", BROWSER_E2E)
        self.assertIn("sidebarBackgroundImage.includes(toRgb(target.sidebarEnd))", BROWSER_E2E)

    def test_sidebar_uses_a_distinct_full_palette_for_each_theme(self):
        sidebar_palettes = {
            "sapphire": ("#2563eb", "#10234a", "#93c5fd"),
            "orange": ("#ea580c", "#431407", "#fed7aa"),
            "purple": ("#7c3aed", "#24143c", "#ddd6fe"),
            "leaf": ("#16a34a", "#0c2818", "#86efac"),
        }
        for palette, (start, end, accent) in sidebar_palettes.items():
            self.assertIn(f'html[data-sl-theme="{palette}"]', THEME_CSS)
            self.assertIn(f"--sl-sidebar-start:{start}", THEME_CSS)
            self.assertIn(f"--sl-sidebar-end:{end}", THEME_CSS)
            self.assertIn(f"--sl-sidebar-accent:{accent}", THEME_CSS)
        self.assertIn("background-image:linear-gradient(180deg,var(--sl-sidebar-start) 0%,var(--sl-sidebar-end) 100%)!important", THEME_CSS)
        self.assertIn("#stockland-app .sl-sidebar .sl-nav button:hover", THEME_CSS)
        self.assertIn("#stockland-app .sl-sidebar .sl-nav button.active", THEME_CSS)
        self.assertIn("#stockland-app .sl-sidebar .sl-nav .sl-subnav button.active", THEME_CSS)
        self.assertIn("@media(max-width:560px)", THEME_CSS)


    def test_responsive_sidebar_keeps_the_selected_palette(self):
        marker = "@media(max-width:1100px)"
        self.assertGreaterEqual(THEME_CSS.count(marker), 1)
        responsive_blocks = [
            segment.split("}", 1)[0]
            for segment in THEME_CSS.split(marker)[1:]
        ]
        sidebar_blocks = [block for block in responsive_blocks if "#stockland-app .sl-sidebar" in block]
        self.assertTrue(sidebar_blocks, "tablet breakpoint must keep an explicit sidebar rule")
        sidebar_css = "\\n".join(sidebar_blocks)
        self.assertIn(
            "background-image:linear-gradient(180deg,var(--sl-sidebar-start) 0%,var(--sl-sidebar-end) 100%)!important",
            sidebar_css,
        )
        self.assertNotIn("--sl-navy", sidebar_css)
        self.assertIn("@media(max-width:560px)", THEME_CSS)

    def test_failed_theme_assertion_always_closes_modal_and_restores_sapphire(self):
        self.assertIn("try {\n      await page.evaluate(() => {", BROWSER_E2E)
        self.assertIn("} finally {", BROWSER_E2E)
        self.assertIn("document.getElementById('slThemePicker')?.remove()", BROWSER_E2E)
        self.assertIn("document.body.setAttribute('data-sl-theme', 'sapphire')", BROWSER_E2E)
        self.assertIn("localStorage.setItem('stockland_erp_theme', 'sapphire')", BROWSER_E2E)


if __name__ == "__main__":
    unittest.main()
