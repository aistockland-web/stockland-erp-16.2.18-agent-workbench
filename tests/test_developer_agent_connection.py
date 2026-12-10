"""Contract tests for the Owner-configured Developer Agent connection path."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
ADMIN = (ROOT / "integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php").read_text(encoding="utf-8")
UI = (ROOT / "integration/stockland-agent-bridge/assets/admin-agent.js").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github/workflows/developer-agent.yml").read_text(encoding="utf-8")
GUIDE = (ROOT / "docs/operations/developer-agent-setup.md").read_text(encoding="utf-8")


class DeveloperAgentConnectionContracts(unittest.TestCase):
    def test_connection_routes_are_owner_protected(self):
        self.assertIn("'/developer/connection'", ADMIN)
        self.assertIn("'/developer/connection/test'", ADMIN)
        self.assertIn("'callback' => array( $this, 'save_developer_connection' )", ADMIN)
        self.assertIn("'permission_callback' => array( $this, 'admin_permission' )", ADMIN)
        self.assertIn("if ( ! is_ssl() )", ADMIN)
        self.assertIn("$this->developer_callback_host()", ADMIN)
        self.assertIn("'https' === $scheme", ADMIN)

    def test_github_and_callback_credentials_are_encrypted_at_rest(self):
        self.assertIn("CONNECTION_OPTION = 'stockland_developer_agent_connection_v1'", ADMIN)
        self.assertIn("openssl_encrypt(", ADMIN)
        self.assertIn("'aes-256-gcm'", ADMIN)
        self.assertIn("openssl_decrypt(", ADMIN)
        self.assertIn("wp_salt( 'auth' )", ADMIN)
        self.assertIn("github_token_encrypted", ADMIN)
        self.assertIn("callback_secret_encrypted", ADMIN)

    def test_github_action_secrets_use_repository_public_key_encryption(self):
        self.assertIn("/actions/secrets/public-key", ADMIN)
        self.assertIn("sodium_crypto_box_seal(", ADMIN)
        self.assertIn("'STOCKLAND_DEVELOPER_CALLBACK_SECRET'", ADMIN)
        self.assertIn("'STOCKLAND_DEVELOPER_PROVIDER_API_KEY'", ADMIN)
        self.assertIn("'/actions/secrets/'", ADMIN)
        self.assertIn("wp_safe_remote_request(", ADMIN)

    def test_runner_variables_are_repository_scoped_and_allowlisted(self):
        for name in (
            "STOCKLAND_DEVELOPER_PROVIDER_MODEL",
            "STOCKLAND_DEVELOPER_PROVIDER_RESPONSES_URL",
            "STOCKLAND_DEVELOPER_PROVIDER_ALLOWED_HOSTS",
            "STOCKLAND_DEVELOPER_CALLBACK_ALLOWED_HOSTS",
        ):
            self.assertIn(name, ADMIN)
        self.assertIn("https://openrouter.ai/api/v1/responses", ADMIN)
        self.assertIn("'openrouter.ai'", ADMIN)
        self.assertIn("github_set_repository_variable", ADMIN)

    def test_developer_agent_reuses_the_existing_encrypted_openrouter_account(self):
        self.assertIn("Stockland_Agent_Provider_Store::configured()", ADMIN)
        self.assertIn("Stockland_Agent_Provider_Store::api_key()", ADMIN)
        self.assertIn("stockland_developer_model_not_free", ADMIN)
        self.assertIn("openrouter/free", ADMIN)
        self.assertIn(":free", ADMIN)
        self.assertIn("provider_key_fingerprint", ADMIN)
        self.assertIn("provider_key_synced", ADMIN)

    def test_task_dispatch_requires_all_synced_connections(self):
        self.assertIn("$connection_state = $this->developer_connection_state()", ADMIN)
        self.assertIn("empty( $connection_state['available'] )", ADMIN)
        self.assertIn("github_secrets_synced", ADMIN)
        self.assertIn("callback_secret_synced", ADMIN)
        self.assertIn("STOCKLAND_DEVELOPER_PROVIDER_API_KEY", WORKFLOW)
        self.assertIn("STOCKLAND_DEVELOPER_CALLBACK_SECRET", WORKFLOW)

    def test_owner_workbench_contains_real_connect_and_test_controls(self):
        for control in (
            "slDevGitHubToken",
            "slDevProviderModel",
            "slDevConnect",
            "slDevConnectionTest",
            "slDevConnectionStatus",
        ):
            self.assertIn(control, ADMIN)
        self.assertIn("developerConnectionUrl", UI)
        self.assertIn("developerConnectionTestUrl", UI)
        self.assertIn("api(cfg.developerConnectionUrl, 'POST'", UI)
        self.assertIn("api(cfg.developerConnectionTestUrl, 'POST'", UI)
        self.assertIn("connectControl.dataset.githubConnected", UI)

    def test_developer_agent_executes_inside_the_restricted_docker_sandbox(self):
        self.assertTrue((ROOT / ".devcontainer/Sandbox.Dockerfile").is_file())
        self.assertIn("docker build --pull -f .devcontainer/Sandbox.Dockerfile", WORKFLOW)
        for marker in (
            "--read-only", "--cap-drop ALL", "--security-opt no-new-privileges:true",
            "--memory 2g", "--cpus 1.5", "--pids-limit 128", "--tmpfs",
            "--user", "--network bridge", "type=bind,source=", "target=/workspace",
        ):
            self.assertIn(marker, WORKFLOW)
        self.assertIn("python3 scripts/developer-agent/run_task.py", WORKFLOW)
        self.assertNotIn("/var/run/docker.sock", WORKFLOW)
        self.assertNotIn("run: python3 scripts/developer-agent/run_task.py", WORKFLOW)

    def test_owner_setup_guide_uses_in_product_configuration_not_manual_secrets(self):
        self.assertIn("Connect and sync", GUIDE)
        self.assertIn("Actions: read and write", GUIDE)
        self.assertIn("Secrets: read and write", GUIDE)
        self.assertIn("Variables: read and write", GUIDE)
        self.assertIn("STOCKLAND_DEVELOPER_PROVIDER_API_KEY", GUIDE)
        self.assertIn("routine first-time setup no longer requires manual server configuration", GUIDE)
        self.assertNotIn("Set these as server environment variables or constants in `wp-config.php`", GUIDE)

    def test_public_connection_state_does_not_return_credential_values(self):
        start = ADMIN.index("private function developer_connection_state()")
        end = ADMIN.index("private function developer_callback_host()", start)
        state_method = ADMIN[start:end]
        for forbidden in (
            "'github_token' =>",
            "'api_key' =>",
            "'callback_secret' =>",
            "'github_token_encrypted' =>",
            "'callback_secret_encrypted' =>",
        ):
            self.assertNotIn(forbidden, state_method)


if __name__ == "__main__":
    unittest.main()
