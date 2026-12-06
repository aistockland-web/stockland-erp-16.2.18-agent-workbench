#!/usr/bin/env python3
"""Hermetic tests for the isolated Stockland Developer Agent runner boundary."""
from __future__ import annotations

import importlib.util
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
RUNNER_PATH = ROOT / "scripts" / "developer-agent" / "run_task.py"
SPEC = importlib.util.spec_from_file_location("stockland_developer_agent_runner", RUNNER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load the isolated Developer Agent runner.")
RUNNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUNNER)


class DeveloperAgentRunnerBoundaryTests(unittest.TestCase):
    def test_parent_traversal_is_rejected(self):
        with self.assertRaises(ValueError):
            RUNNER.safe_path("../outside.txt")

    def test_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as outside:
            link = ROOT / "scripts" / "qa" / (".runner-boundary-" + uuid.uuid4().hex)
            link.symlink_to(outside, target_is_directory=True)
            try:
                with self.assertRaises(ValueError):
                    RUNNER.safe_path(link.relative_to(ROOT).as_posix() + "/secret.txt")
                with self.assertRaises(ValueError):
                    RUNNER.safe_path(link.relative_to(ROOT).as_posix() + "/secret.txt", writing=True)
            finally:
                link.unlink(missing_ok=True)

    def test_qa_environment_excludes_credentials_but_keeps_runtime_path(self):
        fake_credentials = {
            "GITHUB_TOKEN": "synthetic-token",
            "CALLBACK_SECRET": "synthetic-secret",
            "STOCKLAND_DEVELOPER_PROVIDER_API_KEY": "synthetic-provider-key",
            "OPENAI_API_KEY": "synthetic-legacy-key",
            "PATH": os.environ.get("PATH", ""),
        }
        with patch.dict(os.environ, fake_credentials, clear=False):
            safe = RUNNER.sanitized_environment()
        for key in fake_credentials:
            if key == "PATH":
                self.assertIn(key, safe)
            else:
                self.assertNotIn(key, safe)

    def test_provider_endpoint_is_owner_configured_and_https_only(self):
        source = RUNNER_PATH.read_text(encoding="utf-8")
        self.assertIn("STOCKLAND_DEVELOPER_PROVIDER_RESPONSES_URL", source)
        self.assertIn("parsed_provider.scheme != \"https\"", source)
        self.assertIn("parsed_provider.hostname.lower() not in PROVIDER_ALLOWED_HOSTS", source)
        self.assertIn("STOCKLAND_DEVELOPER_PROVIDER_ALLOWED_HOSTS", source)
        self.assertNotIn("https://api.openai.com/v1/responses", source)

    def test_provider_endpoint_rejects_unsafe_schemes_hosts_ports_and_private_ips(self):
        valid = "https://api.stockland-provider.example/v1/responses"
        with patch.object(RUNNER, "PROVIDER_RESPONSES_URL", valid), patch.object(
            RUNNER, "PROVIDER_ALLOWED_HOSTS", {"api.stockland-provider.example"}
        ):
            self.assertEqual(RUNNER.validate_provider_configuration(), valid)

        invalid_urls = (
            "http://api.stockland-provider.example/v1/responses",
            "file:///tmp/provider.sock",
            "ftp://api.stockland-provider.example/v1/responses",
            "https://attacker.example/v1/responses",
            "https://api.stockland-provider.example:8443/v1/responses",
            "https://user:password@api.stockland-provider.example/v1/responses",
            "https://api.stockland-provider.example/v1/responses?redirect=https://attacker.example",
            "https://api.stockland-provider.example/v1/responses#fragment",
        )
        for url in invalid_urls:
            with self.subTest(url=url), patch.object(RUNNER, "PROVIDER_RESPONSES_URL", url), patch.object(
                RUNNER, "PROVIDER_ALLOWED_HOSTS", {"api.stockland-provider.example"}
            ):
                with self.assertRaises(RuntimeError):
                    RUNNER.validate_provider_configuration()

        for address in ("127.0.0.1", "10.0.0.1", "::1", "169.254.1.1"):
            url = f"https://[{address}]/v1/responses" if ":" in address else f"https://{address}/v1/responses"
            with self.subTest(private_ip=address), patch.object(
                RUNNER, "PROVIDER_RESPONSES_URL", url
            ), patch.object(RUNNER, "PROVIDER_ALLOWED_HOSTS", {address}):
                with self.assertRaises(RuntimeError):
                    RUNNER.validate_provider_configuration()

    def test_provider_and_github_api_requests_use_pinned_https_transport(self):
        source = RUNNER_PATH.read_text(encoding="utf-8")
        self.assertIn("def safe_https_post(", source)
        self.assertIn("safe_https_post(", source)
        self.assertIn("safe_provider_post(", source)
        self.assertIn('{"api.github.com"}', source)
        self.assertIn("socket.getaddrinfo(host, port", source)
        self.assertIn("raw_socket.connect(sockaddr)", source)
        self.assertIn("wrap_socket(raw_socket, server_hostname=host)", source)
        self.assertIn("TLSVersion.TLSv1_2", source)
        self.assertIn("response.read(max_response_bytes + 1)", source)
        self.assertIn("response.status < 200 or response.status >= 300", source)
        self.assertNotIn("urllib.request", source)
        self.assertIn(
            "https://api.github.com/repos/aistockland-web/stockland-erp-16.2.18-agent-workbench/pulls",
            source,
        )

    def test_provider_transport_rejects_private_dns_resolutions_before_connect(self):
        private_result = [
            (RUNNER.socket.AF_INET, RUNNER.socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))
        ]
        with patch.object(RUNNER, "PROVIDER_ALLOWED_HOSTS", {"provider.stockland.example"}), patch.object(
            RUNNER.socket, "getaddrinfo", return_value=private_result
        ), patch.object(RUNNER.socket, "socket") as socket_factory:
            with self.assertRaisesRegex(RuntimeError, "non-public IP"):
                RUNNER.safe_provider_post(
                    "https://provider.stockland.example/v1/responses",
                    b"{}",
                    {"Content-Type": "application/json"},
                    timeout=1,
                )
        socket_factory.assert_not_called()

    def test_callback_requires_exact_https_host_and_stockland_route(self):
        valid = "https://erp.stockland.example/wp-json/stockland-agent/v1/developer/callback"
        with patch.object(RUNNER, "CALLBACK_URL", valid), patch.object(
            RUNNER, "CALLBACK_ALLOWED_HOSTS", {"erp.stockland.example"}
        ):
            self.assertEqual(RUNNER.validate_callback_configuration(), valid)

        query_route = "https://erp.stockland.example/?rest_route=%2Fstockland-agent%2Fv1%2Fdeveloper%2Fcallback"
        with patch.object(RUNNER, "CALLBACK_URL", query_route), patch.object(
            RUNNER, "CALLBACK_ALLOWED_HOSTS", {"erp.stockland.example"}
        ):
            self.assertEqual(RUNNER.validate_callback_configuration(), query_route)

    def test_callback_rejects_untrusted_urls(self):
        urls = (
            "http://erp.stockland.example/wp-json/stockland-agent/v1/developer/callback",
            "https://attacker.example/wp-json/stockland-agent/v1/developer/callback",
            "https://erp.stockland.example:8443/wp-json/stockland-agent/v1/developer/callback",
            "https://user:password@erp.stockland.example/wp-json/stockland-agent/v1/developer/callback",
            "https://erp.stockland.example/wp-json/stockland-agent/v1/other",
            "https://erp.stockland.example/wp-json/stockland-agent/v1/developer/callback?next=https://attacker.example",
            "https://erp.stockland.example/wp-json/stockland-agent/v1/developer/callback#fragment",
        )
        for url in urls:
            with self.subTest(url=url), patch.object(RUNNER, "CALLBACK_URL", url), patch.object(
                RUNNER, "CALLBACK_ALLOWED_HOSTS", {"erp.stockland.example"}
            ):
                with self.assertRaises(RuntimeError):
                    RUNNER.validate_callback_configuration()

        private_ip = "https://127.0.0.1/wp-json/stockland-agent/v1/developer/callback"
        with patch.object(RUNNER, "CALLBACK_URL", private_ip), patch.object(
            RUNNER, "CALLBACK_ALLOWED_HOSTS", {"127.0.0.1"}
        ):
            with self.assertRaises(RuntimeError):
                RUNNER.validate_callback_configuration()

    def test_callback_transport_rejects_private_dns_before_connect(self):
        private_result = [
            (RUNNER.socket.AF_INET, RUNNER.socket.SOCK_STREAM, 6, "", ("127.0.0.1", 443))
        ]
        callback_url = "https://erp.stockland.example/?rest_route=%2Fstockland-agent%2Fv1%2Fdeveloper%2Fcallback"
        with patch.object(RUNNER, "CALLBACK_ALLOWED_HOSTS", {"erp.stockland.example"}), patch.object(
            RUNNER.socket, "getaddrinfo", return_value=private_result
        ), patch.object(RUNNER.socket, "socket") as socket_factory:
            with self.assertRaisesRegex(RuntimeError, "non-public IP"):
                RUNNER.safe_https_post(
                    callback_url,
                    b'{"status":"running"}',
                    {"Content-Type": "application/json"},
                    RUNNER.CALLBACK_ALLOWED_HOSTS,
                    timeout=1,
                    max_response_bytes=2048,
                    allow_query=True,
                )
        socket_factory.assert_not_called()

    def test_signed_callback_uses_pinned_shared_transport(self):
        source = RUNNER_PATH.read_text(encoding="utf-8")
        self.assertIn("safe_https_post(\n            callback_url", source)
        self.assertIn("CALLBACK_ALLOWED_HOSTS", source)
        self.assertIn("allow_query=True", source)
        self.assertNotIn("urllib.request", source)

    def test_developer_agent_cannot_rewrite_qa_gates_or_existing_tests(self):
        with self.assertRaises(ValueError):
            RUNNER.safe_path("scripts/qa/new-test.py", writing=True)
        with self.assertRaises(ValueError):
            RUNNER.safe_path("scripts/qa/test-developer-agent-runner.py", writing=True)
        with tempfile.TemporaryDirectory(dir=ROOT / "tests") as existing_dir:
            existing_test = Path(existing_dir) / "test-existing.py"
            existing_test.write_text("# existing acceptance test\\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                RUNNER.safe_path(existing_test.relative_to(ROOT).as_posix(), writing=True)
        self.assertEqual(
            RUNNER.safe_path("tests/test-new-feature.py", writing=True),
            ROOT / "tests" / "test-new-feature.py",
        )

    def test_build_and_qa_checks_use_sanitized_environment(self):
        source = RUNNER_PATH.read_text(encoding="utf-8")
        self.assertGreaterEqual(source.count("env=sanitized_environment()"), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
