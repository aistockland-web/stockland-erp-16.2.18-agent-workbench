#!/usr/bin/env python3
"""Contract tests for the Owner-source, in-product agent upgrade package."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_SOURCE_SHA = "22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6"
EXPECTED_SOURCE_PATH = "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"
EXPECTED_INPUT_REPOSITORY = "aistockland-web/stockland-erp-16.2.18-agent-workbench"
EXPECTED_INPUT_BRANCH = "main"
EXPECTED_OWNER_REFERENCE_SHA = "54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601"
EXPECTED_OWNER_OUTER_SHA = "051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879"
EXPECTED_OWNER_ARTIFACT_ID = "14764621822"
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
distribution_verifier = (ROOT / "scripts/qa/verify-committed-distribution.py").read_text(encoding="utf-8")
developer_admin = (ROOT / "integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php").read_text(encoding="utf-8")
payroll_e2e = (ROOT / "scripts/qa/business-e2e/s16_payroll_cycle.php").read_text(encoding="utf-8")

owner_reference = config.get("owner_protected_reference", {})
source_input_repository = config.get("input_repository", "")
require(config.get("repository_path") == EXPECTED_SOURCE_PATH, "the in-repository installer is the configured ERP 16.2.18 build input")
require(config.get("repository_sidecar_path") == EXPECTED_SOURCE_PATH + ".sha256", "the immutable installer checksum sidecar is explicitly configured")
require(source_input_repository == EXPECTED_INPUT_REPOSITORY and config.get("input_branch") == EXPECTED_INPUT_BRANCH, "the active source is this repository on main, not a second ERP repository")
require(config.get("input_role") == "active_immutable_build_input", "the committed 16.2.18 installer is explicitly the active immutable build input")
require(config.get("expected_sha256") == EXPECTED_SOURCE_SHA, "the original committed 16.2.18 installer SHA-256 is preserved")
require(hashlib.sha256((ROOT / config["repository_path"]).read_bytes()).hexdigest() == EXPECTED_SOURCE_SHA, "the in-repository installer bytes still match their immutable checksum")
require((ROOT / config["repository_sidecar_path"]).read_text(encoding="utf-8").split()[0] == EXPECTED_SOURCE_SHA, "the committed installer sidecar matches the immutable source hash")
require(config.get("immutable_source") is True and config.get("target_plugin_version") == "16.2.18", "the one existing ERP product installer remains immutable and version 16.2.18")
require(owner_reference.get("artifact_id") == EXPECTED_OWNER_ARTIFACT_ID, "Owner reference artifact ID is retained separately")
require(owner_reference.get("inner_installer_sha256") == EXPECTED_OWNER_REFERENCE_SHA, "Owner reference inner SHA-256 is preserved")
require(owner_reference.get("outer_artifact_sha256") == EXPECTED_OWNER_OUTER_SHA, "Owner reference outer artifact SHA-256 is preserved")
require(owner_reference.get("immutable") is True, "Owner reference remains immutable")

TARGET_BRANCH = "main"
require(f"const BASE_REF = '{TARGET_BRANCH}';" in developer_admin, "Admin Developer Agent task PRs target the main cumulative delivery branch")
require(f'BASE_REF!="{TARGET_BRANCH}"' in developer_runner, "isolated Developer Agent runner rejects unapproved task bases")
require(f'test "$BASE_REF" = "{TARGET_BRANCH}"' in developer_workflow, "Developer Agent workflow validates the exact main workbench base")
require("installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip" in workflow and "sha256sum -c" in workflow, "integrated CI verifies the immutable installer and sidecar from this repository")
require("installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip" in developer_workflow and "sha256sum -c" in developer_workflow, "Developer Agent verifies the same immutable in-repository installer")
require("aistockland-web/Erp-version-16.1.89" in workflow and "86be7c124e891bde4110b1644c8cff571a2fe012" in workflow and "path: product-source" in workflow and "persist-credentials: false" in workflow and "test-only" in workflow, "business regression fixtures are pinned, credential-free test-only input and are not the ERP build source")
require("BASE_INSTALLER_SHA" in workflow and '"installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"' in workflow and "product-source" not in builder_text, "integrated ERP build continues to use only the immutable in-repository installer, never the test fixture checkout")
require("aistockland-web/Erp-version-16.1.89" not in developer_workflow and "product-source" not in developer_workflow, "Developer Agent does not check out or substitute the historical external ERP repository")
require("git log -1 --format=%H -- \"$INSTALLER\"" in workflow and "git log -1 --format=%H -- \"$INSTALLER\"" in developer_workflow, "both workflows record the exact commit that stores the immutable installer")
require("--source-repository-commit" in workflow and "--source-repository-branch" in workflow and "$BASE_INSTALLER_SHA" in workflow, "integrated builder receives the in-repository input commit, branch and exact installer SHA")
require("--source-repository-commit" in developer_runner and "--source-repository-branch" in developer_runner and 'config.get("expected_sha256",' in developer_runner, "Developer Agent records and verifies the same in-repository source identity")
require("input_repository" in builder_text and "input_path" in builder_text and "input_commit" in builder_text and "original_release_lineage" in builder_text, "overlay manifest binds input identity and preserves original embedded release lineage separately")
require('parser.add_argument("--expected-sha256", required=True' in builder_text, "every overlay build requires the exact immutable source installer SHA-256")
require("source_git_result" in builder_text and "does not contain the exact immutable repository installer" in builder_text, "builder verifies the source commit actually contains the immutable installer")
require("--expected-source-branch" in workflow and 'INPUT_BRANCH = "main"' in distribution_verifier and "source_input_branch" in distribution_verifier, "distribution verifier enforces the configured main-branch input")
require("--source-build-id" in workflow and "--source-build-id" in developer_runner, "build provenance uses an explicit in-repository installer identity")
require("22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6" not in developer_runner, "Developer Agent reads the configured immutable checksum instead of embedding a second copy")
require("build-integrated-agent-upgrade.py" in developer_runner, "Developer Agent invokes the integrated 16.2.18 builder")
require("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip" in developer_runner, "Developer Agent emits the distinct additive 16.2.18 upgrade")
require('git","add","--","integration","config","docs","tests","scripts/qa' in developer_runner, "Developer Agent stages only approved source/config/docs/tests, not generated artifacts")
require('pull_request:' in workflow and '- "main"' in workflow and "work/agent-native-integration" not in workflow and "upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30" not in workflow, "integrated installer CI validates PRs against main and publishes on main pushes")
require("https://api.openai.com/v1/responses" not in developer_runner and "validate_provider_configuration" in developer_runner and "PROVIDER_ALLOWED_HOSTS" in developer_runner and "safe_provider_post(" in developer_runner, "Developer Agent runner uses an Owner-selected HTTPS endpoint and hostname allowlist")
require("safe_https_post(" in developer_runner and "socket.getaddrinfo(host, port" in developer_runner and "raw_socket.connect(sockaddr)" in developer_runner, "Developer Agent outbound requests use DNS-pinned connections to validated public addresses")
require("if not address.is_global" in developer_runner and "server_hostname=host" in developer_runner and "response.status < 200 or response.status >= 300" in developer_runner, "Developer Agent outbound HTTPS verifies public DNS, TLS hostname and successful non-redirect responses")
require("urllib.request" not in developer_runner, "Developer Agent runner has no generic URL opener outside the pinned transport")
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
    ("def replace_exact_anchor(", "builder uses fail-closed one-match source patches"),
    ("def validate_exact_anchor_build(", "builder validates the assembled plugin before packaging"),
    ("exact_anchor_validation = validate_exact_anchor_build(plugin_out, bootstrap_anchor)", "builder runs exact-anchor validation before ZIP creation"),
    ("exact_anchor_build_validation", "build receipt and embedded manifest record anchor validation"),
]:
    require(token in builder_text, message)

require('"provider_enabled_by_default": False' in builder_text, "provider stays disabled until Owner configures it")
require('"secrets_included": False' in builder_text, "no secrets are bundled")
require('"business_posting_by_agent": False' in builder_text, "operational agents cannot post business transactions")
require('"class-stockland-agent-provider-interface.php"' in builder_text, "integrated builder overlays the provider-neutral contract")
require('"class-stockland-agent-attachment-intake.php"' in builder_text, "integrated builder overlays multimodal request intake")
require('"class-stockland-agent-capability-rate-limiter.php": plugin_out / "includes/class-stockland-agent-capability-rate-limiter.php"' in builder_text, "integrated installer copies the atomic per-capability rate limiter into the existing ERP plugin")
require('archive_path("includes/class-stockland-agent-capability-rate-limiter.php")' in builder_text, "integrated ZIP requires the per-capability rate limiter file")
rate_limiter = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-capability-rate-limiter.php").read_text(encoding="utf-8")
require("INSERT IGNORE INTO {$table}" in rate_limiter and "hit_count < %d" in rate_limiter and "The tool was not executed" in rate_limiter, "packaged rate limits use an atomic MySQL counter and fail closed")
require('ROOT / "config/providers.json"' in builder_text and 'includes/providers.json' in builder_text, "integrated installer packages the replaceable provider manifest")
require('"voice_session" in gateway and "voice_tool" in gateway', "live voice session and server-side tool callback routes are integrated")
require('"Stockland_Agent_Attachment_Intake::receive" in gateway', "chat requests integrate authenticated file intake")
require('"generic_sql_or_crud": False' in builder_text, "no generic SQL/CRUD capability is bundled")

sop_source = (ROOT / "integration/stockland-agent-bridge/class-rest-sop-library.php").read_text(encoding="utf-8")
sop_manifest_source = json.loads((ROOT / "integration/stockland-agent-bridge/resources/erp-sops/manifest.json").read_text(encoding="utf-8"))
sop_ui_source = (ROOT / "integration/stockland-agent-bridge/assets/sop-library-ui.js").read_text(encoding="utf-8")
sop_css_source = (ROOT / "integration/stockland-agent-bridge/assets/sop-library.css").read_text(encoding="utf-8")
require('sop_ui_path = bridge / "assets/sop-library-ui.js"' in builder_text and 'sop_css_path = bridge / "assets/sop-library.css"' in builder_text, "integrated builder consumes the dedicated SOP UI and responsive stylesheet overlays")
for marker in ("function hrlcSopLibrary(d)", "async function openStocklandSopEditor", "async function openStocklandSopHistory", "function bindSopLibrary", "Publish approved revision", "Version history", "Document language"):
    require(marker in sop_ui_source, "SOP screen provides searchable, editable, multilingual and versioned actions: " + marker)
for marker in ("#hrPage .sl-sop-row{", ".sl-sop-editor{", ".sl-sop-history{", "@media(max-width:760px)", "@media(max-width:480px)"):
    require(marker in sop_css_source, "SOP screen has responsive UI styling: " + marker)
require('out+=hrlcSopLibrary(d);' in builder_text and "api16('/hr/sops')" in builder_text and "bindSopLibrary()" in builder_text, "integrated builder mounts, loads and binds the SOP catalogue in the existing HR screen")
require('sop_ui_anchor = "function bind(){"' in builder_text and "app_js_text = app_js_text.replace(sop_ui_anchor, sop_ui_text" in builder_text, "SOP UI overlay is mounted once into the existing ERP app shell")
require("sop_ui_helpers" not in builder_text and "sop_library_ui =" not in builder_text and "sop_handlers =" not in builder_text, "one SOP UI implementation owns the catalogue, editor and history handlers")

require('"class-rest-sop-library.php": plugin_out / "includes/rest/class-rest-sop-library.php"' in builder_text, "integrated builder overlays the complete HR SOP document lifecycle API")
css_source_read = builder_text.index('final_module_text = final_css_module.read_text(encoding="utf-8")')
sop_css_append = builder_text.index('if sop_css_marker not in final_module_text:')
brand_css_append = builder_text.index('if brand_css_marker not in final_module_text:')
require(css_source_read < sop_css_append < brand_css_append, "ordered CSS source is initialized before SOP and branding style overlays")
require('alt=\"\\${esc(state.boot.settings.business_name||\'Company logo\')}' not in builder_text, "editable logo alt text is evaluated as a JavaScript template expression")
require('"resources/erp-sops/manifest.json"' in builder_text and 'plugin_out / "resources/erp-sops/manifest.json"' in builder_text, "integrated builder carries the explicit approved SOP manifest")
for marker in ("public function sop_content(", "public function sop_history(", "public function revise_sop(", "public function download_sop(", "Stockland_HR_Private_Vault::store_content(", "Stockland_Audit::log("):
    require(marker in sop_source, "SOP service implements the authorized, encrypted and audited lifecycle: " + marker)
require(sop_manifest_source.get("status") == "APPROVED" and sop_manifest_source.get("owner_approval", {}).get("status") == "APPROVED" and len(sop_manifest_source.get("documents", [])) == 24, "SOP overlay manifest declares 24 Owner-approved baseline procedures")
require("v1.0-DRAFT/not effective" not in sop_manifest_source.get("approval_note", ""), "SOP manifest does not contradict its Owner-approved status")
require("'stockland_sop_version_exists'" in sop_source and "next version number.', 400 );" in sop_source, "duplicate SOP version labels are rejected by the documented validation contract")
require('packaged_sop_library = built.read(archive_path("includes/rest/class-rest-sop-library.php"))' in builder_text and 'packaged_sop_manifest = json.loads' in builder_text, "installer build verifies the SOP API and approved manifest inside the final ZIP")

brand_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-brand.php").read_text(encoding="utf-8")
require('"class-stockland-brand.php": plugin_out / "includes/class-stockland-brand.php"' in builder_text, "integrated builder copies the editable company identity class")
require('archive_path("includes/class-stockland-brand.php")' in builder_text and 'required.add(archive_path("includes/class-stockland-brand.php"))' in builder_text, "integrated installer requires the company identity class in its final archive")
require('brand_include = "require_once STOCKLAND_PLUGIN_DIR . \'includes/class-stockland-brand.php\';"' in builder_text, "company identity class is loaded before the ERP frontend")
require("function filter_bootstrap_response" in brand_source and "rest_post_dispatch" in brand_source, "company identity is added to the authenticated ERP bootstrap")
require("function store_logo" in brand_source and "MAX_LOGO_BYTES" in brand_source and "wp_check_filetype_and_ext" in brand_source, "logo upload verifies actual image type and enforces a strict size bound")
require("function save_setting" in brand_source and "'business_name' => 120" in brand_source and "'brand_short_name' => 24" in brand_source and "'tagline' => 180" in brand_source, "brand persistence allowlists keys and bounds lengths")
require("brand_logo_upload" in builder_text and "brand_logo_reset" in builder_text and "current_user_can( 'stockland_manage_settings' )" in builder_text, "logo upload/reset routes require the native ERP settings permission")
require("'brand_short_name' === $k ? 24" in builder_text and "'tagline' === $k ? 180" in builder_text, "ERP settings API enforces company identity field-specific length limits")
require("brandLogoUpload" in builder_text and "brandLogoReset" in builder_text and "bindBrandLogo" in builder_text, "ERP Settings UI provides working logo upload and reset actions")
require("Stockland_Brand::product_name()" in builder_text and "Stockland_Brand::logo_url()" in builder_text and "Stockland_Brand::payload()" in builder_text, "branding flows through the login, ERP frontend, PWA and bootstrap")
require('"14-table-holders-legacy-colors.css"' in builder_text and "ordered_css_chunks" in builder_text, "branding styles are stored in an ordered CSS source module")
require("write_text(app_css, rebuilt_app_css)" in builder_text and "write_text(app_min_css, normalize_css(rebuilt_app_css))" in builder_text, "compiled and minified CSS are rebuilt deterministically from ordered source modules")


# Exercise the ZIP path guard directly without needing an installed WordPress site.
spec = importlib.util.spec_from_file_location("integrated_builder", ROOT / "scripts/build/build-integrated-agent-upgrade.py")
module = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(module)

# Validate the active MCP gateway with the same fail-closed function used by the final ZIP builder.
mcp_gateway_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
require(
    "def validate_mcp_protocol_2026_07_28(gateway_source: str) -> dict:" in builder_text
    and "mcp_protocol_validation = validate_mcp_protocol_2026_07_28(packaged_gateway)" in builder_text,
    "integrated builder validates the MCP contract from the final packaged gateway, not only source files",
)
try:
    mcp_evidence = module.validate_mcp_protocol_2026_07_28(mcp_gateway_source)
    require(mcp_evidence.get("status") == "PASS", "MCP 2026-07-28 source gateway passes the same validator used against the final ZIP")
    require(mcp_evidence.get("complete_result_branches") == 4, "MCP builder evidence counts all four complete-result paths")
except Exception as exc:
    require(False, "MCP 2026-07-28 builder validator accepts the patched gateway: " + str(exc))

# Exact-anchor regression: drift one dispatch anchor and require the build validator to reject it.
mcp_drifted_gateway = mcp_gateway_source.replace(
    "if ( 'server/discover' === $rpc_method )",
    "if ( 'server/discovery-drift' === $rpc_method )",
    1,
)
mcp_drift_rejected = False
try:
    module.validate_mcp_protocol_2026_07_28(mcp_drifted_gateway)
except module.BuildError:
    mcp_drift_rejected = True
require(mcp_drift_rejected, "MCP final-ZIP build gate fails closed when the exact server/discover anchor drifts")

# Standard HTTP routing and protocol-version failures must keep their specification error codes.
mcp_bad_header_error = mcp_gateway_source.replace("'code' => -32020", "'code' => -32600", 1)
mcp_bad_header_error_rejected = False
try:
    module.validate_mcp_protocol_2026_07_28(mcp_bad_header_error)
except module.BuildError:
    mcp_bad_header_error_rejected = True
require(mcp_bad_header_error_rejected, "MCP final-ZIP build gate rejects a regressed SEP-2243 HeaderMismatch error code")

mcp_bad_version_error = mcp_gateway_source.replace("'code' => -32022", "'code' => -32600", 1)
mcp_bad_version_error_rejected = False
try:
    module.validate_mcp_protocol_2026_07_28(mcp_bad_version_error)
except module.BuildError:
    mcp_bad_version_error_rejected = True
require(mcp_bad_version_error_rejected, "MCP final-ZIP build gate rejects a regressed UnsupportedProtocolVersion error code")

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
    ("LOCK_TTL = 300", "scheduler uses a renewable expiring atomic worker lock"),
    ("DEFAULT_JOB_LEASE_SECONDS = 420", "durable jobs receive a bounded renewable default lease"),
    ("private static function renew_tick_lock", "queue tick lock renewal is fenced to the current worker"),
    ("public static function renew_job_lease", "job lease renewal is fenced to its current lease token"),
    ("'renew_lease' => static function", "trusted task handlers receive an explicit lease heartbeat callback"),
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

require("def apply_business_integrity_hardening(plugin_root: Path) -> dict:" in builder_text, "installer builder carries the guarded real ERP business-integrity transformation")
require("business_integrity_hardening = apply_business_integrity_hardening(plugin_out)" in builder_text, "business-integrity fixes are applied to the exact immutable ERP installer during package assembly")
require('"business_integrity_hardening": business_integrity_hardening' in builder_text, "business-integrity evidence is recorded in the package manifest")
require("audit chain verification could not complete because the audit log read failed" in builder_text.lower(), "audit verification fails closed on database read errors")
require("inventory_variant_" in builder_text and "acquire_named_lock" in builder_text and "rebuild_balance_for_variant" in builder_text, "inventory ledger appends and rebuilds serialize by immutable product variant")
require("seen_minor" in builder_text and "at most two decimal places" in builder_text and "idempotency_key_required" in builder_text, "requisition line quantities are validated and exact-decimal/idempotent")
require("Payroll run lock/read failed." in builder_text and "FOR UPDATE" in builder_text and "'PENDING' !== (string) $i['status']" in builder_text, "payroll batch creation and recipient outcomes are transactionally serialized and immutable")
require("Could not verify recipient outcomes before calculating the payout batch state." in builder_text, "payroll recipient outcome reads fail closed when the database query fails")
require("public function get_registered_capability_names()" in builder_text and "$gateway->get_registered_capability_names()" in builder_text, "Developer Agent uses a public gateway registry interface")
require("public static function remote_post(" in builder_text and "wp_safe_remote_post( $url, $args )" in builder_text, "installer builder verifies the shared safe provider transport in the packaged product")
require("Packaged OpenAI Responses, transcription and Realtime calls must use the centralized safe provider transport." in builder_text, "package build rejects raw OpenAI network calls")
require("Packaged OpenRouter calls must use the centralized safe provider transport." in builder_text, "package build rejects raw OpenRouter network calls")
require("SYNTHETIC DATA ONLY" in payroll_e2e and "NOT Ethiopian law" in payroll_e2e, "payroll E2E test data is clearly isolated from Ethiopian statutory rules")
require("pending_retry" in payroll_e2e and "cannot re-instruct recipients while first-batch outcomes are still PENDING" in payroll_e2e, "payroll E2E covers pending payout exclusion from retry batches")
require("recorded FAILED recipient outcome cannot be overwritten" in payroll_e2e, "payroll E2E covers immutable recorded payout outcomes")
for packaged_marker in (
    'packaged_audit = built.read(archive_path("includes/class-stockland-audit.php"))',
    'packaged_ledger = built.read(archive_path("includes/class-stockland-ledger.php"))',
    'packaged_requisition = built.read(archive_path("includes/class-stockland-requisition-service.php"))',
    'packaged_payroll = built.read(archive_path("includes/rest/class-rest-hr-payroll-cycle.php"))',
):
    require(packaged_marker in builder_text, "built installer verifies its packaged ERP audit, ledger, requisition and payroll services: " + packaged_marker)

require('"provider_enabled_by_default": False' in builder_text, "provider stays disabled until Owner configures it")
require('"secrets_included": False' in builder_text, "no secrets are bundled")
require('"business_posting_by_agent": False' in builder_text, "operational agents cannot post business transactions")
require('"class-stockland-agent-provider-interface.php"' in builder_text, "integrated builder overlays the provider-neutral contract")
require('"class-stockland-agent-attachment-intake.php"' in builder_text, "integrated builder overlays multimodal request intake")
require('"class-stockland-agent-capability-rate-limiter.php": plugin_out / "includes/class-stockland-agent-capability-rate-limiter.php"' in builder_text, "integrated installer copies the atomic per-capability rate limiter into the existing ERP plugin")
require('archive_path("includes/class-stockland-agent-capability-rate-limiter.php")' in builder_text, "integrated ZIP requires the per-capability rate limiter file")
rate_limiter = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-capability-rate-limiter.php").read_text(encoding="utf-8")
require("INSERT IGNORE INTO {$table}" in rate_limiter and "hit_count < %d" in rate_limiter and "The tool was not executed" in rate_limiter, "packaged rate limits use an atomic MySQL counter and fail closed")
require('ROOT / "config/providers.json"' in builder_text and 'includes/providers.json' in builder_text, "integrated installer packages the replaceable provider manifest")
require('"voice_session" in gateway and "voice_tool" in gateway', "live voice session and server-side tool callback routes are integrated")
require('"Stockland_Agent_Attachment_Intake::receive" in gateway', "chat requests integrate authenticated file intake")
require('"generic_sql_or_crud": False' in builder_text, "no generic SQL/CRUD capability is bundled")

sop_source = (ROOT / "integration/stockland-agent-bridge/class-rest-sop-library.php").read_text(encoding="utf-8")
sop_manifest_source = json.loads((ROOT / "integration/stockland-agent-bridge/resources/erp-sops/manifest.json").read_text(encoding="utf-8"))
sop_ui_source = (ROOT / "integration/stockland-agent-bridge/assets/sop-library-ui.js").read_text(encoding="utf-8")
sop_css_source = (ROOT / "integration/stockland-agent-bridge/assets/sop-library.css").read_text(encoding="utf-8")
require('sop_ui_path = bridge / "assets/sop-library-ui.js"' in builder_text and 'sop_css_path = bridge / "assets/sop-library.css"' in builder_text, "integrated builder consumes the dedicated SOP UI and responsive stylesheet overlays")
for marker in ("function hrlcSopLibrary(d)", "async function openStocklandSopEditor", "async function openStocklandSopHistory", "function bindSopLibrary", "Publish approved revision", "Version history", "Document language"):
    require(marker in sop_ui_source, "SOP screen provides searchable, editable, multilingual and versioned actions: " + marker)
for marker in ("#hrPage .sl-sop-row{", ".sl-sop-editor{", ".sl-sop-history{", "@media(max-width:760px)", "@media(max-width:480px)"):
    require(marker in sop_css_source, "SOP screen has responsive UI styling: " + marker)
require('out+=hrlcSopLibrary(d);' in builder_text and "api16('/hr/sops')" in builder_text and "bindSopLibrary()" in builder_text, "integrated builder mounts, loads and binds the SOP catalogue in the existing HR screen")
require('sop_ui_anchor = "function bind(){"' in builder_text and "app_js_text = app_js_text.replace(sop_ui_anchor, sop_ui_text" in builder_text, "SOP UI overlay is mounted once into the existing ERP app shell")
require("sop_ui_helpers" not in builder_text and "sop_library_ui =" not in builder_text and "sop_handlers =" not in builder_text, "one SOP UI implementation owns the catalogue, editor and history handlers")

require('"class-rest-sop-library.php": plugin_out / "includes/rest/class-rest-sop-library.php"' in builder_text, "integrated builder overlays the complete HR SOP document lifecycle API")
css_source_read = builder_text.index('final_module_text = final_css_module.read_text(encoding="utf-8")')
sop_css_append = builder_text.index('if sop_css_marker not in final_module_text:')
brand_css_append = builder_text.index('if brand_css_marker not in final_module_text:')
require(css_source_read < sop_css_append < brand_css_append, "ordered CSS source is initialized before SOP and branding style overlays")
require('alt=\"\\${esc(state.boot.settings.business_name||\'Company logo\')}' not in builder_text, "editable logo alt text is evaluated as a JavaScript template expression")
require('"resources/erp-sops/manifest.json"' in builder_text and 'plugin_out / "resources/erp-sops/manifest.json"' in builder_text, "integrated builder carries the explicit approved SOP manifest")
for marker in ("public function sop_content(", "public function sop_history(", "public function revise_sop(", "public function download_sop(", "Stockland_HR_Private_Vault::store_content(", "Stockland_Audit::log("):
    require(marker in sop_source, "SOP service implements the authorized, encrypted and audited lifecycle: " + marker)
require(sop_manifest_source.get("status") == "APPROVED" and sop_manifest_source.get("owner_approval", {}).get("status") == "APPROVED" and len(sop_manifest_source.get("documents", [])) == 24, "SOP overlay manifest declares 24 Owner-approved baseline procedures")
require("v1.0-DRAFT/not effective" not in sop_manifest_source.get("approval_note", ""), "SOP manifest does not contradict its Owner-approved status")
require("'stockland_sop_version_exists'" in sop_source and "next version number.', 400 );" in sop_source, "duplicate SOP version labels are rejected by the documented validation contract")
require('packaged_sop_library = built.read(archive_path("includes/rest/class-rest-sop-library.php"))' in builder_text and 'packaged_sop_manifest = json.loads' in builder_text, "installer build verifies the SOP API and approved manifest inside the final ZIP")

brand_source = (ROOT / "integration/stockland-agent-bridge/class-stockland-brand.php").read_text(encoding="utf-8")
require('"class-stockland-brand.php": plugin_out / "includes/class-stockland-brand.php"' in builder_text, "integrated builder copies the editable company identity class")
require('archive_path("includes/class-stockland-brand.php")' in builder_text and 'required.add(archive_path("includes/class-stockland-brand.php"))' in builder_text, "integrated installer requires the company identity class in its final archive")
require('brand_include = "require_once STOCKLAND_PLUGIN_DIR . \'includes/class-stockland-brand.php\';"' in builder_text, "company identity class is loaded before the ERP frontend")
require("function filter_bootstrap_response" in brand_source and "rest_post_dispatch" in brand_source, "company identity is added to the authenticated ERP bootstrap")
require("function store_logo" in brand_source and "MAX_LOGO_BYTES" in brand_source and "wp_check_filetype_and_ext" in brand_source, "logo upload verifies actual image type and enforces a strict size bound")
require("function save_setting" in brand_source and "'business_name' => 120" in brand_source and "'brand_short_name' => 24" in brand_source and "'tagline' => 180" in brand_source, "brand persistence allowlists keys and bounds lengths")
require("brand_logo_upload" in builder_text and "brand_logo_reset" in builder_text and "current_user_can( 'stockland_manage_settings' )" in builder_text, "logo upload/reset routes require the native ERP settings permission")
require("'brand_short_name' === $k ? 24" in builder_text and "'tagline' === $k ? 180" in builder_text, "ERP settings API enforces company identity field-specific length limits")
require("brandLogoUpload" in builder_text and "brandLogoReset" in builder_text and "bindBrandLogo" in builder_text, "ERP Settings UI provides working logo upload and reset actions")
require("Stockland_Brand::product_name()" in builder_text and "Stockland_Brand::logo_url()" in builder_text and "Stockland_Brand::payload()" in builder_text, "branding flows through the login, ERP frontend, PWA and bootstrap")
require('"14-table-holders-legacy-colors.css"' in builder_text and "ordered_css_chunks" in builder_text, "branding styles are stored in an ordered CSS source module")
require("write_text(app_css, rebuilt_app_css)" in builder_text and "write_text(app_min_css, normalize_css(rebuilt_app_css))" in builder_text, "compiled and minified CSS are rebuilt deterministically from ordered source modules")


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
    ("LOCK_TTL = 300", "scheduler uses a renewable expiring atomic worker lock"),
    ("DEFAULT_JOB_LEASE_SECONDS = 420", "durable jobs receive a bounded renewable default lease"),
    ("private static function renew_tick_lock", "queue tick lock renewal is fenced to the current worker"),
    ("public static function renew_job_lease", "job lease renewal is fenced to its current lease token"),
    ("'renew_lease' => static function", "trusted task handlers receive an explicit lease heartbeat callback"),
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
    """("'variant_id'         => (int) $prod['variant_id'],", "")""" in builder_text,
    "wholesale sales insert does not add variant_id to the frozen 16.2.18 wholesale_sales schema",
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
