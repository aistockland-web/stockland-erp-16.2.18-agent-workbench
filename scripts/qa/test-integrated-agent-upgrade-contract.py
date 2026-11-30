#!/usr/bin/env python3
"""Contract tests for the Owner-source, in-product agent upgrade package."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_SOURCE_SHA = "54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601"
EXPECTED_OUTER_SHA = "051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879"
EXPECTED_ARTIFACT_ID = "14764621822"
errors: list[str] = []


def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


config = json.loads((ROOT / "config/source-package.json").read_text(encoding="utf-8"))
builder_text = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
php_builder = (ROOT / "scripts/build/apply-agent-bridge.php").read_text(encoding="utf-8")
workflow = (ROOT / ".github/workflows/agent-workbench.yml").read_text(encoding="utf-8")
developer_workflow = (ROOT / ".github/workflows/developer-agent.yml").read_text(encoding="utf-8")
developer_runner = (ROOT / "scripts/developer-agent/run_task.py").read_text(encoding="utf-8")
developer_admin = (ROOT / "integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php").read_text(encoding="utf-8")

require(config.get("expected_sha256") == EXPECTED_SOURCE_SHA, "source config pins the Owner-verified inner installer SHA-256")
require(config.get("outer_artifact_sha256") == EXPECTED_OUTER_SHA, "source config pins the Owner artifact ZIP SHA-256")
require(str(config.get("source_artifact_id")) == EXPECTED_ARTIFACT_ID, "source config pins exact Owner Actions artifact ID")
require(config.get("immutable_source") is True, "source installer is marked immutable")
require(config.get("target_plugin_version") == "16.2.18", "upgrade keeps product identity 16.2.18")

TARGET_BRANCH = "upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30"
require(f'const BASE_REF = \'{TARGET_BRANCH}\';' in developer_admin, "Admin Developer Agent dispatch targets the integrated 16.2.18 upgrade branch")
require(f'BASE_REF!="{TARGET_BRANCH}"' in developer_runner, "isolated Developer Agent runner rejects all other base branches")
require(f'test "$BASE_REF" = "{TARGET_BRANCH}"' in developer_workflow, "Developer Agent workflow validates the exact integrated task base")
require("STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN" in developer_workflow, "Developer Agent workflow retrieves the immutable Owner artifact with a separate read-only token")
require("actions/artifacts/14764621822/zip" in developer_workflow, "Developer Agent workflow retrieves Owner artifact 14764621822, not an old installer copy")
require("54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601" in developer_workflow, "Developer Agent source retrieval pins the exact Owner installer hash")
require("build-integrated-agent-upgrade.py" in developer_runner, "Developer Agent invokes the integrated 16.2.18 builder")
require("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip" in developer_runner, "Developer Agent publishes the distinct integrated upgrade artifact")
require('git","add","--","integration","config","docs","tests","scripts/qa' in developer_runner, "Developer Agent stages only approved source paths, not generated build outputs")
require('"upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30"' in workflow, "integrated installer CI runs for PRs targeting the 16.2.18 upgrade branch")
require("STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER (7).zip" not in config.get("repository_path", ""), "non-authoritative de7 package is not selected")
require("7164ff1d" not in config.get("expected_sha256", ""), "non-authoritative 7164 package is not selected")

for token, message in [
    ("validate_archive", "builder validates ZIP paths, symlinks and CRC"),
    ("hmac.compare_digest", "builder uses constant-time SHA-256 comparisons"),
    ("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip", "builder emits a distinct upgrade artifact"),
    ("AGENT_TECHNOLOGY_UPGRADE_MANIFEST.json", "installer contains an embedded component/provenance manifest"),
    ("class-stockland-agent-gateway.php", "operational gateway is included in the plugin"),
    ("class-stockland-developer-agent-admin.php", "Admin Developer Agent is included in the plugin"),
    ("operational-agent-defaults.json", "operational specialist definitions are included"),
    ("stockland-device-kit.min.js", "camera/barcode/QR device bundle is included"),
    ("stockland_erp_frontend_footer", "Admin workbench is mounted in the ERP's existing frontend"),
    ("stockland/v16", "builder verifies the existing Stockland REST namespace"),
    ("source_hash_after", "builder verifies protected source bytes remain unchanged"),
]:
    require(token in builder_text, message)

require('"provider_enabled_by_default": False' in builder_text, "provider stays disabled until Owner configures it")
require('"secrets_included": False' in builder_text, "no secrets are bundled")
require('"business_posting_by_agent": False' in builder_text, "operational agents cannot post business transactions")
require('"generic_sql_or_crud": False' in builder_text, "no generic SQL/CRUD capability is bundled")


# Exercise the ZIP path guard directly without needing an installed WordPress site.
spec = importlib.util.spec_from_file_location("integrated_builder", ROOT / "scripts/build/build-integrated-agent-upgrade.py")
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)
for allowed in ["stockland-erp-app/stockland-inventory.php", "includes/rest/class-rest-app.php", "assets/app.js"]:
    require(module.safe_archive_name(allowed), f"safe archive path accepted: {allowed}")
for rejected in ["../stockland-inventory.php", "/etc/passwd", "C:/Windows/file", "stockland\\..\\escape.php", ""]:
    require(not module.safe_archive_name(rejected), f"unsafe archive path rejected: {rejected!r}")


worker_root = ROOT / "runtime/cloudflare/stockland-agent-runtime"
worker_security = (worker_root / "src/security.js").read_text(encoding="utf-8")
worker_flow = (worker_root / "src/workflow.js").read_text(encoding="utf-8")
worker_test = (worker_root / "test/security.test.js").read_text(encoding="utf-8")
bridge_class = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-readonly-bridge.php").read_text(encoding="utf-8")
allowed = worker_security.split("const allowedOperations = new Set([", 1)[1].split("]);", 1)[0]
require('"ERP_REPORT_READ"' in allowed, "Worker allows the approved report-read operation")
require('"ERP_INVENTORY_SUMMARY_READ"' not in allowed, "Worker rejects the unapproved inventory-summary operation")
require('if (operation !== "ERP_REPORT_READ")' in worker_flow, "Workflow connects only ERP_REPORT_READ")
require("isInventoryRead" not in worker_flow, "no inventory read branch is active in the bundled Workflow")
require("buildInventoryInsightsUrl" not in worker_test and "isSafeInventoryPayload" not in worker_test, "Worker tests do not import omitted inventory-summary helpers")
require("buildInventoryInsightsUrl" not in worker_security and "isSafeInventoryPayload" not in worker_security, "unused inventory helpers are absent from bundled Worker security library")
require("ERP_INVENTORY_SUMMARY_READ" not in (worker_root / "migrations/0001_agent_execution.sql").read_text(encoding="utf-8"), "D1 schema excludes unapproved inventory-summary operation")
intake_contract = json.loads((worker_root / "contracts/document-intake.v1.json").read_text(encoding="utf-8"))
require(intake_contract.get("enabled") is False and intake_contract.get("status") == "CONTRACT_ONLY_NOT_ENABLED", "document intake remains contract-only and disabled")
require(intake_contract.get("product_version") == "16.2.18", "disabled document-intake contract is versioned for ERP 16.2.18")
require("inactive-cloudflare-worker-workflow-companion-source" in builder_text, "integrated installer manifests the bundled inactive Worker source")
require("shutil.copytree(" in builder_text and 'runtime_source,' in builder_text and 'plugin_out / "agent-runtime/cloudflare/stockland-agent-runtime"' in builder_text, "integrated installer packages the Worker companion source at its reviewed plugin-relative path")
require('"contracts/document-intake.v1.json"' in builder_text and '"SOURCE_PROVENANCE.json"' in builder_text, "integrated installer requires the intake contract and Worker provenance file")
require('PLUGIN_FOLDER = "stockland-erp-app"' in builder_text, "output preserves the original WordPress plugin folder")
require('return PLUGIN_FOLDER + "/" + relative' in builder_text, "archive entries remain under the original plugin path")
require("unexpected_root_files" in builder_text, "archive rejects files outside the original plugin folder")
require("build_sbom(ROOT, runtime_source)" in builder_text, "package includes lockfile-derived SBOM")
require("AGENT_TECHNOLOGY_SBOM.json" in builder_text, "package contains SBOM artifact")
require("AGENT_TECHNOLOGY_OWNER_CONFIGURATION.md" in builder_text, "package contains exact Owner prerequisites")
require("AGENT_TECHNOLOGY_ROLLBACK.md" in builder_text, "package contains rollback procedure")
require('ignore=shutil.ignore_patterns("node_modules"' in builder_text, "package excludes local dependency directories and secret files")
require('plugin_source.name != PLUGIN_FOLDER' in builder_text, "builder rejects source plugin slug mismatch")


require(re.findall(r'"([A-Z_]+)"', allowed) == ["ERP_REPORT_READ"], "Worker ingress allowlist contains only ERP_REPORT_READ")
require(all(token in worker_test for token in ["ERP_INVENTORY_SUMMARY_READ", "INTAKE_VALIDATE", "RECONCILIATION_SCAN"]), "Worker regression tests reject every unconnected business operation")
require("operation IN ('ERP_REPORT_READ')" in (worker_root / "migrations/0001_agent_execution.sql").read_text(encoding="utf-8"), "D1 schema admits only ERP_REPORT_READ")
require("class-stockland-agent-readonly-bridge.php" in builder_text and "bridge_include" in builder_text, "signed aggregate-only bridge PHP is embedded and loaded by the plugin bootstrap")
for token, message in [
    ("stockland_use_agent_bridge", "bridge requires the dedicated service-user capability"),
    ("MAX_CLOCK_SKEW", "bridge enforces a bounded signature clock window"),
    ("add_option( $option_name", "bridge inserts one-use nonce rows atomically"),
    ("NONCE_CLEANUP_LIMIT = 100", "bridge nonce cleanup is bounded"),
    ("company_scope()", "bridge rejects company-wide scope"),
    ("recent_sales", "bridge excludes individual sale rows"),
    ("CLOSED_RETAIL_SALES_ONLY", "bridge reuses existing ERP dashboard aggregates"),
]:
    require(token in bridge_class, message)

if errors:
    print(f"INTEGRATED AGENT UPGRADE CONTRACT FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    raise SystemExit(1)
print("INTEGRATED AGENT UPGRADE CONTRACT PASS")
