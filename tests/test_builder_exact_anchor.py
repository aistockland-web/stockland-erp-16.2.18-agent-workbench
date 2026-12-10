"""Unit tests for fail-closed exact-anchor ERP builder patching."""
from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = ROOT / "scripts/build/build-integrated-agent-upgrade.py"
SPEC = importlib.util.spec_from_file_location("stockland_integrated_builder", BUILDER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load integrated ERP builder for anchor validation tests.")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)

BOOTSTRAP_ANCHOR = "require_once STOCKLAND_PLUGIN_DIR . 'includes/rest/class-rest-sop-library.php';"
GATEWAY = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-agent-gateway.php';"
DEVELOPER = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-developer-agent-admin.php';"
AUTOMATION = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-server-automation.php';"
BRAND = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-brand.php';"
FRONTEND = "require_once STOCKLAND_PLUGIN_DIR . 'includes/class-stockland-frontend.php';"


class ExactAnchorPatchTests(unittest.TestCase):
    def test_exactly_one_anchor_is_replaced_and_preserved_once(self):
        updated = BUILDER.replace_exact_anchor(
            "before\nEXACT_ANCHOR\nafter\n",
            "EXACT_ANCHOR",
            "EXACT_ANCHOR\nPATCHED",
            "unit test",
        )
        self.assertEqual("before\nEXACT_ANCHOR\nPATCHED\nafter\n", updated)
        self.assertEqual(1, updated.count("PATCHED"))

    def test_missing_anchor_fails_closed(self):
        with self.assertRaisesRegex(BUILDER.BuildError, "expected exactly one source match; found 0"):
            BUILDER.replace_exact_anchor("no match", "EXACT_ANCHOR", "PATCHED", "missing")

    def test_duplicate_anchor_fails_closed(self):
        with self.assertRaisesRegex(BUILDER.BuildError, "expected exactly one source match; found 2"):
            BUILDER.replace_exact_anchor(
                "EXACT_ANCHOR\nEXACT_ANCHOR\n",
                "EXACT_ANCHOR",
                "PATCHED",
                "duplicate",
            )

    def test_assembled_plugin_passes_build_time_anchor_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = Path(directory)
            (plugin / "includes/rest").mkdir(parents=True)
            (plugin / "assets/css").mkdir(parents=True)
            gateway_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
            (plugin / "includes/class-stockland-agent-gateway.php").write_text(gateway_source, encoding="utf-8")
            (plugin / BUILDER.EXPECTED_PLUGIN).write_text(
                "\n".join((BRAND, FRONTEND, BOOTSTRAP_ANCHOR, GATEWAY, DEVELOPER, AUTOMATION)),
                encoding="utf-8",
            )
            (plugin / "includes/rest/class-rest-app.php").write_text(
                "\n".join((
                    "'/app/brand/logo'",
                    "public function brand_logo_upload(",
                    "public function brand_logo_reset(",
                    "Stockland_Brand::payload()",
                    "Stockland_Brand::payload()",
                )),
                encoding="utf-8",
            )
            (plugin / "assets/app.js").write_text(
                "\n".join((
                    "id:'sapphire'",
                    "id:'orange'",
                    "id:'purple'",
                    "id:'leaf'",
                    "function applySlTheme(",
                    "const SL_SHARE_NETWORKS=[];",
                    "const SL_SHARE_PRIVATE=[];",
                    'id="slShareCopyText"',
                    'id="slShareCopyLink"',
                    "async function openPODraftEditDialog(",
                    "async function openSupplierInvoiceDraftEditor(",
                    "canInvoice=role==='management'&&!!c.manage_payables&&!!c.view_financials",
                    'id="supplierInvoiceFinanceForm"',
                    "data-edit-supplier-invoice=",
                    "STOCKLAND_USER_MANUAL_URL",
                )),
                encoding="utf-8",
            )
            (plugin / "includes/rest/class-rest-accounting.php").write_text(
                "\n".join((
                    "public function purchase_order_draft_update(",
                    "public function supplier_invoice_draft_update(",
                    "'/accounting/purchase-orders/(?P<id>\\d+)/edit'",
                    "'/accounting/supplier-invoices/(?P<id>\\d+)/edit'",
                    "if ( $total <= 0 && ! empty( $p['lines'] ) )",
                )),
                encoding="utf-8",
            )
            (plugin / "assets/css/14-table-holders-legacy-colors.css").write_text(
                "Stockland ERP 16.2.18 — Management Intelligence responsive workspace.",
                encoding="utf-8",
            )
            result = BUILDER.validate_exact_anchor_build(plugin, BOOTSTRAP_ANCHOR)
            self.assertEqual("PASS", result["status"])
            self.assertGreaterEqual(result["checks_passed"], 12)

    def test_activation_settings_read_guard_is_added_before_query(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = Path(directory)
            (plugin / "includes").mkdir(parents=True)
            db = plugin / "includes/class-stockland-db.php"
            db.write_text(
                "public static function get_setting( $key, $fallback = null ) {\\n"
                "\\t\\tglobal $wpdb;\\n"
                "\\t\\t$table = self::table( 'settings' );\\n"
                "\\t\\t$value = self::read_var(\\n"
                "\\t\\t\\t$wpdb->prepare( 'SELECT setting_value FROM %i WHERE setting_key = %s', $table, $key )\\n"
                "\\t\\t);\\n"
                "\\t\\treturn null !== $value ? $value : $fallback;\\n"
                "}\\n",
                encoding="utf-8",
            )
            result = BUILDER.apply_activation_schema_read_guard(plugin)
            packaged = db.read_text(encoding="utf-8")
            self.assertEqual("PASS", result["status"])
            self.assertLess(packaged.index("self::table_exists( $table )"), packaged.index("self::read_var("))
            self.assertEqual(1, packaged.count("self::table_exists( $table )"))

    def test_packaged_mcp_gateway_passes_protocol_contract(self):
        source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
        evidence = BUILDER.validate_mcp_protocol_2026_07_28(source)
        self.assertEqual("PASS", evidence["status"])
        self.assertEqual("2026-07-28", evidence["protocol_version"])
        self.assertEqual(4, evidence["complete_result_branches"])

    def test_mcp_discovery_anchor_drift_fails_closed(self):
        source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
        drifted = source.replace("if ( 'server/discover' === $rpc_method )", "if ( 'server/discovery-drift' === $rpc_method )", 1)
        self.assertNotEqual(source, drifted)
        with self.assertRaisesRegex(BUILDER.BuildError, "server/discover anchor must occur exactly"):
            BUILDER.validate_mcp_protocol_2026_07_28(drifted)

    def test_duplicate_bootstrap_include_fails_build_time_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            plugin = Path(directory)
            (plugin / "includes/rest").mkdir(parents=True)
            (plugin / "assets/css").mkdir(parents=True)
            (plugin / BUILDER.EXPECTED_PLUGIN).write_text(
                "\n".join((BOOTSTRAP_ANCHOR, GATEWAY, GATEWAY, DEVELOPER, AUTOMATION, BRAND, FRONTEND)),
                encoding="utf-8",
            )
            (plugin / "includes/rest/class-rest-app.php").write_text(
                "\n".join((
                    "'/app/brand/logo'",
                    "public function brand_logo_upload(",
                    "public function brand_logo_reset(",
                    "Stockland_Brand::payload()",
                    "Stockland_Brand::payload()",
                )),
                encoding="utf-8",
            )
            (plugin / "assets/app.js").write_text(
                "id:'sapphire'\nid:'orange'\nid:'purple'\nid:'leaf'\nfunction applySlTheme(",
                encoding="utf-8",
            )
            (plugin / "assets/css/14-table-holders-legacy-colors.css").write_text(
                "Stockland ERP 16.2.18 — Management Intelligence responsive workspace.",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(BUILDER.BuildError, "Agent Gateway include"):
                BUILDER.validate_exact_anchor_build(plugin, BOOTSTRAP_ANCHOR)


if __name__ == "__main__":
    unittest.main(verbosity=2)
