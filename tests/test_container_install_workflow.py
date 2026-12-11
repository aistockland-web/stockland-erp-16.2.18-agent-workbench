"""Regression test for reliable one-click Docker installer smoke checks."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/container-install.yml").read_text(encoding="utf-8")


class ContainerInstallSmokeTests(unittest.TestCase):
    def test_erp_smoke_response_is_saved_before_content_matching(self):
        self.assertIn(
            "curl -fsS -o erp-smoke.html 'http://127.0.0.1:8080/?stockland_erp=1'",
            WORKFLOW,
        )
        self.assertIn("grep -qi 'stockland' erp-smoke.html", WORKFLOW)
        self.assertNotIn(
            "curl -fsS http://127.0.0.1:8080/?stockland_erp=1 | grep -qi",
            WORKFLOW,
        )

    def test_smoke_still_checks_wp_login_plugin_worker_and_runtime(self):
        for marker in (
            "http://127.0.0.1:8080/wp-login.php",
            "plugin is-active stockland-erp-app",
            "grep -q '^worker running' ps.txt",
            "class_exists(\"Stockland_Agent_Gateway\")",
        ):
            self.assertIn(marker, WORKFLOW)


if __name__ == "__main__":
    unittest.main(verbosity=2)
