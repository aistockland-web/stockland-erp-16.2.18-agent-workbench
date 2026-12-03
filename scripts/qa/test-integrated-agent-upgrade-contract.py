#!/usr/bin/env python3
"""Contract tests for the Owner-source, in-product agent upgrade package."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_LEGACY_SNAPSHOT_SHA = "22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6"
EXPECTED_OWNER_REFERENCE_SHA = "54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601"
EXPECTED_OWNER_OUTER_SHA = "051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879"
EXPECTED_OWNER_ARTIFACT_ID = "14764621822"
EXPECTED_CANONICAL_BRANCH = "delivery/stockland-full-erp-completion-2026-11-11"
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

owner_reference = config.get("owner_protected_reference", {})
canonical_source = config.get("canonical_source", {})
require(config.get("repository_snapshot_role") == "active_pinned_installer_input", "the committed 22b installer is the active pinned integrated-build input")
require(config.get("expected_sha256") == EXPECTED_LEGACY_SNAPSHOT_SHA, "active repository source keeps its original 22b checksum unchanged")
require(hashlib.sha256((ROOT / config["repository_path"]).read_bytes()).hexdigest() == EXPECTED_LEGACY_SNAPSHOT_SHA, "repository source ZIP bytes remain unchanged")
require(config.get("immutable_source") is True, "repository source ZIP is immutable")
require(config.get("target_plugin_version") == "16.2.18", "upgrade keeps product identity 16.2.18")
require(canonical_source.get("repository") == "aistockland-web/Erp-version-16.1.89" and canonical_source.get("branch") == EXPECTED_CANONICAL_BRANCH, "source selection is the exact canonical ERP delivery branch")
require(owner_reference.get("artifact_id") == EXPECTED_OWNER_ARTIFACT_ID, "Owner reference artifact ID is retained separately")
require(owner_reference.get("inner_installer_sha256") == EXPECTED_OWNER_REFERENCE_SHA, "Owner reference inner SHA-256 is preserved")
require(owner_reference.get("outer_artifact_sha256") == EXPECTED_OWNER_OUTER_SHA, "Owner reference outer artifact SHA-256 is preserved")
require(owner_reference.get("immutable") is True, "Owner reference remains immutable")

TARGET_BRANCH = "upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30"
require(f"const BASE_REF = '{TARGET_BRANCH}';" in developer_admin, "Admin Developer Agent task PRs target the designated integrated-upgrade branch")
require(f'BASE_REF!="{TARGET_BRANCH}"' in developer_runner, "isolated Developer Agent runner rejects unapproved task bases")
require(f'test "$BASE_REF" = "{TARGET_BRANCH}"' in developer_workflow, "Developer Agent workflow validates the exact integrated-upgrade base")
require("scripts/build/verify-pinned-source.py" in workflow and "repository: aistockland-web/Erp-version-16.1.89" in workflow and "ref: ${{ steps.source.outputs.source_commit }}" in workflow, "integrated CI verifies the repository ZIP and checks out its embedded source commit only for business E2E fixtures")
require("scripts/build/verify-pinned-source.py" in developer_workflow and "repository: aistockland-web/Erp-version-16.1.89" in developer_workflow and "ref: ${{ steps.source.outputs.source_commit }}" in developer_workflow, "Developer Agent verifies the repository ZIP and checks out its embedded source commit only for business E2E fixtures")
require("ref: ${{ steps.source.outputs.erp_overlay_source_commit }}" in workflow and "path: product-overlay-source" in workflow, "integrated CI checks out the separately pinned ERP improvement commit")
require("ref: ${{ steps.source.outputs.erp_overlay_source_commit }}" in developer_workflow and "path: product-overlay-source" in developer_workflow, "Developer Agent checks out the same separately pinned ERP improvement commit")
require("--erp-overlay-source-dir" in workflow and "--erp-overlay-source-dir" in developer_runner, "both cumulative installer paths apply the selected ERP source overlay")
require("git_blob_sha1" in builder_text and "erp_overlay_commit" in builder_text and "selected_erp_source_overlay" in builder_text, "builder verifies every selected ERP file by Git blob and records its source commit")
require("class-stockland-erp" not in builder_text, "ERP overlay uses selected explicit paths rather than replacing the full product directory")
require("STOCKLAND_ERP_OVERLAY_E2E_DIR" in business_e2e_runner and "s27_sop_document_management" in business_e2e_runner, "business E2E sources SOP test from the pinned ERP overlay")
require("scripts/release/build_master_installer.py --update-manifest" not in workflow, "integrated CI does not regenerate or replace the committed installer")
require("scripts/release/build_master_installer.py --update-manifest" not in developer_workflow, "Developer Agent does not regenerate or replace the committed installer")
require("installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip" in workflow and "build-integrated-agent-upgrade.py" in workflow, "integrated overlay is built from the repository-pinned installer copy")
require("--source-repository-commit" in workflow and "--source-repository-branch" in workflow and "$BASE_INSTALLER_SHA" in workflow, "integrated builder receives the pinned source commit, branch and installer digest")
require("--source-repository-commit" in developer_runner and "--source-repository-branch" in developer_runner and "BASE_INSTALLER_SHA" in developer_runner and "BASE_SOURCE_BUILD_ID" in developer_runner, "Developer Agent records exact pinned source identity and digest")
require("source_repository_commit" in builder_text and "source_repository_branch" in builder_text, "overlay manifest and receipt bind output to canonical source commit and branch")
require('parser.add_argument("--expected-sha256", required=True' in builder_text, "every overlay build requires an explicit source ZIP SHA-256")
require("manifest_source_commit" in builder_text and "does not match the requested canonical checkout commit" in builder_text, "builder cross-checks the ZIP embedded release manifest against the exact source commit")
require("--source-build-id" in workflow and "--source-build-id" in developer_runner, "build provenance uses an explicit repository-pinned source build identity")
require(EXPECTED_CANONICAL_BRANCH in builder_text, "overlay builder retains the canonical source lineage branch policy")
require("22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6" not in workflow, "workflow selects its input through the verifier, not a duplicated checksum literal")
require("22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6" not in developer_workflow, "Developer Agent selects its input through the verifier, not a duplicated checksum literal")
require('git","add","--","integration","config","docs","tests","scripts/qa' in developer_runner, "Developer Agent stages only approved source/config/docs/tests, not generated artifacts")
require('pull_request:' in workflow and '- "main"' in workflow and f'- "{TARGET_BRANCH}"' in workflow and "work/agent-native-integration" not in workflow, "integrated CI validates main and the designated upgrade branch")
require("build-integrated-agent-upgrade.py" in developer_runner, "Developer Agent invokes the integrated 16.2.18 builder")
require("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip" in developer_runner, "Developer Agent emits the distinct additive 16.2.18 upgrade")
require('git","add","--","integration","config","docs","tests","scripts/qa' in developer_runner, "Developer Agent stages only approved source/config/docs/tests, not generated artifacts")
require('pull_request:' in workflow and '- "main"' in workflow and '- "upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30"' in workflow and "work/agent-native-integration" not in workflow, "integrated installer CI validates main and the designated integrated-upgrade branch")
require("https://api.openai.com/v1/responses" not in developer_runner and "validate_provider_configuration" in developer_runner and "urllib.request.Request(endpoint" in developer_runner, "Developer Agent runner uses an Owner-selected HTTPS endpoint and hostname allowlist")
require("draft" in developer_runner, "Developer Agent-created PRs are created in Draft")

for token, message in [
    ("validate_archive", "builder validates ZIP paths, symlinks and CRC"),
    ("hmac.compare_digest", "builder uses constant-time SHA-256 comparisons"),
    ("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip", "builder emits a distinct upgrade artifact"),
    ("AGENT_TECHNOLOGY_UPGRADE_MANIFEST.json", "installer contains an embedded component/provenance manifest"),
    ("class-stockland-agent-gateway.php", "operational gateway is included in the plugin"),
    ("class-stockland-rest-sop-library.php", "ERP SOP document service is overlaid into the existing product"),
    ("resources/erp-sops/manifest.json", "Owner-approved ERP SOP library manifest is included"),
    ("erp_source_overlay", "the separately pinned ERP improvement source is tracked"),
    ("class-stockland-agent-provider-interface.php", "replaceable provider interface is included in the plugin"),
    ("class-stockland-agent-provider-config.php", "provider selection and endpoint policy are included in the plugin"),
    ("class-stockland-agent-attachment-intake.php", "bounded private multimodal attachment intake is included in the plugin"),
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
require('"class-stockland-agent-provider-interface.php"' in builder_text, "integrated builder overlays the provider-neutral contract")
require('"class-stockland-agent-attachment-intake.php"' in builder_text, "integrated builder overlays multimodal request intake")
require('ROOT / "config/providers.json"' in builder_text and 'includes/providers.json' in builder_text, "integrated installer packages the replaceable provider manifest")
require('"voice_session" in gateway and "voice_tool" in gateway', "live voice session and server-side tool callback routes are integrated")
require('"Stockland_Agent_Attachment_Intake::receive" in gateway', "chat requests integrate authenticated file intake")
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



automation_class = ROOT / "integration/stockland-agent-bridge/class-stockland-server-automation.php"
automation = automation_class.read_text(encoding="utf-8")
capacity_source = ROOT / "integration/stockland-agent-bridge/class-stockland-capacity.php"
require(not capacity_source.exists(), "historical full/standard/compact capacity profile source is removed from active integration")
require("Stockland_Capacity" not in automation and "class-stockland-capacity.php" not in automation, "native automation has no fixed-capacity profile dependency")
for token, message in [
    ("class Stockland_Server_Automation", "native PHP server automation class is present"),
    ("add_action( 'init', array( __CLASS__, 'request_tick' ), 99 )", "native due-work runner is registered on legitimate requests"),
    ("private static function has_due_work", "request runner checks for due jobs before execution"),
    ("SELECT 1 FROM", "due-work check reads only queue-job presence"),
    ("REQUEST_DRIVEN_DUE_WORK_QUEUE", "automation state identifies request-driven due-work execution"),
    ("external_scheduler_required", "an external scheduler is not required by the ERP"),
    ("execution_waits_for_next_request_when_idle", "idle work waits for the next legitimate request"),
    ("LOCK_TTL = 90", "scheduler uses an expiring atomic worker lock"),
    ("ON DUPLICATE KEY UPDATE option_value=IF", "scheduler lock acquisition is an atomic conditional MySQL upsert"),
    ("AND option_value=%s", "scheduler releases only its own matching lock token"),
    ("MAX_EVENTS = 100", "observability event ring is bounded separately from durable jobs"),
    ("stockland_agent_jobs", "automation jobs use a durable MySQL table"),
    ("stockland_agent_trigger_nonces", "signed trigger replay protection has a persistent nonce table"),
    ("public static function enqueue_task", "code-owned handlers can enqueue durable tasks"),
    ("private static function claim_job", "worker leases due jobs atomically"),
    ("private static function finish_job", "worker stores completion and retry state"),
    ("stockland_server_automation_execution_budget_ratio", "execution budget is derived from the active PHP execution window"),
    ("stockland_server_automation_memory_reserve_ratio", "worker derives memory reserve from actual PHP memory headroom"),
    ("hash_hmac( 'sha256'", "external trigger authenticates its timestamp, nonce and request body"),
    ("stockland_server_automation_tick", "scheduler invokes only code-registered PHP tick listeners"),
    ("stockland_server_automation_event_", "business events are delivered to internal PHP listeners"),
    ("daily_pos_staged", "Daily POS staging event is allow-listed"),
    ("daily_pos_released", "verified Daily POS release event is allow-listed"),
    ("product_master_staged", "Product Master staging event is allow-listed"),
    ("product_master_imported", "committed Product Master event is allow-listed"),
    ("'/system/server-automation'", "read-only server automation status endpoint is registered"),
    ("'/system/server-automation/trigger'", "signed server automation trigger is registered"),
    ("current_user_can( 'stockland_manage_settings' )", "automation status is restricted to settings administrators"),
]:
    require(token in automation, message)

require("wp_remote_get(" not in automation and "wp_remote_post(" not in automation, "scheduler does not create self-HTTP or remote requests")
require("curl_exec(" not in automation and "shell_exec(" not in automation and "exec(" not in automation, "scheduler does not invoke shell commands")
require("window.setInterval" not in automation and "setTimeout(" not in automation, "scheduler does not use browser timers")

conversation_store = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-conversation-store.php").read_text(encoding="utf-8")
gateway_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
provider_interface = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-provider-interface.php").read_text(encoding="utf-8")
provider_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php").read_text(encoding="utf-8")
attachment_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-attachment-intake.php").read_text(encoding="utf-8")
disposable_runner = (ROOT / "scripts/qa/run-disposable-wordpress-agent-install.sh").read_text(encoding="utf-8")
require("class-stockland-agent-conversation-store.php" in gateway_source, "Gateway loads the persistent conversation archive")
require("Stockland_Agent_Conversation_Store::append_message" in gateway_source, "assistant messages are stored in the MySQL archive")
require("Stockland_Agent_Conversation_Store::context_messages" in gateway_source, "provider context is selected from persistent history")
require("DAY_IN_SECONDS" not in gateway_source and "HISTORY_LIMIT" not in gateway_source, "the old one-day and 20-message history limits are removed")
require("CREATE TABLE " in conversation_store and "longtext NOT NULL" in conversation_store, "conversation messages use additive persistent MySQL storage")
require("public static function list_messages" in conversation_store and "public static function delete_conversation" in conversation_store, "conversation history is paginated and owner-deletable")
require("public function capabilities()" in provider_interface and "public function capabilities()" in provider_source, "every provider adapter declares its modality support")
require("provider_capabilities" in gateway_source, "Gateway reports capabilities declared by the selected provider")
require("Stockland_Agent_Attachment_Intake::limits()" in gateway_source, "browser upload budget comes from server-computed host/provider limits")
require("function limits()" in attachment_source and "ini_get( 'post_max_size' )" in attachment_source and "memory_get_usage( true )" in attachment_source, "attachment limits derive from actual PHP request and memory constraints")
require("MediaRecorder" in (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.js").read_text(encoding="utf-8"), "live assistant panel supports browser audio/video recording")
require("test-server-automation-queue-integration.php" in disposable_runner, "MariaDB/MySQL disposable install runs durable queue E2E")
require("test-agent-conversation-store-integration.php" in disposable_runner, "MariaDB/MySQL disposable install runs conversation archive E2E")
require("class-stockland-agent-conversation-store.php" in builder_text, "integrated installer packages the persistent conversation store")

require("DAILY_CHUNK   = 50" not in builder_text and "PRODUCT_CHUNK = 100" not in builder_text and "daily_pos_chunk_rows" not in builder_text, "overlay does not impose fixed importer row ceilings")
require("daily_stage_anchor" in builder_text and "product_stage_anchor" in builder_text, "builder attaches staged events to the existing PHP importer")
require("daily_commit_anchor" in builder_text and "product_commit_anchor" in builder_text, "builder attaches completion events to the existing PHP commit paths")
require("'POSTED' === (string) ( $verify['status'] ?? '' )" in builder_text, "Daily POS release event requires a verified POSTED result")
require("'POSTED' === (string) $status" in builder_text, "Product Master completion event requires a committed POSTED status")
require("class-stockland-server-automation.php" in builder_text and "automation_include" in builder_text, "native PHP automation is copied and loaded by the existing plugin bootstrap")
gateway = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
product_preview = gateway.split("public function preview_product_master", 1)[1].split("\n\t}\n\n\t/**", 1)[0]
pos_preview = gateway.split("public function preview_daily_pos", 1)[1].split("\n\t}\n\n\t/**", 1)[0]
require("$inner->set_file_params( $files )" in product_preview and "stockland/v16/import/products/preview" in product_preview, "Product Master upload is passed to its distinct canonical preview importer")
require("$inner->set_file_params( $files )" in pos_preview and "stockland/v16/import/daily-sales/preview" in pos_preview, "Daily POS upload remains on its distinct canonical preview importer")
require("commit" not in product_preview.lower() and "release" not in pos_preview.lower(), "Import preview handlers do not expose commit or release operations")
ui = (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.js").read_text(encoding="utf-8")
confirm_ui = ui.split("function renderPendingAction", 1)[1].split("function renderAttachmentTray", 1)[0]
require("fetch(config.action_confirm" in confirm_ui and "button.addEventListener" in confirm_ui, "Procurement proposals require a human click in the Stockland UI")
require('archive_path("includes/class-stockland-server-automation.php")' in builder_text, "native PHP automation is required in the integrated ZIP")
require('archive_path("includes/cli/stockland-erp-worker.php")' in builder_text, "first-party PHP CLI worker entry is packaged")
require('cli/stockland-erp-worker.php' in builder_text and 'Stockland_Server_Automation::cli_worker' in (ROOT / "integration/stockland-agent-bridge/cli/stockland-erp-worker.php").read_text(encoding="utf-8"), "worker has a direct PHP entrypoint and does not require WP-CLI")
require("class-stockland-agent-readonly-bridge.php" not in builder_text and "bridge_include" not in builder_text, "provider-specific signed bridge is not packaged")
require("runtime_source" not in builder_text and 'plugin_out / "agent-runtime/cloudflare/stockland-agent-runtime"' not in builder_text, "provider-specific Worker source is not copied into the installer")
require("build_sbom(ROOT)" in builder_text and "build_sbom(ROOT, runtime_source)" not in builder_text, "SBOM covers only installer build dependencies, not a cloud runtime")
require("ERP_OWNED_MYSQL_QUEUE_WITH_FIRST_PARTY_PHP_WORKER_AND_REQUEST_FALLBACK" in builder_text, "integrated manifest identifies the ERP-owned queue and first-party worker")
runtime_harness = ROOT / "scripts/qa/test-server-automation-runtime.php"
worker_harness = ROOT / "scripts/qa/test-first-party-php-worker.py"
static_runner = (ROOT / "scripts/qa/run-static-tests.sh").read_text(encoding="utf-8")
developer_runner = (ROOT / "scripts/developer-agent/run_task.py").read_text(encoding="utf-8")
require(runtime_harness.is_file(), "durable queue runtime harness is present")
require(worker_harness.is_file(), "direct PHP worker entrypoint harness is present")
require("test-server-automation-runtime.php" in static_runner, "static CI invokes the request-scheduler runtime harness")
require('"scripts/qa/test-server-automation-runtime.php"' in developer_runner, "Developer Agent cannot edit its mandatory automation runtime harness")
require("STOCKLAND_STANDALONE_WORDPRESS_PHP_MYSQL" in builder_text, "manifest identifies a standalone ERP rather than a host vendor")
require('"external_scheduler_dependency": False' in builder_text and '"provider_specific_runtime_in_installer": False' in builder_text, "manifest confirms no external scheduler or provider-specific runtime dependency")
require('name.startswith("agent-runtime/")' in builder_text, "builder rejects external runtime directories from the product installer")

intake_manifest = json.loads((ROOT / "intake/SOURCE_MANIFEST.json").read_text(encoding="utf-8"))
require(intake_manifest["target"]["automation_mode"] == "ERP_OWNED_MYSQL_QUEUE_WITH_FIRST_PARTY_PHP_WORKER_AND_REQUEST_FALLBACK", "intake manifest records the ERP-owned first-party worker")
require(intake_manifest["target"]["external_scheduler_dependency"] is False, "intake manifest records no external scheduler dependency")
require("daily_pos_chunk_rows" not in intake_manifest["target"] and "product_master_chunk_rows" not in intake_manifest["target"], "intake manifest does not impose fixed business import row caps")
require(intake_manifest["target"]["durable_operational_task_queue_enabled"] is True, "intake manifest records the native durable task queue")
require("TICK_INTERVAL" not in automation and "add_cron_schedule" not in automation and "ensure_scheduled" not in automation, "active ERP queue has no fixed periodic scheduler")
require(intake_manifest["target"]["provider_specific_runtime_in_installer"] is False, "intake manifest records no provider-specific runtime package")
require(intake_manifest["target"]["external_business_database_dependency"] is False, "intake manifest retains one ERP business database")
require((ROOT / "deploy/systemd/stockland-erp-worker.service.example").is_file(), "generic ERP-owned worker supervision example is present")
require((ROOT / "docs/operations/first-party-worker-operations.md").is_file(), "first-party worker operations runbook is present")
require((ROOT / "intake/STOCKLAND_ERP_INTELLIGENT_TECHNOLOGY_LAYER_2026-11-29.md").is_file(), "source technology-layer specification is preserved verbatim")
require((ROOT / "intake/16.2.18_CANONICAL_BASELINE_AND_BUILD_ORDER_2026-11-28.md").is_file(), "16.2.18 baseline/build-order reference is preserved")

if errors:
    print(f"INTEGRATED AGENT UPGRADE CONTRACT FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    raise SystemExit(1)
print("INTEGRATED AGENT UPGRADE CONTRACT PASS")
