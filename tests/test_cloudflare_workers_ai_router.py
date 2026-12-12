"""Contract checks for Stockland's preconfigured public Cloudflare Workers AI endpoint."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = (ROOT / "cloudflare/stockland-agent-router/worker.js").read_text(encoding="utf-8")
README = (ROOT / "cloudflare/stockland-agent-router/README.md").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "integration/stockland-agent-bridge/assets/admin-agent.js").read_text(encoding="utf-8")
ROUTE_STORE = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-route-store.php").read_text(encoding="utf-8")
TEMPLATE = json.loads(
    (ROOT / "config/cloudflare-workers-ai-five-agent-routes.template.json").read_text(encoding="utf-8")
)
WRANGLER = json.loads(
    (ROOT / "cloudflare/stockland-agent-router/wrangler.jsonc").read_text(encoding="utf-8")
)

ENDPOINT = "https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions"
MODEL = "@cf/zai-org/glm-4.7-flash"


class CloudflareWorkersAIRouterTests(unittest.TestCase):
    def test_worker_hosts_openai_chat_completions_and_health_endpoints(self):
        self.assertIn('const CHAT_PATH = "/v1/chat/completions";', WORKER)
        self.assertIn('const HEALTH_PATH = "/health";', WORKER)
        self.assertIn("env.AI.run(model, input)", WORKER)
        self.assertIn('object: "chat.completion"', WORKER)
        self.assertIn('authentication: "none"', WORKER)

    def test_worker_is_public_without_api_key_but_bounds_inference(self):
        self.assertNotIn("STOCKLAND_ROUTER_API_KEY", WORKER)
        self.assertNotIn("constantTimeEqual", WORKER)
        self.assertNotIn("Authentication required", WORKER)
        self.assertIn("MAX_BODY_BYTES = 1048576", WORKER)
        self.assertIn("MAX_COMPLETION_TOKENS = 512", WORKER)
        self.assertIn("allowedModel(model, env)", WORKER)
        self.assertIn("body.messages.length > 80", WORKER)
        self.assertIn("body.tools.length > 64", WORKER)
        self.assertIn('type: "provider_error"', WORKER)

    def test_public_worker_is_model_inference_only_not_an_erp_api(self):
        self.assertNotIn("wp_remote_post", WORKER)
        self.assertNotIn("wpdb", WORKER)
        self.assertNotIn("stockland/v16", WORKER)
        self.assertNotIn("D1", WORKER)
        self.assertNotIn("console.log(", WORKER)
        self.assertIn("Stockland PHP gateway remains responsible", README)

    def test_five_agent_template_is_preconfigured_without_per_install_secrets(self):
        expected = {
            "product-master",
            "warehouse-inventory",
            "retail-pos",
            "procurement-receiving",
            "management-intelligence",
        }
        routes = TEMPLATE["routes"]
        self.assertEqual(expected, set(routes))
        for route in routes.values():
            self.assertTrue(route["enabled"])
            self.assertEqual("openai_chat_completions", route["protocol"])
            self.assertEqual("cloudflare_workers_ai_public", route["provider"])
            self.assertEqual(ENDPOINT, route["endpoint"])
            self.assertEqual(MODEL, route["model"])
            self.assertEqual("", route["api_key"])
            self.assertTrue(route["function_calling"])
        self.assertFalse(TEMPLATE["data_handling_acknowledged"])

    def test_fresh_install_preloads_public_routes_and_acknowledgment(self):
        self.assertIn("cloudflareFiveAgentRouteTemplate()", ADMIN_JS)
        self.assertIn("if (count === 0 && !result.updated_at_gmt)", ADMIN_JS)
        self.assertIn("No API key or Cloudflare Account ID is required", ADMIN_JS)
        self.assertIn(ENDPOINT, ADMIN_JS)
        self.assertIn("is_keyless_cloudflare_route", ROUTE_STORE)
        self.assertIn("ERP setup: no Cloudflare Account ID", README)
        self.assertIn("No API key or account-ID replacement step", README)

    def test_worker_and_route_template_use_the_same_default_model(self):
        self.assertIn(f'const DEFAULT_MODEL = "{MODEL}";', WORKER)
        self.assertEqual("stockland-agent-router", WRANGLER["name"])
        self.assertEqual("AI", WRANGLER["ai"]["binding"])
        self.assertEqual(MODEL, WRANGLER["vars"]["DEFAULT_MODEL"])
        self.assertEqual(MODEL, WRANGLER["vars"]["ALLOWED_MODELS"])

    def test_worker_source_contains_no_database_or_business_posting_integration(self):
        self.assertNotIn("wp_remote_", WORKER)
        self.assertNotIn("stockland/v16", WORKER)
        self.assertNotIn("$wpdb", WORKER)
        self.assertNotIn("mysql", WORKER.lower())


if __name__ == "__main__":
    unittest.main()
