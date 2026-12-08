"""Release receipts and candidate artifacts must fail closed on DB compatibility tests."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / ".github/workflows/agent-workbench.yml").read_text(encoding="utf-8")


def step_block(step_name: str, next_step_name: str) -> str:
    start_marker = f"- name: {step_name}"
    end_marker = f"- name: {next_step_name}"
    start = WORKFLOW.find(start_marker)
    if start < 0:
        raise AssertionError(f"Missing workflow step: {step_name}")
    end = WORKFLOW.find(end_marker, start + len(start_marker))
    if end < 0:
        raise AssertionError(f"Missing next workflow step: {next_step_name}")
    return WORKFLOW[start:end]


class ReleaseReceiptDatabaseGateTests(unittest.TestCase):
    def test_database_steps_have_stable_ids_and_both_always_run(self):
        maria = step_block(
            "Upgrade exact ERP 16.2.18 baseline on MariaDB 10.11",
            "Upgrade exact ERP 16.2.18 baseline on MySQL 8.0",
        )
        mysql = step_block(
            "Upgrade exact ERP 16.2.18 baseline on MySQL 8.0",
            "Record exact tested distribution receipt",
        )
        self.assertIn("id: mariadb_upgrade", maria)
        self.assertIn("id: mysql_upgrade", mysql)
        self.assertIn("if: always()", maria)
        self.assertIn("if: always()", mysql)

    def test_receipt_requires_both_database_tests_to_pass(self):
        receipt = step_block(
            "Record exact tested distribution receipt",
            "Verify exact tested candidate archive and checksum",
        )
        self.assertIn("steps.mariadb_upgrade.outcome == 'success'", receipt)
        self.assertIn("steps.mysql_upgrade.outcome == 'success'", receipt)
        self.assertIn('"PASS" if os.environ["MARIADB_OUTCOME"] == "success" else "FAIL"', receipt)
        self.assertIn('"PASS" if os.environ["MYSQL_OUTCOME"] == "success" else "FAIL"', receipt)
        self.assertNotRegex(
            receipt,
            r'"MariaDB 10\.11 fresh install and integrated upgrade":\s*"PASS"\s*[,}]',
        )
        self.assertNotRegex(
            receipt,
            r'"MySQL 8\.0 fresh install and integrated upgrade":\s*"PASS"\s*[,}]',
        )

    def test_verification_and_upload_are_gated_on_both_database_tests(self):
        verify = step_block(
            "Verify exact tested candidate archive and checksum",
            "Upload tested Stockland ERP 16.2.18 candidate for main-branch publication",
        )
        upload = step_block(
            "Upload tested Stockland ERP 16.2.18 candidate for main-branch publication",
            "Record exact build disposition",
        )
        for block in (verify, upload):
            self.assertIn("steps.mariadb_upgrade.outcome == 'success'", block)
            self.assertIn("steps.mysql_upgrade.outcome == 'success'", block)

    def test_final_build_disposition_withholds_candidate_on_any_db_failure(self):
        disposition = WORKFLOW[WORKFLOW.find("- name: Record exact build disposition"):]
        self.assertIn('MARIADB_OUTCOME: ${{ steps.mariadb_upgrade.outcome }}', disposition)
        self.assertIn('MYSQL_OUTCOME: ${{ steps.mysql_upgrade.outcome }}', disposition)
        self.assertIn('"$MARIADB_OUTCOME" != "success"', disposition)
        self.assertIn('"$MYSQL_OUTCOME" != "success"', disposition)
        self.assertIn("Candidate WITHHELD", disposition)
        self.assertIn("No tested-candidate artifact may be published", disposition)


if __name__ == "__main__":
    unittest.main()
