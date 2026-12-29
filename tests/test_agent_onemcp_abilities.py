"""Static contracts for the native OneMCP / WordPress Abilities API bridge."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "integration/stockland-agent-bridge"
ABILITIES = (BRIDGE / "class-stockland-agent-onemcp-abilities.php").read_text(encoding="utf-8")
GATEWAY = (BRIDGE / "class-stockland-agent-gateway.php").read_text(encoding="utf-8")
ROUTES = (BRIDGE / "class-stockland-agent-route-store.php").read_text(encoding="utf-8")
BUILDER = (ROOT / "scripts/build/apply-agent-bridge.php").read_text(encoding="utf-8")
INTEGRATED_BUILDER = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
DOCS = (ROOT / "docs/operations/onemcp-stockland-erp-integration.md").read_text(encoding="utf-8")


class StocklandOneMCPContracts(unittest.TestCase):
    def test_bridge_registers_native_abilities_with_mcp_only_exposure(self):
        self.assertIn("wp_register_ability", ABILITIES)
        self.assertIn("wp_abilities_api_categories_init", ABILITIES)
        self.assertIn("wp_abilities_api_init", ABILITIES)
        self.assertIn("'public' => true", ABILITIES)
        self.assertIn("'show_in_rest' => false", ABILITIES)
        self.assertIn("'mcp' => array( 'public' => true, 'type' => 'tool' )", ABILITIES)
        for ability in (
            "search-products", "get-stock", "list-pos-import-jobs",
            "get-pos-import-job", "search-suppliers", "list-purchase-orders",
            "get-purchase-order", "search-private-documents",
            "get-management-dashboard",
        ):
            self.assertIn("'stockland-erp/" + ability + "'", ABILITIES)

    def test_business_tools_use_existing_role_branch_and_audit_guards(self):
        self.assertIn("can_invoke_external_ability", GATEWAY)
        self.assertIn("invoke_external_ability", GATEWAY)
        self.assertIn("'A0' !== ( $tool['risk'] ?? '' )", GATEWAY)
        self.assertIn("$this->tool_allowed( $name )", GATEWAY)
        self.assertIn("$this->invoke_capability( (string) $name, $arguments )", GATEWAY)
        self.assertIn("Stockland_Agent_Capability_Rate_Limiter::consume", GATEWAY)
        self.assertIn("Stockland_Agent_Observability::begin_tool_call", GATEWAY)
        self.assertIn("Stockland_Agent_Observability::finish_tool_call", GATEWAY)

    def test_owner_route_controls_do_not_accept_or_return_secrets(self):
        self.assertIn("Stockland_Authority::is_owner( get_current_user_id() )", ABILITIES)
        self.assertIn("get-agent-router-status", ABILITIES)
        self.assertIn("save-agent-router-draft", ABILITIES)
        self.assertIn("test-agent-router", ABILITIES)
        self.assertIn("activate-agent-router", ABILITIES)
        self.assertIn("disable-agent-router", ABILITIES)
        draft = ABILITIES.split("'stockland-erp/save-agent-router-draft'", 1)[1].split("'stockland-erp/test-agent-router'", 1)[0]
        self.assertNotIn("'api_key' =>", draft)
        self.assertNotIn("'token' =>", draft)
        self.assertIn("API keys are never accepted by MCP", ROUTES)
        self.assertIn("Stockland_Agent_Route_Store::test_connection", ABILITIES)

    def test_route_credentials_are_bound_to_one_agents_route_identity(self):
        self.assertIn("$previous_identity_matches", ROUTES)
        self.assertIn("$previous_identity_matches = (string) ( $previous['provider']", ROUTES)
        self.assertIn("public static function save_agent_draft", ROUTES)
        self.assertIn("public static function activate_agent_route", ROUTES)
        self.assertIn("public static function disable_agent_route", ROUTES)
        self.assertIn("$test = self::test_connection( $agent_id )", ROUTES)
        self.assertIn("if ( ! $previous_identity_matches )", ROUTES)
        self.assertIn("$unconfigured = ! $enabled && '' === $endpoint && '' === $model", ROUTES)

    def test_installer_copies_bridge_and_operations_guide(self):
        self.assertIn("class-stockland-agent-onemcp-abilities.php", BUILDER)
        self.assertIn("class-stockland-agent-route-store.php", BUILDER)
        self.assertIn("onemcp-stockland-erp-integration.md", BUILDER)
        self.assertIn('"class-stockland-agent-onemcp-abilities.php": plugin_out / "includes/class-stockland-agent-onemcp-abilities.php"', INTEGRATED_BUILDER)
        self.assertIn('archive_path("includes/class-stockland-agent-onemcp-abilities.php")', INTEGRATED_BUILDER)
        self.assertIn("docs/onemcp-stockland-erp-integration.md", INTEGRATED_BUILDER)
        self.assertIn("Packaged Stockland OneMCP bridge is missing", INTEGRATED_BUILDER)

    def test_docs_are_explicit_about_basic_auth_and_chatgpt_oauth_limit(self):
        self.assertIn("Application Password", DOCS)
        self.assertIn("OAuth 2.1", DOCS)
        self.assertIn("Free ChatGPT account", DOCS)
        self.assertIn("No keys or ciphertext", DOCS) if "No keys or ciphertext" in DOCS else self.assertIn("No key or ciphertext", DOCS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
