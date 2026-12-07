"""Contract coverage for per-capability rate limits and durable tool-call audit."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
CAPABILITY_FILE = ROOT / "config/capabilities.json"
SCHEMA_FILE = ROOT / "config/capability-contract.schema.json"
GATEWAY_FILE = ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php"
LIMITER_FILE = ROOT / "integration/stockland-agent-bridge/class-stockland-agent-capability-rate-limiter.php"
OBSERVABILITY_FILE = ROOT / "integration/stockland-agent-bridge/class-stockland-agent-observability.php"
WORKFLOW_FILE = ROOT / ".github/workflows/agent-workbench.yml"


class AgentCapabilityGuardContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = json.loads(CAPABILITY_FILE.read_text(encoding="utf-8"))
        cls.schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
        cls.gateway = GATEWAY_FILE.read_text(encoding="utf-8")
        cls.limiter = LIMITER_FILE.read_text(encoding="utf-8")
        cls.observability = OBSERVABILITY_FILE.read_text(encoding="utf-8")

    def test_every_enabled_capability_has_an_enforced_numeric_quota(self):
        capabilities = self.catalogue["capabilities"]
        self.assertGreaterEqual(len(capabilities), 15)
        for capability in capabilities:
            with self.subTest(capability=capability["name"]):
                contract = capability["rate_limit_contract"]
                self.assertGreaterEqual(contract["limit_per_user"], 1)
                self.assertLessEqual(contract["limit_per_user"], 1000)
                self.assertGreaterEqual(contract["window_seconds"], 60)
                self.assertLessEqual(contract["window_seconds"], 3600)
                self.assertIn("enforced atomically in MySQL", contract["per_capability_limit"])

    def test_schema_requires_the_runtime_enforced_limit_values(self):
        schema = self.schema["properties"]["rate_limit_contract"]
        self.assertIn("limit_per_user", schema["required"])
        self.assertIn("window_seconds", schema["required"])
        self.assertEqual("integer", schema["properties"]["limit_per_user"]["type"])
        self.assertEqual("integer", schema["properties"]["window_seconds"]["type"])

    def test_gateway_enforces_quota_and_persists_start_and_finish_events(self):
        self.assertIn("Stockland_Agent_Capability_Rate_Limiter::consume", self.gateway)
        self.assertIn("Stockland_Agent_Observability::begin_tool_call", self.gateway)
        self.assertIn("Stockland_Agent_Observability::finish_tool_call", self.gateway)
        method = self.gateway[self.gateway.index("function invoke_capability("):]
        self.assertLess(method.index("begin_tool_call"), method.index("dispatch_tool"))
        self.assertLess(method.index("Rate_Limiter::consume"), method.index("dispatch_tool"))

    def test_counter_uses_atomic_conditional_update_and_fails_closed(self):
        self.assertIn("INSERT IGNORE INTO {$table}", self.limiter)
        self.assertIn("hit_count < %d", self.limiter)
        self.assertNotIn("$count", self.limiter)
        self.assertIn("stockland_agent_rate_limit_unavailable", self.limiter)
        self.assertIn("The tool was not executed", self.limiter)

    def test_php_matrix_tests_the_fresh_candidate_without_pr_write_permissions(self):
        workflow = WORKFLOW_FILE.read_text(encoding="utf-8")
        self.assertIn("permissions:\\n  contents: read", workflow)
        self.assertNotIn("actions: write", workflow, "the installer workflow must not dispatch another privileged workflow")
        self.assertNotIn("gh workflow run", workflow, "the installer workflow must not dispatch a second publisher")
        self.assertNotIn("workflow_run:", workflow, "the installer and publisher must stay in one trusted workflow run")
        build_archive = "${{ github.workspace }}/build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
        build_and_test = workflow.split("  attest-tested-installer:", 1)[0]
        self.assertNotIn("contents: write", build_and_test, "PR build/test and matrix jobs must be read-only")
        self.assertNotIn("git push", build_and_test, "PR build/test must not push a reconciled package")
        self.assertEqual(2, workflow.count(f"INTEGRATED_UPGRADE_ZIP: {build_archive}"), "both MariaDB and MySQL E2E tests use the exact fresh build")
        for engine in ("MariaDB 10.11", "MySQL 8.0"):
            section = workflow.split(f"- name: Upgrade exact ERP 16.2.18 baseline on {engine}", 1)[1].split("run: bash scripts/qa/run-disposable-wordpress-agent-install.sh", 1)[0]
            self.assertIn("INTEGRATED_UPGRADE_ZIP:", section)
            self.assertIn(build_archive, section, f"{engine} must install the freshly built candidate")

        attestation = workflow.split("  attest-tested-installer:", 1)[1].split("  publish-tested-installer:", 1)[0]
        self.assertIn("needs: integrated-build-and-test", attestation)
        self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main'", attestation)
        self.assertIn("attestations: write", attestation)
        publisher = workflow.split("  publish-tested-installer:", 1)[1]
        self.assertIn("needs: attest-tested-installer", publisher)
        self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main'", publisher)
        self.assertIn("contents: write", publisher, "only the trusted main publisher may update dist/")
        self.assertIn("attestations: read", publisher, "publisher must verify signed provenance before release")
        self.assertIn("gh attestation verify", publisher)
        self.assertIn("persist-credentials: false", publisher)
        self.assertIn("git push origin HEAD:main", publisher)
        self.assertNotIn("pull_request:", publisher, "the publisher cannot be invoked by a pull-request event")

    def test_audit_stores_metadata_only_and_finalizes_existing_start_row(self):
        self.assertIn("begin_tool_call", self.observability)
        self.assertIn("finish_tool_call", self.observability)
        self.assertIn("self::prune_old_events();", self.observability)
        self.assertIn("created_at_gmt (created_at_gmt)", self.observability)
        self.assertIn("const SCHEMA_VERSION = '1.1.0';", self.observability)
        self.assertNotIn("prompt_text", self.observability)
        self.assertNotIn("reply_text", self.observability)


if __name__ == "__main__":
    unittest.main(verbosity=2)
