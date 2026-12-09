"""Regression contracts for the local and remote hardened sandbox runtimes."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = (ROOT / ".devcontainer/docker-compose.yml").read_text(encoding="utf-8")
DEVCONTAINER = (ROOT / ".devcontainer/devcontainer.json").read_text(encoding="utf-8")
DOCKERFILE = (ROOT / ".devcontainer/Sandbox.Dockerfile").read_text(encoding="utf-8")
DOCKERIGNORE = (ROOT / ".devcontainer/.dockerignore").read_text(encoding="utf-8")
ROOT_DOCKERIGNORE = (ROOT / ".dockerignore").read_text(encoding="utf-8")
DEVELOPER_WORKFLOW = (ROOT / ".github/workflows/developer-agent.yml").read_text(encoding="utf-8")
CODESPACES_SMOKE = (ROOT / "scripts/qa/run-codespaces-sandbox-smoke.sh").read_text(encoding="utf-8")
SANDBOX_RUNNER = (ROOT / "scripts/qa/sandbox/run-static-checks.sh").read_text(encoding="utf-8")
LOCAL_POLICY = (ROOT / "agent/SELF_BUILDER_SANDBOX_POLICY.md").read_text(encoding="utf-8")


class SandboxExecutionContracts(unittest.TestCase):
    def setUp(self):
        match = re.search(r"(?ms)^  sandbox:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|^volumes:)", COMPOSE)
        self.assertIsNotNone(match, "Compose must contain a real sandbox service")
        self.service = match.group(1)

    def test_codespaces_starts_dedicated_no_network_sandbox(self):
        self.assertIn('"sandbox"', DEVCONTAINER)
        for marker in (
            "network_mode: none", "read_only: true", "cap_drop: [ALL]",
            "/sandbox/workspace:rw,exec,nosuid,nodev", "/tmp:rw,noexec,nosuid,nodev",
            "no-new-privileges:true", "mem_limit: 2g", "cpus: 1.5",
            "pids_limit: 128", 'user: "10001:10001"',
        ):
            self.assertIn(marker, self.service)

    def test_local_sandbox_has_no_host_or_persistent_mounts_or_credentials(self):
        self.assertNotIn("volumes:", self.service)
        self.assertNotIn("/var/run/docker.sock", self.service)
        self.assertIn("/sandbox/workspace", self.service)
        self.assertIn("tmpfs:", self.service)
        self.assertIn("context: .", self.service)
        self.assertIn("dockerfile: Sandbox.Dockerfile", self.service)
        self.assertEqual(["**", "!Sandbox.Dockerfile"], DOCKERIGNORE.splitlines())
        for private_pattern in (".devcontainer/.env", ".devcontainer/.env.*", ".env", ".env.*", "**/.env", "**/.env.*", "**/*.pem", "**/*.key"):
            self.assertIn(private_pattern, ROOT_DOCKERIGNORE.splitlines())
        self.assertIn("offline-no-secrets", self.service)
        self.assertIn("no network", LOCAL_POLICY)

    def test_dedicated_runtime_image_has_required_toolchains_and_nonroot_user(self):
        for image in ("node:22-bookworm-slim", "python:3.12-slim-bookworm", "php:8.3-cli-bookworm"):
            self.assertIn(image, DOCKERFILE)
        for extension in ("mysqli", "pdo_mysql", "intl", "xmlreader", "zip"):
            self.assertIn(extension, DOCKERFILE)
        self.assertIn("useradd --uid 10001", DOCKERFILE)
        self.assertIn("USER 10001:10001", DOCKERFILE)
        self.assertNotIn("sudo", DOCKERFILE.lower())
        self.assertNotIn("docker.sock", DOCKERFILE.lower())

    def test_smoke_checks_actual_container_security_and_runs_source_suite(self):
        for marker in (
            'subprocess.check_output(["docker", "inspect", cid]', "ReadonlyRootfs", "CapDrop", "PidsLimit",
            "NetworkMode", "compose exec -T sandbox",
            "configured_tmpfs", "/etc/resolv.conf",
            "scripts/qa/sandbox/run-static-checks.sh",
            "--exclude='./.devcontainer/.env'",
        ):
            self.assertIn(marker, CODESPACES_SMOKE)
        self.assertIn("os.chmod(binary, before | 0o111)", SANDBOX_RUNNER)
        self.assertIn('Path("node_modules/@esbuild")', SANDBOX_RUNNER)
        self.assertIn('root / "linux-x64/bin/esbuild"', SANDBOX_RUNNER)
        self.assertIn("Present @esbuild packages", SANDBOX_RUNNER)

    def test_cloud_developer_agent_runs_in_resource_limited_container(self):
        for marker in (
            "docker build --pull -f .devcontainer/Sandbox.Dockerfile",
            "-t stockland-developer-agent-sandbox:16.2.18 .devcontainer",
            "--read-only", "--cap-drop ALL", "--security-opt no-new-privileges:true",
            "--memory 2g", "--cpus 1.5", "--pids-limit 128",
            "type=bind,source=", "target=/workspace", "--network bridge",
            "python3 scripts/developer-agent/run_task.py",
        ):
            self.assertIn(marker, DEVELOPER_WORKFLOW)
        self.assertNotIn("/var/run/docker.sock", DEVELOPER_WORKFLOW)

    def test_sandbox_policy_documents_both_execution_paths(self):
        self.assertIn("Local Codespaces sandbox", LOCAL_POLICY)
        self.assertIn("In-product Developer Agent", LOCAL_POLICY)
        self.assertIn("network_mode: none", LOCAL_POLICY)
        self.assertIn("ephemeral GitHub Actions Docker container", LOCAL_POLICY)


if __name__ == "__main__":
    unittest.main(verbosity=2)
