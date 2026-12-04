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
require(config.get("repository_snapshot_role") == "historical_development_snapshot_not_active_build_input", "the committed 22b installer is explicitly a historical development snapshot only")
require(config.get("expected_sha256") == EXPECTED_LEGACY_SNAPSHOT_SHA, "historical development snapshot keeps its original checksum unchanged")
require(hashlib.sha256((ROOT / config["repository_path"]).read_bytes()).hexdigest() == EXPECTED_LEGACY_SNAPSHOT_SHA, "historical development ZIP bytes remain unchanged")
require(config.get("immutable_source") is True, "historical ZIP is immutable")
require(config.get("target_plugin_version") == "16.2.18", "upgrade keeps product identity 16.2.18")
require(canonical_source.get("repository") == "aistockland-web/Erp-version-16.1.89" and canonical_source.get("branch") == EXPECTED_CANONICAL_BRANCH, "source selection is the exact canonical ERP delivery branch")
require(owner_reference.get("artifact_id") == EXPECTED_OWNER_ARTIFACT_ID, "Owner reference artifact ID is retained separately")
require(owner_reference.get("inner_installer_sha256") == EXPECTED_OWNER_REFERENCE_SHA, "Owner reference inner SHA-256 is preserved")
require(owner_reference.get("outer_artifact_sha256") == EXPECTED_OWNER_OUTER_SHA, "Owner reference outer artifact SHA-256 is preserved")
require(owner_reference.get("immutable") is True, "Owner reference remains immutable")

TARGET_BRANCH = "main"
require(f"const BASE_REF = '{TARGET_BRANCH}';" in developer_admin, "Admin Developer Agent task PRs target the main cumulative delivery branch")
require(f'BASE_REF!="{TARGET_BRANCH}"' in developer_runner, "isolated Developer Agent runner rejects unapproved task bases")
require(f'test "$BASE_REF" = "{TARGET_BRANCH}"' in developer_workflow, "Developer Agent workflow validates the exact main workbench base")
require("repository: aistockland-web/Erp-version-16.1.89" in workflow and f"ref: {EXPECTED_CANONICAL_BRANCH}" in workflow, "integrated CI checks out the exact canonical ERP repository branch")
require("repository: aistockland-web/Erp-version-16.1.89" in developer_workflow and f"ref: {EXPECTED_CANONICAL_BRANCH}" in developer_workflow, "in-product Developer Agent checks out the same canonical ERP branch")
require("scripts/release/build_master_installer.py --update-manifest" in workflow, "integrated CI builds the master ZIP from exact source checkout and regenerates its manifest")
require("scripts/release/build_master_installer.py --update-manifest" in developer_workflow, "Developer Agent builds the master ZIP from the exact source checkout")
require("--source-repository-commit" in workflow and "--source-repository-branch" in workflow and "$BASE_INSTALLER_SHA" in workflow, "integrated builder receives exact source commit, branch and generated installer SHA")
require("--source-repository-commit" in developer_runner and "--source-repository-branch" in developer_runner and "BASE_INSTALLER_SHA" in developer_runner, "Developer Agent records exact canonical source identity and digest")
require("source_repository_commit" in builder_text and "source_repository_branch" in builder_text, "overlay manifest and receipt bind output to canonical source commit and branch")
require('parser.add_argument("--expected-sha256", required=True' in builder_text, "every overlay build requires an explicit generated source ZIP SHA-256")
require("manifest_source_commit" in builder_text and "does not match the requested canonical checkout commit" in builder_text, "builder cross-checks the ZIP embedded release manifest against the exact checkout SHA")
require("--source-build-id" in workflow and "--source-build-id" in developer_runner, "build provenance uses an explicit source build identity, not a fabricated artifact ID")
require(EXPECTED_CANONICAL_BRANCH in builder_text, "overlay builder rejects source branches outside canonical policy")
require("22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6" not in workflow, "integrated CI never selects the historical development snapshot")
require("22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6" not in developer_workflow, "Developer Agent never selects the historical development snapshot")
require("22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6" not in developer_runner, "Developer Agent runner does not pin the historical development snapshot")
require("build-integrated-agent-upgrade.py" in developer_runner, "Developer Agent invokes the integrated 16.2.18 builder")
require("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip" in developer_runner, "Developer Agent emits the distinct additive 16.2.18 upgrade")
require('git","add","--","integration","config","docs","tests","scripts/qa' in developer_runner, "Developer Agent stages only approved source/config/docs/tests, not generated artifacts")
require('pull_request:' in workflow and '- "main"' in workflow and "work/agent-native-integration" not in workflow and "upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30" not in workflow, "integrated installer CI validates PRs against main and publishes on main pushes")
require("https://api.openai.com/v1/responses" not in developer_runner and "validate_provider_configuration" in developer_runner and "urllib.request.Request(endpoint" in developer_runner, "Developer Agent runner uses an Owner-selected HTTPS endpoint and hostname allowlist")
require("draft" in developer_runner, "Developer Agent-created PRs are created in Draft")

for token, message in [
    ("validate_archive", "builder validates ZIP paths, symlinks and CRC"),
    ("hmac.compare_digest", "builder uses constant-time SHA-256 comparisons"),
    ("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip", "builder emits a distinct upgrade artifact"),
    ("AGENT_TECHNOLOGY_UPGRADE_MANIFEST.json", "installer contains an embedded component/provenance manifest"),
    ("class-stockland-agent-gateway.php", "operational gateway is included in the plugin"),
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

# The human-readable installer note must be generated from this exact build's
# source/overlay identities and must never repeat stale hard-coded provenance.
readme_start = builder_text.find('upgrade_readme = f"""')
readme_end = builder_text.find("write_text(plugin_out / README_NAME, upgrade_readme)", readme_start)
readme_generator = builder_text[readme_start:readme_end] if readme_start >= 0 and readme_end > readme_start else ""
require(bool(readme_generator), "package README is generated by the integrated builder")
for token, message in [
    ("{source_branch}", "package README binds the canonical source branch dynamically"),
    ("{source_commit}", "package README binds the canonical source commit dynamically"),
    ("{source_hash_before}", "package README binds the fresh source installer SHA-256 dynamically"),
    ("{source_zip.stat().st_size}", "package README binds the fresh source installer byte size dynamically"),
    ("{branch}", "package README binds the workbench branch dynamically"),
    ("{commit}", "package README binds the exact workbench commit dynamically"),
    ("adjacent .sha256 sidecar", "package README directs operators to the post-build package checksum sidecar"),
    ("owner_reference.get", "package README reports the Owner reference independently"),
    ("Vector/semantic retrieval, embeddings and RAG are not included", "package README states the document retrieval boundary accurately"),
    ("NEEDS_OCR", "package README records the optional OCR fallback status"),
]:
    require(token in readme_generator, message)
for stale in [
    "75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da",
    "471bfc55a4100b2b3fe330de305c50e3f3941515",
]:
    require(stale not in builder_text, f"package README builder contains no stale hard-coded source identity: {stale[:12]}")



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
require(
    'ledger_invoice_anchor = """' in builder_text
    and "Stockland_Money::multiply( $q, $price )" in builder_text
    and "Stockland_Money::multiply( $q, $prod['purchase_cost'] )" in builder_text
    and "'WHOLESALE_SALE', -$q, 'wholesale_sale'" in builder_text
    and "Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $q," in builder_text
    and "'quantity'           => $q," in builder_text
    and "Stockland_Ledger::record( $wh, $sku, 'WHOLESALE_SALE', -$quantity_raw," in builder_text
    and "Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $quantity_raw," in builder_text
    and "Stockland_Money::multiply( $quantity_raw, $price )" in builder_text
    and "Stockland_Money::multiply( $quantity_raw, $prod['purchase_cost'] )" in builder_text
    and "'quantity'           => $quantity_raw," in builder_text,
    "wholesale installer overlay maps the validated two-decimal quantity consistently through gross, COGS, order, stock ledger and audit",
)
require(
    """variant_identity_anchor = "'variant_id'         => (int) $prod['variant_id'],""" in builder_text
    and "public static function upgrade_wholesale_sales_variant_identity()" in builder_text
    and "ALTER TABLE %i ADD COLUMN %i BIGINT UNSIGNED NULL AFTER %i" in builder_text
    and "UPDATE %i AS ws" in builder_text,
    "wholesale installer preserves Product Master variant identity and applies an additive, verified legacy schema migration",
)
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
