"""Guard the authenticated agent context and rate limit for voice tool calls."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
GATEWAY = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(
    encoding="utf-8"
)


def voice_tool_method() -> str:
    start = GATEWAY.index("public function voice_tool(")
    end = GATEWAY.index("\n\t/** Return only the current user's last ten non-posting workflow briefs.", start)
    return GATEWAY[start:end]


class VoiceToolSessionContracts(unittest.TestCase):
    def test_voice_tool_applies_the_per_user_rate_limit(self):
        method = voice_tool_method()
        self.assertIn("$this->consume_rate_limit()", method)
        self.assertIn("'stockland_agent_rate_limited'", method)
        self.assertIn("'status' => 429", method)

    def test_voice_tool_binds_and_clears_the_resolved_agent_context(self):
        method = voice_tool_method()
        bind_agent = method.index("$this->active_agent = $agent;")
        bind_request = method.index("$this->active_request_id = wp_generate_uuid4();")
        dispatch = method.index("$this->invoke_capability( $name, $args )")
        cleanup = method.index("finally {", dispatch)
        clear_agent = method.index("$this->active_agent = null;", cleanup)
        clear_request = method.index("$this->active_request_id = '';", cleanup)
        self.assertLess(bind_agent, dispatch)
        self.assertLess(bind_request, dispatch)
        self.assertLess(dispatch, cleanup)
        self.assertLess(cleanup, clear_agent)
        self.assertLess(clear_agent, clear_request)

    def test_voice_tool_does_not_skip_the_shared_capability_dispatcher(self):
        method = voice_tool_method()
        self.assertIn("$this->capability_tier_allows_agent", method)
        self.assertIn("$this->tool_allowed( $name )", method)
        self.assertIn("$this->invoke_capability( $name, $args )", method)


if __name__ == "__main__":
    unittest.main(verbosity=2)
