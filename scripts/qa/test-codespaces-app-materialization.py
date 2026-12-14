#!/usr/bin/env python3
"""Behavioral tests for clean Codespaces app-folder materialization."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = ROOT / "scripts/qa/materialize-codespaces-app.py"
SPEC = importlib.util.spec_from_file_location("codespaces_app_materializer", MODULE_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load Codespaces app materializer.")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


class CodespacesAppMaterializationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "config").mkdir()
        (self.root / "installer").mkdir()
        (self.root / "build/integrated-output/stockland-erp-agent/includes").mkdir(parents=True)
        (self.root / "build/verification").mkdir(parents=True)

        installer = self.root / "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"
        installer.write_bytes(b"test-only immutable installer")
        installer_sha = hashlib.sha256(installer.read_bytes()).hexdigest()
        (self.root / "config/source-package.json").write_text(json.dumps({
            "input_repository": MODULE.REPOSITORY,
            "input_branch": "main",
            "immutable_source": True,
            "target_plugin_version": "16.2.18",
            "repository_path": "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip",
            "expected_sha256": installer_sha,
            "recorded_size_bytes": installer.stat().st_size,
        }), encoding="utf-8")

        app_source = self.root / "build/integrated-output/stockland-erp-agent"
        (app_source / "stockland-inventory.php").write_text("<?php // test plugin entry\n", encoding="utf-8")
        (app_source / "includes/agent.php").write_text("<?php // test agent\n", encoding="utf-8")

        output = self.root / "build/integrated-output"
        overlay = output / MODULE.OVERLAY_NAME
        with zipfile.ZipFile(overlay, "w") as archive:
            archive.writestr("stockland-erp-app/stockland-inventory.php", "<?php // packaged plugin\n")
        overlay_sha = hashlib.sha256(overlay.read_bytes()).hexdigest()
        Path(str(overlay) + ".sha256").write_text(overlay_sha + "  " + overlay.name + "\n", encoding="utf-8")
        (output / MODULE.RECEIPT_NAME).write_text(json.dumps({
            "exact_anchor_build_validation": {"status": "PASS"},
            "mcp_protocol_validation": {"status": "PASS", "protocol_version": "2026-07-28"},
        }), encoding="utf-8")

        git(self.root, "init", "-b", "main")
        git(self.root, "config", "user.email", "test@example.invalid")
        git(self.root, "config", "user.name", "Test")
        (self.root / "README.md").write_text("test checkout\n", encoding="utf-8")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "test fixture")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def test_materializes_only_integrated_plugin_with_provenance(self) -> None:
        result = MODULE.materialize(self.root, require_main=True)
        app = self.root / "app"
        marker = json.loads((app / MODULE.MARKER_NAME).read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["branch"], "main")
        self.assertTrue((app / "stockland-inventory.php").is_file())
        self.assertTrue((app / "includes/agent.php").is_file())
        self.assertEqual(marker["repository"], MODULE.REPOSITORY)
        self.assertEqual(marker["source_installer_config_branch"], "main")
        self.assertEqual(marker["integrated_upgrade_sha256"], result["integrated_upgrade_sha256"])
        self.assertEqual(marker["file_count"], 2)
        self.assertFalse((app / "README.md").exists())

    def test_replaces_previous_app_without_mixing_and_preserves_backup(self) -> None:
        MODULE.materialize(self.root, require_main=True)
        user_file = self.root / "app/unrelated-old-branch.txt"
        user_file.write_text("preserve but do not mix\n", encoding="utf-8")
        result = MODULE.materialize(self.root, require_main=True)
        self.assertIsNotNone(result["backup_directory"])
        backup = self.root / str(result["backup_directory"])
        self.assertEqual((backup / "unrelated-old-branch.txt").read_text(encoding="utf-8"), "preserve but do not mix\n")
        self.assertFalse((self.root / "app/unrelated-old-branch.txt").exists())
        self.assertTrue((self.root / "app/stockland-inventory.php").is_file())

    def test_refuses_non_main_checkout_when_requested(self) -> None:
        git(self.root, "switch", "-c", "old-feature")
        with self.assertRaisesRegex(MODULE.MaterializationError, "requires branch main"):
            MODULE.materialize(self.root, require_main=True)

    def test_rejects_symlink_in_builder_source(self) -> None:
        target = self.root / "outside-secret.txt"
        target.write_text("not application source\\n", encoding="utf-8")
        link = self.root / "build/integrated-output/stockland-erp-agent/includes/external-link.txt"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this test filesystem.")
        with self.assertRaisesRegex(MODULE.MaterializationError, "Symlink rejected"):
            MODULE.materialize(self.root, require_main=True)

    def test_rejects_modified_integrated_candidate(self) -> None:
        overlay = self.root / "build/integrated-output" / MODULE.OVERLAY_NAME
        overlay.write_bytes(b"modified candidate")
        with self.assertRaisesRegex(MODULE.MaterializationError, "SHA-256"):
            MODULE.materialize(self.root, require_main=True)


if __name__ == "__main__":
    unittest.main()
