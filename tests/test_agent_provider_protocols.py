"""Regression contracts for independently configurable provider protocols."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "integration/stockland-agent-bridge"
STORE = (BRIDGE / "class-stockland-agent-route-store.php").read_text(encoding="utf-8")
ADAPTER = (BRIDGE / "class-stockland-agent-openrouter-provider.php").read_text(encoding="utf-8")
GATEWAY = (BRIDGE / "class-stockland-agent-gateway.php").read_text(encoding="utf-8")
ADMIN_JS = (BRIDGE / "assets/admin-agent.js").read_text(encoding="utf-8")
ADMIN_PHP = (BRIDGE / "class-stockland-developer-agent-admin.php").read_text(encoding="utf-8")
BUILDER = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
SCHEMA = json.loads((ROOT / "config/agent-provider-routes.schema.json").read_text(encoding="utf-8"))
ROUTE_TEST = (ROOT / "scripts/qa/test-agent-provider-routes-integration.php").read_text(encoding="utf-8")
RUNNER = (ROOT / "scripts/qa/run-disposable-wordpress-agent-install.sh").read_text(encoding="utf-8")


class AgentProviderProtocolTests(unittest.TestCase):
    def test_each_of_five_agents_has_an_explicit_replaceable_protocol(self):
        routes = SCHEMA["properties"]["routes"]["properties"]
        self.assertEqual(5, len(routes))
        for agent_id, definition in routes.items():
            protocol = definition["properties"]["protocol"]
            self.assertEqual(
                {"openai_chat_completions", "anthropic_messages"},
                set(protocol["enum"]),
                agent_id,
            )
            self.assertNotIn("api_key", definition.get("default", {}))

    def test_route_store_saves_and_exposes_protocol_without_exposing_keys(self):
        self.assertIn("'protocol'", STORE)
        self.assertIn("anthropic_messages", STORE)
        self.assertIn("openai_chat_completions", STORE)
        self.assertIn("api_key_encrypted", STORE)
        self.assertIn("public static function public_config(", STORE)
        self.assertIn("public static function route_for_agent(", STORE)
        self.assertIn("public static function endpoint_allowed(", STORE)

    def test_openai_compatible_and_anthropic_messages_use_distinct_wire_formats(self):
        self.assertIn("anthropic-version", STORE)
        self.assertIn("'x-api-key'", STORE)
        self.assertIn("anthropic_tool_calls", ADAPTER)
        self.assertIn("'type' => 'tool_result'", ADAPTER)
        self.assertIn("'tool_use_id'", ADAPTER)
        self.assertIn("anthropic_messages", ADAPTER)
        self.assertIn("'Authorization' => 'Bearer ' . $key", ADAPTER)
        self.assertIn("$payload['tool_choice'] = 'auto';", ADAPTER)

    def test_agent_route_is_resolved_after_stockland_user_authorization(self):
        self.assertIn("require_once __DIR__ . '/class-stockland-agent-route-store.php';", GATEWAY)
        self.assertIn("Stockland_Agent_Route_Store::ready_for_agent( $agent_id )", GATEWAY)
        self.assertIn("make_adapter( $this, $agent, $attachments )", GATEWAY)
        self.assertIn("stockland_agent_provider_endpoint_allowed", GATEWAY)
        self.assertIn("function resolve_agent_for_user", GATEWAY)

    def test_owner_room_exposes_route_protocol_and_encrypted_json_editor(self):
        self.assertIn("slAgentProviderRoutesJson", ADMIN_PHP)
        self.assertIn("/configuration/provider-routes/test", ADMIN_PHP)
        self.assertIn("current.protocol", ADMIN_JS)
        self.assertIn("anthropic_messages", ADMIN_JS)
        self.assertIn("cloudflareFiveAgentRouteTemplate", ADMIN_JS)

    def test_integrated_builder_packages_and_validates_the_route_adapter(self):
        for marker in (
            '"class-stockland-agent-route-store.php": plugin_out / "includes/class-stockland-agent-route-store.php"',
            "agent-provider-routes.schema.json",
            "anthropic_messages",
            "anthropic_tool_calls",
            "five independent encrypted provider routes",
        ):
            self.assertIn(marker, BUILDER)

    def test_real_wordpress_route_test_is_invoked_by_disposable_installer(self):
        self.assertIn("test-agent-provider-routes-integration.php", RUNNER)
        self.assertIn("http_request_args", ROUTE_TEST)
        self.assertIn("protocol-specific function-calling handshakes", ROUTE_TEST)
        self.assertIn("anthropic-version", ROUTE_TEST)
        self.assertIn("openai_chat_completions", ROUTE_TEST)


if __name__ == "__main__":
    unittest.main(verbosity=2)
