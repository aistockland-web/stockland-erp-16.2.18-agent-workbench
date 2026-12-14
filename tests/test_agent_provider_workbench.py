"""Contract checks for the real five-agent provider integration and ERP theme fix."""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "integration/stockland-agent-bridge"
BUILDER = ROOT / "scripts/build/build-integrated-agent-upgrade.py"


class RealAgentProviderAndThemeContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = (BRIDGE / "class-stockland-agent-provider-store.php").read_text(encoding="utf-8")
        cls.adapter = (BRIDGE / "class-stockland-agent-openrouter-provider.php").read_text(encoding="utf-8")
        cls.openai = (BRIDGE / "class-stockland-agent-openai-provider.php").read_text(encoding="utf-8")
        cls.provider_config = (BRIDGE / "class-stockland-agent-provider-config.php").read_text(encoding="utf-8")
        cls.document_library = (BRIDGE / "class-stockland-agent-document-library.php").read_text(encoding="utf-8")
        cls.gateway = (BRIDGE / "class-stockland-agent-gateway.php").read_text(encoding="utf-8")
        cls.admin = (BRIDGE / "class-stockland-developer-agent-admin.php").read_text(encoding="utf-8")
        cls.admin_js = (BRIDGE / "assets/admin-agent.js").read_text(encoding="utf-8")
        cls.admin_css = (BRIDGE / "assets/admin-agent.css").read_text(encoding="utf-8")
        cls.theme_css = (BRIDGE / "assets/stockland-theme-overrides.css").read_text(encoding="utf-8")
        cls.providers = json.loads((ROOT / "config/providers.json").read_text(encoding="utf-8"))
        cls.profiles = json.loads((ROOT / "config/operational-agent-defaults.json").read_text(encoding="utf-8"))["profiles"]
        cls.builder = BUILDER.read_text(encoding="utf-8")

    def test_owner_key_is_encrypted_and_never_returned(self):
        self.assertIn("const OPTION = 'stockland_agent_provider_settings';", self.provider_config)
        self.assertIn("const OPTION = 'stockland_agent_provider_settings_v1';", self.store)
        self.assertIn("openssl_encrypt", self.store)
        self.assertIn("aes-256-gcm", self.store)
        self.assertIn("api_key_encrypted", self.store)
        self.assertIn("STOCKLAND_OPENROUTER_API_KEY", self.store)
        public = self.store.split("public static function public_config()", 1)[1].split("public static function save", 1)[0]
        self.assertNotIn("'api_key' =>", public)
        self.assertNotIn("'api_key_encrypted' =>", public)
        self.assertIn("data_handling_acknowledged", public)
        self.assertNotIn("'updated_by' =>", public)
        self.assertIn("STOCKLAND_PROVIDER_CONNECTION_OK", self.store)
        self.assertIn("strpos( $content, $expected_marker )", self.store)
        self.assertIn("stockland_provider_test_agent_invalid", self.store)

    def test_free_models_are_enforced_and_paid_fallback_is_disabled(self):
        self.assertIn("openrouter/free", self.store)
        self.assertIn(":free", self.store)
        self.assertIn("stockland_provider_model_not_free", self.store)
        self.assertIn("'allow_fallbacks' => false", self.adapter)
        provider = next(item for item in self.providers["providers"] if item["id"] == "openrouter_free")
        self.assertTrue(provider["no_paid_fallbacks"])

    def test_five_roles_have_distinct_real_erp_work_scopes(self):
        roles_by_id = {profile["id"]: set(profile["roles"]) for profile in self.profiles}
        self.assertIn("sales_employee", roles_by_id["retail-pos"])
        self.assertIn("branch_manager", roles_by_id["retail-pos"])
        registry_store = (BRIDGE / "class-stockland-agent-registry-store.php").read_text(encoding="utf-8")
        self.assertIn("0 === (int) $validated['revision']", registry_store)
        self.assertIn("empty( $registry['updated_by'] )", registry_store)
        by_id = {profile["id"]: set(profile["capabilities"]) for profile in self.profiles}
        self.assertEqual(
            set(by_id),
            {"product-master", "warehouse-inventory", "retail-pos", "procurement-receiving", "management-intelligence"},
        )
        self.assertIn("stockland_product_search", by_id["product-master"])
        self.assertIn("stockland_inventory_get_stock", by_id["warehouse-inventory"])
        self.assertIn("stockland_pos_list_import_jobs", by_id["retail-pos"])
        self.assertIn("stockland_purchase_order_prepare_receive", by_id["procurement-receiving"])
        self.assertIn("stockland_management_dashboard", by_id["management-intelligence"])
        self.assertNotIn("stockland_purchase_order_prepare_approve", by_id["management-intelligence"])

    def test_document_worker_renews_lease_around_expensive_phases(self):
        self.assertIn("$context['renew_lease']", self.document_library)
        self.assertIn("lost its lease after decrypting", self.document_library)
        self.assertIn("lost its lease after extracting", self.document_library)
        self.assertIn("lost its lease before committing", self.document_library)
        self.assertIn("idempotent queue retry will reconcile it", self.document_library)
        self.assertLess(
            self.document_library.index("lost its lease before committing"),
            self.document_library.index("$wpdb->query( 'START TRANSACTION' )"),
        )
        self.assertLess(
            self.document_library.index("$wpdb->query( 'COMMIT' )"),
            self.document_library.index("idempotent queue retry will reconcile it"),
        )

    def test_original_provider_settings_api_and_new_openrouter_store_coexist(self):
        self.assertIn("public static function save_settings( $input )", self.provider_config)
        self.assertIn("public static function settings_view()", self.provider_config)
        self.assertIn("Stockland_Agent_Provider_Store::ready()", self.provider_config)
        self.assertIn("'openrouter' => 'Stockland_Agent_OpenRouter_Provider'", self.provider_config)
        self.assertIn("public static function save( $input, $user_id )", self.store)
        self.assertIn("public static function test_connection(", self.store)

    def test_all_cloud_provider_requests_use_one_safe_redirect_free_transport(self):
        self.assertIn("public static function remote_post( $url, $args = array() )", self.provider_config)
        self.assertIn("$url = self::safe_endpoint( $url )", self.provider_config)
        self.assertIn("wp_safe_remote_post( $url, $args )", self.provider_config)
        self.assertIn("$args['redirection'] = 0", self.provider_config)
        self.assertIn("$args['reject_unsafe_urls'] = true", self.provider_config)
        self.assertIn("'stockland_provider_destination_rejected'", self.provider_config)
        self.assertIn("'stockland_provider_safe_http_unavailable'", self.provider_config)
        self.assertIn("'https://openrouter.ai/api/v1/chat/completions' === $url", self.provider_config)
        self.assertEqual(3, self.openai.count("Stockland_Agent_Provider_Config::remote_post("))
        self.assertNotIn("wp_remote_post(", self.openai)
        self.assertEqual(1, self.adapter.count("Stockland_Agent_Provider_Config::remote_post("))
        self.assertNotIn("wp_remote_post(", self.adapter)

    def test_each_chat_uses_agent_model_and_same_permissioned_erp_gateway(self):
        self.assertIn("'openrouter' => 'Stockland_Agent_OpenRouter_Provider'", self.provider_config)
        self.assertIn("Stockland_Agent_Provider_Config::make_adapter( $this, $agent, $attachments )", self.gateway)
        self.assertIn("Stockland_Agent_Route_Store::route_for_agent", self.provider_config)
        self.assertIn("$this->gateway->invoke_capability( $name, $args )", self.adapter)
        self.assertIn("Stockland_Agent_Observability::begin_tool_call", self.gateway)
        self.assertIn("Stockland_Agent_Capability_Rate_Limiter::consume", self.gateway)
        self.assertIn("capability_tier_allows_agent", self.gateway)
        self.assertIn("model_for_agent( $this->agent_id )", self.adapter)

    def test_owner_configuration_room_is_reachable_inside_erp_frontend(self):
        self.assertIn("/configuration/providers", self.admin)
        self.assertIn("/configuration/providers/test", self.admin)
        self.assertIn("is_ssl()", self.admin)
        self.assertIn("stockland_provider_https_required", self.admin)
        self.assertIn("slAgentProviderApiKey", self.admin)
        self.assertIn("slAgentProviderSave", self.admin)
        self.assertIn("data-providers-url", self.admin)
        self.assertIn("slOpenAgentConfigurationMain", self.admin_js)
        self.assertIn("AI Agents & Configuration", self.admin_js)
        self.assertIn("loadProviderConfiguration", self.admin_js)
        self.assertIn("testProviderConnection", self.admin_js)
        self.assertIn("['warehouse-inventory', 'Warehouse & Inventory']", self.admin_js)
        self.assertIn("LIVE MODEL ASSIGNMENT TESTS", self.admin_js)
        self.assertIn("Credential saved", self.admin_js)
        self.assertNotIn("Connected · OpenRouter free models", self.admin_js)

    def test_provider_room_is_a_real_editable_optional_provider_selector(self):
        self.assertIn('option value="cloudflare_gateway" selected', self.admin)
        self.assertIn('option value="openai_responses"', self.admin)
        self.assertIn('id="slAgentProviderRoutesOpenAITemplate"', self.admin)
        self.assertIn('option value="stockland_router"', self.admin)
        self.assertIn('option value="openrouter"', self.admin)
        self.assertIn('option value="anthropic"', self.admin)
        self.assertIn('option value="custom"', self.admin)
        self.assertIn('type="url" id="slAgentQuickEndpoint"', self.admin)
        self.assertIn('id="slAgentQuickAccount"', self.admin)
        self.assertIn('id="slAgentQuickGateway"', self.admin)
        self.assertIn('<details class="sl-agent-advanced-routes"', self.admin)
        legacy_open = self.admin.index('id="slAgentLegacySharedProvider"')
        legacy_close = self.admin.index("</details>", legacy_open)
        five_routes = self.admin.index('id="slAgentProviderRoutes"')
        self.assertLess(legacy_close, five_routes, "legacy shared OpenRouter fallback must close before the visible five-agent provider room")
        quick_setup = self.admin.index('id="slAgentQuickConnect"')
        self.assertGreater(quick_setup, five_routes, "guided first-time setup must stay inside the visible five-agent section")
        self.assertNotIn('id="slAgentQuickGenerate"', self.admin)
        self.assertNotIn('/:account/', self.admin)
        self.assertIn("function quickConnectFiveAgents()", self.admin_js)
        self.assertIn("endpoint: endpoint", self.admin_js)
        self.assertIn("cloudflareRestEndpoint", self.admin_js)
        self.assertIn("quickSavedRouteConfig", self.admin_js)
        self.assertIn("enabledMap ? !!enabledMap[id] : false", self.admin_js)
        self.assertIn("cfg.providerRoutesTestUrl", self.admin_js)
        self.assertIn("openaiFiveAgentRouteTemplate", self.admin_js)
        self.assertIn("sharedOpenAIReady", self.admin_js)
        self.assertIn("only passed specialists will be enabled", self.admin_js)
        self.assertIn("Cloudflare is the prefilled option, not a requirement", self.admin)

    def test_cloudflare_gateway_rest_uses_gateway_id_header_and_can_be_tested_disabled(self):
        route_store = (BRIDGE / "class-stockland-agent-route-store.php").read_text(encoding="utf-8")
        self.assertIn("route_for_agent( $agent_id, false )", route_store)
        self.assertIn("route_for_agent( $agent_id, false )", route_store.split("public static function endpoint_allowed", 1)[1])
        self.assertIn("'cf-aig-gateway-id'", route_store)
        self.assertIn("'Authorization' => 'Bearer ' . $route['api_key']", route_store)
        self.assertIn("cloudflare_ai_gateway_rest", route_store)
        self.assertIn("openai_responses", route_store)
        self.assertIn("resolved_route_secret", route_store)
        self.assertIn("previous_route_matches", route_store)
        self.assertIn("gateway_id", route_store)
        self.assertIn("credentialed_agent_count", route_store)
        self.assertIn("'cf-aig-gateway-id'", self.adapter)
        self.assertIn("'Authorization' => 'Bearer ' . $key", self.adapter)
        schema = json.loads((ROOT / "config/agent-provider-routes.schema.json").read_text(encoding="utf-8"))
        definitions = schema["properties"]["routes"]["properties"]
        for route in definitions.values():
            self.assertIn("auth_mode", route["properties"])
            self.assertIn("openai_responses", route["properties"]["protocol"]["enum"])
            self.assertTrue({"bearer", "cloudflare_ai_gateway", "cloudflare_ai_gateway_rest", "anthropic"}.issubset(
                set(route["properties"]["auth_mode"]["enum"])
            ))
            self.assertIn("gateway_id", route["properties"])
        template = json.loads((ROOT / "config/cloudflare-workers-ai-five-agent-routes.template.json").read_text(encoding="utf-8"))
        self.assertFalse(template["data_handling_acknowledged"])
        for route in template["routes"].values():
            self.assertFalse(route["enabled"])
            self.assertEqual("cloudflare_ai_gateway_rest", route["auth_mode"])
            self.assertTrue(route["endpoint"].startswith("https://api.cloudflare.com/client/v4/accounts/"))
            self.assertEqual("default", route["gateway_id"])
            self.assertEqual("@cf/meta/llama-3.3-70b-instruct-fp8-fast", route["model"])
            self.assertEqual("", route["api_key"])

    def test_openai_responses_five_agent_multimodel_template_uses_shared_credential(self):
        template = json.loads((ROOT / "config/openai-five-agent-multimodel-routes.template.json").read_text(encoding="utf-8"))
        self.assertFalse(template["data_handling_acknowledged"])
        self.assertEqual(5, len(template["routes"]))
        models = set()
        for agent_id, route in template["routes"].items():
            self.assertFalse(route["enabled"])
            self.assertEqual("openai_responses", route["provider"])
            self.assertEqual("openai_responses", route["protocol"])
            self.assertEqual("bearer", route["auth_mode"])
            self.assertEqual("https://api.openai.com/v1/responses", route["endpoint"])
            self.assertTrue(route["function_calling"])
            self.assertEqual("", route["api_key"])
            models.add(route["model"])
        self.assertEqual(
            {
                "product-master": "gpt-6.2-sol",
                "warehouse-inventory": "gpt-6-luna",
                "retail-pos": "gpt-6.1-terra",
                "procurement-receiving": "gpt-6.2-sol",
                "management-intelligence": "gpt-6.3-astra",
            },
            {agent_id: route["model"] for agent_id, route in template["routes"].items()},
        )
        self.assertEqual(4, len(models))
        route_store = (BRIDGE / "class-stockland-agent-route-store.php").read_text(encoding="utf-8")
        provider_config = (BRIDGE / "class-stockland-agent-provider-config.php").read_text(encoding="utf-8")
        self.assertIn("private static function resolved_route_secret", route_store)
        self.assertIn("Stockland_Agent_Provider_Config::api_key()", route_store)
        self.assertIn("new Stockland_Agent_OpenAI_Responses_Provider( $gateway, $agent, $route )", provider_config)
        openai_provider = (BRIDGE / "class-stockland-agent-openai-provider.php").read_text(encoding="utf-8")
        self.assertIn("$this->route['model']", openai_provider)

    def test_installer_builder_guards_the_real_provider_setup_contract(self):
        self.assertIn("route_for_agent( $agent_id, false )", self.builder)
        self.assertIn("cf-aig-gateway-id", self.builder)
        self.assertIn("credentialed_agent_count", self.builder)
        self.assertIn("slAgentQuickEndpoint", self.builder)
        self.assertIn("slAgentQuickProvider", self.builder)
        self.assertIn("cloudflare_gateway", self.builder)
        self.assertIn("slAgentQuickGenerate", self.builder)
        self.assertIn("build-time exact-anchor validation", self.builder.lower())

    def test_owner_room_visibility_uses_the_active_stockland_erp_profile(self):
        self.assertIn("Stockland_Authority::is_owner()", self.admin)
        self.assertIn("const ASSET_VERSION", self.admin)
        self.assertIn("self::ASSET_VERSION", self.admin)
        self.assertIn("data-stockland-agent-room-launcher", self.admin_js)
        self.assertIn("const topBar = appRoot && appRoot.querySelector('.sl-top');", self.admin_js)
        self.assertIn("function addNavLaunchers()", self.admin_js)
        self.assertIn("const observer = new MutationObserver(function () { addProfileLaunchers(); addNavLaunchers(); });", self.admin_js)
        self.assertIn("data-stockland-agent-room-launcher", self.admin_js)

    def test_admin_ui_handles_unreadable_responses_and_skips_hidden_polling(self):
        self.assertIn("unreadable response", self.admin_js)
        self.assertIn("activeWorkbenchView === 'developer'", self.admin_js)
        self.assertIn("!document.hidden", self.admin_js)

    def test_theme_switch_has_four_real_palettes(self):
        for palette in ("sapphire", "orange", "purple", "leaf"):
            self.assertIn(f"id:'{palette}'", self.builder)
            self.assertIn(f'data-sl-theme="{palette}"', self.theme_css)
        self.assertIn("slThemeOptions.find(item=>item.id===requested)", self.builder)
        self.assertNotIn("const palette=slThemeOptions[0]", self.builder)
        full_surface_tokens = (
            "--sl-bg", "--sl-canvas", "--sl-paper", "--sl-panel", "--sl-panel-soft",
            "--sl-field-bg", "--sl-surface", "--sl-ink", "--sl-text", "--sl-muted",
            "--sl-line", "--sl-line-strong", "--sl-cobalt", "--sl-cobalt-2",
            "--sl-teal", "--sl-navy", "--sl-accent", "--sl-accent-soft", "--sl-info-soft",
        )
        for palette in ("sapphire", "orange", "purple", "leaf"):
            marker = f'html[data-sl-theme="{palette}"],body[data-sl-theme="{palette}"]'
            block = self.theme_css.split(marker, 1)[1].split("}", 1)[0]
            for token in full_surface_tokens:
                self.assertIn(token, block, f"{palette} must override the full workspace token {token}")
        for selector in (
            "#stockland-app .sl-sidebar", "#stockland-app .sl-top",
            "#stockland-app .sl-panel", "#stockland-app .sl-card",
            "#stockland-app .sl-block-head", "#stockland-app .sl-hero",
            "#stockland-app .sl-table th", "#stockland-app .sl-table tbody tr:nth-child(even) td",
            "#stockland-app .sl-table tbody tr:hover td", "#stockland-app .sl-field input",
            "#stockland-app #hrPage .sl-hrlc-section-summary", "#stockland-app #hrPage .sl-hrlc-resource-editor>header",
            "body .sl-overlay .sl-drawer", "body .sl-overlay .sl-payroll-editor",
            ".sl-command", ".sl-theme-panel",
        ):
            self.assertIn(selector, self.theme_css, f"full theme surface is missing: {selector}")

    def test_builder_enqueues_and_precaches_the_theme_css(self):
        self.assertIn("assets/stockland-theme-overrides.css", self.builder)
        self.assertIn("wp_enqueue_style", self.builder)
        self.assertIn("versioned_and_precached", self.builder)

    def test_theme_patcher_works_with_existing_standalone_erp_frontend(self):
        spec = importlib.util.spec_from_file_location("stockland_integrated_builder", BUILDER)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "assets").mkdir()
            (root / "includes").mkdir()
            (root / "assets/app.js").write_text(
                "const slThemeOptions=[{id:'sapphire',name:'Stockland Sapphire',desc:'Official navy + cobalt',color:'#295ff3',navy:'#0b1730'}];\n"
                "function applySlTheme(theme,notify=false){const palette=slThemeOptions[0];const allowed=palette.id;document.body.setAttribute('data-sl-theme',allowed);document.documentElement.setAttribute('data-sl-theme',allowed);document.querySelectorAll('meta[name=\"theme-color\"]').forEach(m=>m.setAttribute('content',palette.color));try{localStorage.setItem('stockland_erp_theme',allowed)}catch(_e){}if(notify)toast('Appearance updated: '+palette.name)}\n"
                "try{applySlTheme(localStorage.getItem('stockland_erp_theme')||'sapphire',false)}catch(_e){applySlTheme('sapphire',false)}\n"
                "function openThemePicker(){}",
                encoding="utf-8",
            )
            (root / "assets/stockland-theme-overrides.css").write_text(
                'html[data-sl-theme="sapphire"]{--sl-cobalt:#295ff3}', encoding="utf-8"
            )
            (root / "includes/class-stockland-frontend.php").write_text(
                "wp_enqueue_script( 'stockland-app', self::asset_url( 'assets/app.js' ), array(), self::asset_version( 'assets/app.js' ), true );\n"
                "$assets = array( self::asset_url( 'assets/app.min.css' ), );\n"
                "$cache_ver = self::asset_version( 'assets/app.min.css' ) . '-' . self::asset_version( 'assets/pwa.js' );",
                encoding="utf-8",
            )
            outcome = module.apply_stockland_workspace_themes(root)
            self.assertEqual("PASS", outcome["status"])
            patched_app = (root / "assets/app.js").read_text(encoding="utf-8")
            patched_frontend = (root / "includes/class-stockland-frontend.php").read_text(encoding="utf-8")
            self.assertIn("slThemeOptions.find(item=>item.id===requested)", patched_app)
            self.assertNotIn("const palette=slThemeOptions[0]", patched_app)
            self.assertIn("wp_enqueue_style(", patched_frontend)
            self.assertIn("stockland-theme-overrides.css", patched_frontend)
            self.assertIn("assets/stockland-theme-overrides.css", patched_frontend)

    def test_browser_e2e_covers_agent_runtime_tools_and_owner_room_entry(self):
        browser = (ROOT / "scripts/qa/browser/agent-assistant-e2e.js").read_text(encoding="utf-8")
        self.assertIn("Owner opens the Agent Configuration Room from the ERP sidebar and from the panel gear", browser)
        self.assertIn("All five specialist agents can receive a safe read-only activity", browser)
        self.assertIn("Owner provider connection test reaches the configured provider", browser)
        self.assertIn("slAgentToolsDrawer", browser)
        self.assertIn("Floating inbox fits a narrow phone viewport with every control reachable", browser)
        self.assertIn("No uncaught browser JavaScript errors", browser)

    def test_admin_css_contains_visible_launcher_and_provider_controls(self):
        self.assertIn(".sl-agent-provider-models", self.admin_css)
        self.assertIn(".sl-agent-room-header-button", self.admin_css)
        self.assertIn('html[data-sl-theme="sapphire"]', self.theme_css)


    def test_cloud_provider_requests_reject_unsafe_destinations(self):
        for source in (self.openai, self.adapter, self.store, self.admin):
            self.assertIn("'reject_unsafe_urls' => true", source)
            self.assertIn("'redirection' => 0", source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
