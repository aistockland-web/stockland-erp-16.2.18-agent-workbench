"""Contract checks for the optional, real Cloudflare Workers AI provider router."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER = (ROOT / "cloudflare/stockland-agent-router/worker.js").read_text(encoding="utf-8")
README = (ROOT / "cloudflare/stockland-agent-router/README.md").read_text(encoding="utf-8")
ADMIN_JS = (ROOT / "integration/stockland-agent-bridge/assets/admin-agent.js").read_text(encoding="utf-8")
TEMPLATE = json.loads(
    (ROOT / "config/cloudflare-workers-ai-five-agent-routes.template.json").read_text(encoding="utf-8")
)
WRANGLER = json.loads(
    (ROOT / "cloudflare/stockland-agent-router/wrangler.jsonc").read_text(encoding="utf-8")
)


class CloudflareWorkersAIRouterTests(unittest.TestCase):
    def test_worker_hosts_openai_chat_completions_and_health_endpoints(self):
        self.assertIn('const CHAT_PATH = "/v1/chat/completions";', WORKER)
        self.assertIn('const HEALTH_PATH = "/health";', WORKER)
        self.assertIn("env.AI.run(model, input)", WORKER)
        self.assertIn('object: "chat.completion"', WORKER)

    def test_worker_requires_a_secret_bearer_token_and_bounds_requests(self):
        self.assertIn("STOCKLAND_ROUTER_API_KEY", WORKER)
        self.assertIn("constantTimeEqual(suppliedKey, expectedKey)", WORKER)
        self.assertIn("MAX_BODY_BYTES", WORKER)
        self.assertIn("MAX_COMPLETION_TOKENS = 512", WORKER)
        self.assertIn("allowedModel(model, env)", WORKER)

    def test_worker_suppresses_reasoning_and_preserves_tool_calls_only(self):
        self.assertIn('input.reasoning_effort = "low";', WORKER)
        self.assertIn("enable_thinking: false", WORKER)
        self.assertIn("sourceMessage.tool_calls", WORKER)
        self.assertNotIn("reasoning_content:", WORKER)
        self.assertNotIn("console.log(", WORKER)

    def test_worker_does_not_connect_to_or_mutate_the_erp_database(self):
        self.assertNotIn("wp_remote_post", WORKER)
        self.assertNotIn("wpdb", WORKER)
        self.assertNotIn("stockland/v16", WORKER)
        self.assertIn("The ERP Gateway remains responsible", README)
        self.assertIn("does not connect to WordPress, the ERP database", README)

    def test_owner_route_template_has_all_five_separate_disabled_routes(self):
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
            self.assertFalse(route["enabled"])
            self.assertEqual("openai_chat_completions", route["protocol"])
            self.assertEqual("cloudflare_ai_gateway", route["provider"])
            self.assertEqual("cloudflare_ai_gateway_rest", route["auth_mode"])
            self.assertEqual("default", route["gateway_id"])
            self.assertEqual(
                "https://api.cloudflare.com/client/v4/accounts/e74b389577416bb02b84ee0027581ce9/ai/v1/chat/completions",
                route["endpoint"],
            )
            self.assertEqual("@cf/meta/llama-3.3-70b-instruct-fp8-fast", route["model"])
            self.assertEqual("", route["api_key"])
            self.assertTrue(route["function_calling"])

    def test_guided_cloudflare_rest_is_default_and_stockland_router_remains_optional(self):
        self.assertIn("cloudflareRestEndpoint", ADMIN_JS)
        self.assertIn("https://api.cloudflare.com/client/v4/accounts/", ADMIN_JS)
        self.assertIn("cloudflare_gateway", ADMIN_JS)
        self.assertIn("stockland_router", ADMIN_JS)
        self.assertIn("https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions", ADMIN_JS)
        self.assertNotIn("/:account/", ADMIN_JS)

    def test_wrangler_observability_matches_the_verified_host_configuration(self):
        observability = WRANGLER["observability"]
        self.assertTrue(observability["enabled"])
        self.assertEqual(1, observability["head_sampling_rate"])
        self.assertFalse(observability["redact_query_string"])
        self.assertTrue(observability["logs"]["enabled"])
        self.assertFalse(observability["logs"]["persist"])
        self.assertTrue(observability["logs"]["invocation_logs"])
        self.assertTrue(observability["traces"]["enabled"])
        self.assertTrue(observability["traces"]["persist"])
        self.assertEqual(0.1, observability["traces"]["head_sampling_rate"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
