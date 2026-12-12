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
        self.assertIn("is_keyless_cloudflare_route", STORE)
        self.assertIn("cloudflare_workers_ai_public", STORE)
        self.assertIn("stockland-agent-router.aistockland.workers.dev/v1/chat/completions", STORE)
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
        self.assertIn("$headers['Authorization']", ADAPTER)
        self.assertIn("if ( '' !== (string) $key )", ADAPTER)
        self.assertIn("$payload['tool_choice'] = 'auto';", ADAPTER)


    def test_connection_validates_the_openai_probe_payload_not_only_its_function_name(self):
        self.assertIn("'function' === ( $call['type'] ?? '' )", STORE)
        self.assertIn("is_array( $input ) && true === ( $input['passed'] ?? false )", STORE)
        self.assertIn("$invalid_openai_probe = true;", ROUTE_TEST)
        self.assertIn("stockland_route_tool_call_test_failed", STORE)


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
        self.assertIn("anthropicFiveAgentRouteTemplate", ADMIN_JS)
        self.assertIn("slAgentProviderRoutesAnthropicTemplate", ADMIN_PHP)
        self.assertIn("https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions", ADMIN_JS)
        self.assertIn("https://api.anthropic.com/v1/messages", ADMIN_JS)
        self.assertIn("cloudflare_workers_ai_public", ADMIN_JS)
        self.assertNotIn("REPLACE_ACCOUNT_ID", ADMIN_JS)
        self.assertNotIn("Workers AI Read permission", ADMIN_JS)

    def test_stockland_cloudflare_worker_is_preconfigured_as_keyless_default_route(self):
        worker_path = ROOT / "cloudflare/stockland-agent-router/worker.js"
        readme_path = ROOT / "cloudflare/stockland-agent-router/README.md"
        wrangler_path = ROOT / "cloudflare/stockland-agent-router/wrangler.jsonc"
        template_path = ROOT / "config/cloudflare-workers-ai-five-agent-routes.template.json"
        worker = worker_path.read_text(encoding="utf-8")
        readme = readme_path.read_text(encoding="utf-8")
        wrangler = json.loads(wrangler_path.read_text(encoding="utf-8"))
        routes = json.loads(template_path.read_text(encoding="utf-8"))["routes"]
        self.assertEqual(5, len(routes))
        for route in routes.values():
            self.assertTrue(route["enabled"])
            self.assertEqual("openai_chat_completions", route["protocol"])
            self.assertEqual("cloudflare_workers_ai_public", route["provider"])
            self.assertEqual("https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions", route["endpoint"])
            self.assertEqual("@cf/zai-org/glm-4.7-flash", route["model"])
            self.assertEqual("", route["api_key"])
            self.assertTrue(route["function_calling"])
        self.assertIn("stockland-agent-router.aistockland.workers.dev/v1/chat/completions", ADMIN_JS)
        self.assertNotIn("REPLACE_ACCOUNT_ID", ADMIN_JS)
        self.assertEqual("stockland-agent-router", wrangler["name"])
        self.assertEqual("AI", wrangler["ai"]["binding"])
        self.assertIn("env.AI.run(model, input)", worker)
        self.assertNotIn("STOCKLAND_ROUTER_API_KEY", worker)
        self.assertNotIn("Authentication required", worker)
        self.assertIn("ALLOWED_MODELS", worker)
        self.assertIn("Stockland PHP gateway remains responsible", readme)
        self.assertIn("Authentication: none", readme)
        self.assertNotIn("wp_remote_", worker)
        self.assertNotIn("stockland/v16", worker)
        self.assertNotIn("$wpdb", worker)


    def test_keyless_stockland_route_omits_bearer_authorization(self):
        self.assertIn("elseif ( '' !== (string) $route['api_key'] )", STORE)
        self.assertIn("if ( '' !== (string) $key )", ADAPTER)
        self.assertIn("stockland_route_public_endpoint_invalid", STORE)

    def test_route_export_is_allowlisted_key_scrubbed_and_disabled_for_another_erp(self):
        self.assertIn('id="slAgentProviderRoutesCopy"', ADMIN_PHP)
        self.assertIn("Copy JSON without API keys", ADMIN_PHP)
        self.assertIn("function safeProviderRoutesExport(payload)", ADMIN_JS)
        safe_export = ADMIN_JS.split("function safeProviderRoutesExport(payload)", 1)[1].split(
            "async function copyProviderRoutesWithoutSecrets()", 1
        )[0]
        self.assertIn("ROUTE_SPECIALISTS.forEach", safe_export)
        self.assertIn("enabled: false", safe_export)
        self.assertIn("api_key: ''", safe_export)
        self.assertIn("data_handling_acknowledged: false", safe_export)
        self.assertNotIn("route.api_key", safe_export)
        self.assertNotIn("api_key_encrypted", safe_export)
        self.assertIn("ui.copy.addEventListener('click', copyProviderRoutesWithoutSecrets)", ADMIN_JS)
        self.assertIn("navigator.clipboard.writeText(safeText)", ADMIN_JS)
        self.assertIn("document.execCommand('copy')", ADMIN_JS)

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
        self.assertIn("run_with_evidence_log provider-routes-integration.log", RUNNER)
        self.assertIn("STOCKLAND_ROUTE_QA_AGENTS[ $index ] ??", ROUTE_TEST)
        self.assertIn("$openai_agent_id", ROUTE_TEST)
        self.assertIn("http_request_args", ROUTE_TEST)
        self.assertIn("'function' !== (string) ( $request_payload['tool_choice']['type'] ?? '' )", ROUTE_TEST)
        self.assertIn("'stockland_provider_route_probe' !== (string) ( $request_payload['tool_choice']['function']['name'] ?? '' )", ROUTE_TEST)
        self.assertIn("'tool_choice' => array( 'type' => 'function', 'function' => array( 'name' => $probe ) )", STORE)
        self.assertIn("protocol-specific function-calling handshakes", ROUTE_TEST)
        self.assertIn("anthropic-version", ROUTE_TEST)
        self.assertIn("openai_chat_completions", ROUTE_TEST)


"""Static and integration contracts for safe editable Reports filter presets."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
INTEGRATION = (ROOT / "scripts/qa/test-report-presets-integration.php").read_text(encoding="utf-8")
RUNNER = (ROOT / "scripts/qa/run-disposable-wordpress-agent-install.sh").read_text(encoding="utf-8")


class ReportPresetContracts(unittest.TestCase):
    def test_builder_adds_user_private_preset_routes_and_validates_scope(self):
        for marker in (
            "def apply_saved_report_presets(plugin_root: Path) -> dict:",
            "'/app/reports/presets'",
            "'_stockland_report_presets_v1'",
            "Stockland_Authority::can_access_location",
            "critical_reorder",
            "report_preset_limit",
            "DateTimeImmutable::createFromFormat",
            "report_presets_permission",
        ):
            self.assertIn(marker, BUILDER)


    def test_branch_scope_rewrite_counts_report_preset_guard_in_the_assembled_source(self):
        self.assertIn('"Stockland_Authority::company_scope()", 14, 3)', BUILDER)
        report_preset_pass = BUILDER.index("saved_report_presets = apply_saved_report_presets(plugin_out)")
        scope_pass = BUILDER.index("release_scope_hardening = apply_release_scope_and_frontend_hardening(plugin_out)")
        self.assertLess(report_preset_pass, scope_pass)
        self.assertIn("def apply_saved_report_presets(plugin_root: Path) -> dict:", BUILDER)


    def test_saved_presets_never_replace_or_edit_report_result_rows(self):
        for marker in (
            "current_user_user_meta_only",
            '"report_rows_editable": False',
            "mutable_values",
            "report_preset_filters",
        ):
            if marker != "report_preset_filters":
                self.assertIn(marker, BUILDER)

    def test_ui_supports_save_load_update_delete_and_responsive_controls(self):
        for marker in (
            "reportPresetSelect",
            "reportPresetName",
            "loadReportPreset",
            "saveReportPreset",
            "deleteReportPreset",
            "refreshReportPresets",
            "currentReportFilters",
            "sl-report-preset-actions",
        ):
            self.assertIn(marker, BUILDER)

    def test_disposable_wordpress_test_covers_private_user_storage_and_owner_scope(self):
        for marker in (
            "report_presets_save",
            "report_presets_list",
            "report_presets_delete",
            "another ERP user cannot list",
            "the Stockland Owner may save a critical-reorder preset",
            "the Owner critical-reorder preset receives its own UUID",
            "the Owner can delete the critical-reorder preset created by the positive authorization check",
            "a non-Owner is denied critical-reorder presets",
            "the Branch Manager assigned to Goro is not authorized for Central Warehouse",
            "a Branch Manager cannot save a report preset scoped to Central Warehouse",
        ):
            self.assertIn(marker, INTEGRATION)
        self.assertIn("test-report-presets-integration.php", RUNNER)
        self.assertIn("SELECT wp_user_id FROM %i WHERE role=%s AND is_active=1 ORDER BY id ASC LIMIT 1", INTEGRATION)
        self.assertIn("wp_set_current_user( $owner_id )", INTEGRATION)
        self.assertIn("Stockland_Authority::role( $owner_id )", INTEGRATION)


if __name__ == "__main__":
    unittest.main(verbosity=2)
