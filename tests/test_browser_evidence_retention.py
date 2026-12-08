"""The integrated installer must retain browser and business E2E evidence as artifacts."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/agent-workbench.yml").read_text(encoding="utf-8")
INSTALL = (ROOT / "scripts/qa/run-disposable-wordpress-agent-install.sh").read_text(encoding="utf-8")
BROWSER = (ROOT / "scripts/qa/browser/agent-assistant-e2e.js").read_text(encoding="utf-8")


class BrowserEvidenceRetentionTests(unittest.TestCase):
    def test_php_database_engines_write_to_separate_evidence_paths(self):
        self.assertIn("browser/php-${{ matrix.php }}/mariadb", WORKFLOW)
        self.assertIn("browser/php-${{ matrix.php }}/mysql", WORKFLOW)

    def test_disposable_e2e_output_is_captured_for_download(self):
        self.assertIn("run_with_evidence_log", INSTALL)
        for report in (
            "realtime-voice-integration.log",
            "agent-assistant-e2e.log",
            "load-test.log",
            "role-crawl-e2e.log",
            "agent-role-jobs-e2e.log",
            "stockland-business-e2e.log",
        ):
            self.assertIn(report, INSTALL)

    def test_browser_screenshots_and_machine_readable_results_use_the_stable_path(self):
        self.assertIn("process.env.STOCKLAND_QA_EVIDENCE_DIR", BROWSER)
        self.assertIn("'agent-assistant'", BROWSER)
        self.assertIn("results.json", BROWSER)
        self.assertIn("fatal-error.txt", BROWSER)

    def test_evidence_artifact_uploads_even_when_acceptance_fails(self):
        marker = "      - name: Upload disposable browser and business E2E evidence"
        start = WORKFLOW.find(marker)
        self.assertGreaterEqual(start, 0)
        end = WORKFLOW.find("      - name:", start + len(marker))
        block = WORKFLOW[start:end if end >= 0 else None]
        self.assertIn("if: always()", block)
        self.assertIn("uses: actions/upload-artifact@v7", block)
        self.assertIn("build/release-evidence/browser/**", block)
        self.assertIn("retention-days: 30", block)


if __name__ == "__main__":
    unittest.main(verbosity=2)
