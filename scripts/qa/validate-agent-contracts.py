#!/usr/bin/env python3
"""Static contract checks for the Stockland agent bridge."""
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors = []

def fail(message):
    errors.append(message)
    print("FAIL", message)

def require(condition, message):
    if not condition:
        fail(message)
    else:
        print("PASS", message)

def load_json(path):
    try:
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"{path} parses as JSON ({exc})")
        return {}

caps = load_json("config/capabilities.json")
providers = load_json("config/providers.json")
capability_schema = load_json("config/capability-contract.schema.json")
devices = load_json("config/devices.json")

gateway_path = ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php"
builder_path = ROOT / "scripts/build/build-integrated-agent-upgrade.py"
provider_path = ROOT / "integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php"
panel_path = ROOT / "integration/stockland-agent-bridge/assets/agent-panel.js"
gateway = gateway_path.read_text(encoding="utf-8")
builder = builder_path.read_text(encoding="utf-8")
provider = provider_path.read_text(encoding="utf-8")
panel = panel_path.read_text(encoding="utf-8")

# The Responses API function tool identifier has a restricted character set.
name_pattern = re.compile(r"^stockland_[a-z0-9_]{1,55}$")
capabilities = caps.get("capabilities", [])
require(bool(capabilities), "capability catalog is non-empty")
required_contract_fields = {
    "contract_version", "domain", "description", "runtime_binding", "enabled",
    "action_tier", "scope", "permission_contract", "output_schema", "error_contract",
    "autonomy", "transaction_contract", "idempotency", "retry_contract",
    "timeout_contract", "rate_limit_contract", "audit_contract", "test_vectors",
    "compatibility", "rollback", "contract_status"
}
require(capability_schema.get("title") == "Stockland ERP Agent Capability Contract", "typed capability contract schema is present")
require("private function registered_capability_names()" in gateway, "runtime defines the capability registry lookup")
require("private function capability_registry()" in gateway and "includes/capabilities.json" in gateway, "gateway reads the packaged capability registry")
require("private function capability_contract( $name )" in gateway, "gateway resolves one enabled capability contract")
require("private function capability_input_matches_schema( $name, $arguments )" in gateway, "dispatch validates typed registry input schemas")
require("private function capability_output_matches_schema( $name, $data )" in gateway, "dispatch validates existing ERP results against output schemas")
require("contract_schema_matches_value" in gateway and "invalid_capability_arguments" in gateway, "schema violations are rejected before special dispatch")
require("ROOT / \"config/capabilities.json\"" in builder, "builder packages the capability registry")
require("ROOT / \"config/capability-contract.schema.json\"" in builder, "builder packages the capability schema")
for capability in capabilities:
    name = capability.get("name", "")
    require(required_contract_fields.issubset(capability.keys()), f"complete capability contract fields are present: {name}")
    require(capability.get("contract_status") in {"PARTIAL_RUNTIME_CONTRACT", "PARTIAL_CONTRACT"}, f"runtime readiness gaps are not hidden: {name}")
    require(capability.get("action_tier") == capability.get("risk"), f"risk and action tier agree: {name}")
    require("No separate tenant ID" in capability.get("scope", {}).get("tenant", ""), f"no fictional tenant identity is introduced: {name}")
    require(capability.get("timeout_contract", {}).get("readiness") == "GAP_RECORDED_NOT_CLOSED", f"timeout gap is disclosed: {name}")
    require(capability.get("test_vectors", {}).get("acceptance_status", "").startswith("SOURCE_CONTRACT_ONLY"), f"source tests are not misrepresented as live E2E: {name}")
    require(capability.get("rollback", {}).get("disable_by_registry_flag") is True, f"capability disable behavior is declared: {name}")
    require(bool(name_pattern.fullmatch(name)), f"capability name is API-safe: {name}")
    require(capability.get("risk") in {"A0", "A1", "A2", "A3", "A4"}, f"risk tier is explicit: {name}")
    require(bool(capability.get("domain_owner")), f"domain owner is explicit: {name}")

expected_provider_tools = {
    "stockland_product_search",
    "stockland_inventory_get_stock",
    "stockland_pos_list_import_jobs",
    "stockland_pos_get_import_job",
    "stockland_management_dashboard",
    "stockland_agent_prepare_workflow_brief",
}
for name in expected_provider_tools:
    require(f"'name'        => '{name}'" in gateway or f"'name' => '{name}'" in gateway, f"runtime tool registered: {name}")
require("$this->gateway->invoke_capability( $name" in provider, "provider delegates tool dispatch to the fixed gateway allow-list")

require("preg_match( '/^stockland_[a-z0-9_]{1,55}$/'" in provider, "provider validates exact API-safe tool-name syntax")
require("sanitize_key( $name )" not in provider, "provider does not strip namespace characters from tool names")
require("'store'               => false" in provider, "Responses API request disables provider-side conversation storage")
require("'parallel_tool_calls' => false" in provider, "tool calls execute sequentially")
require("MAX_ROUNDS = 3" in provider, "tool-call loop has a fixed round limit")

# The tool catalogue cannot offer high-impact ERP transactions.
tool_section = gateway.split("private function workflow_brief_definition", 1)[0]
registered_names = set(re.findall(r"'name'\s*=>\s*'([^']+)'", tool_section))
require(not any(re.search(r"(?:pos.*(?:commit|release)|(?:commit|release).*pos)", x) for x in registered_names), "no POS release/commit tool is registered")
require("stockland/v16/import/daily-sales/preview" in gateway, "Daily POS preview delegates to existing ERP preview endpoint")
require("stockland/v16/import/daily-sales/commit" not in gateway, "agent bridge does not invoke Daily POS commit route")
require("can_daily_import()" in gateway, "Daily POS preview is gated by existing Stockland import permission")
require("rest_do_request( $request )" in gateway, "read capabilities dispatch through existing WordPress REST permission callbacks")

# User experience and provider configuration safety.
require("textContent" in panel, "assistant renders provider/user output as text, not HTML")
require("new FormData(posForm)" in panel, "Daily POS upload uses multipart form data")
require("'X-WP-Nonce': config.nonce" in panel, "browser requests carry the current WordPress REST nonce")
require("8 * 1024 * 1024" in panel, "client blocks files larger than the ERP 8 MB intake limit")
require("'/items/resolve'" in gateway, "scan resolution endpoint is registered")
require("STOCKLAND_PRODUCT_MASTER_EXACT_MATCH" in gateway, "scan lookup requires exact Product Master identifier match")
require("BarcodeDetector" in panel, "camera reader feature-detects native BarcodeDetector")
require("getUserMedia" in panel, "camera access uses an explicit browser permission path")
require("decodeQrImageData" in panel, "camera QR decoder fallback is used when native detector is unavailable")
require("generateBarcode" in panel and "generateQrSvg" in panel, "Code128 and QR label generators are integrated")
require("STKSKU:" in panel, "QR label encodes the exact internal Stockland SKU token")
require("STOCKLAND_AGENT_ENABLED" in gateway, "provider requires explicit server-side enable flag")
require(providers.get("enabled") is False, "provider remains disabled by default")
provider_ids = {item.get("id"): item for item in providers.get("providers", [])}
require(provider_ids.get("copilot_studio", {}).get("enabled") is False, "Copilot is not falsely marked connected")
require(provider_ids.get("custom_service", {}).get("enabled") is False, "custom provider is not falsely marked connected")
require(bool(devices.get("adapters")), "device adapter manifest is present")

# Codex role files use the required standalone agent fields and valid TOML.
agent_files = sorted((ROOT / ".codex/agents").glob("*.toml"))
require(len(agent_files) >= 5, "Codex specialist agents are present")
for path in agent_files:
    try:
        agent = tomllib.loads(path.read_text(encoding="utf-8"))
        require(all(agent.get(k) for k in ("name", "description", "developer_instructions")), f"Codex agent contract is valid: {path.name}")
    except Exception as exc:
        fail(f"Codex agent TOML parses: {path.name} ({exc})")

# Continue through Admin-agent contracts before deciding the overall result.

# Admin Developer Agent and Configuration Room contracts.
admin_path = ROOT / "integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php"
admin_js_path = ROOT / "integration/stockland-agent-bridge/assets/admin-agent.js"
runner_path = ROOT / "scripts/developer-agent/run_task.py"
workflow_path = ROOT / ".github/workflows/developer-agent.yml"
admin = admin_path.read_text(encoding="utf-8")
admin_js = admin_js_path.read_text(encoding="utf-8")
runner = runner_path.read_text(encoding="utf-8")
workflow = workflow_path.read_text(encoding="utf-8")
require("Stockland Developer Agent" in admin and "Agent Configuration Room" in admin, "both Admin workspaces are present")
require("current_user_can( 'stockland_owner' )" in admin and "current_user_can( 'manage_options' )" in admin, "developer and configuration UI require Stockland Owner or platform administrator")
require("STOCKLAND_DEVELOPER_GITHUB_TOKEN" in admin and "STOCKLAND_DEVELOPER_CALLBACK_SECRET" in admin, "runner credentials are server-side only")
require("https://api.github.com/repos/" in admin and "/actions/workflows/developer-agent.yml/dispatches" in admin, "Admin task dispatch uses the fixed repository workflow")
require("hash_hmac( 'sha256'" in admin and "hash_equals" in admin, "runner callback is authenticated with HMAC")
require("stockland_dev_cb_" in admin and "set_transient" in admin, "runner callback rejects replayed nonces")
require("registered_capability_names" in admin and "stockland_agent_config_unknown_capability" in admin, "configuration cannot invent unregistered capabilities")
require("data-status-url" in admin and "data-nonce" in admin and "workbench.dataset.statusUrl" in admin_js, "Owner frontend workspace supplies REST URLs and nonce through data attributes")
require("stockland_erp_frontend_footer" in admin and "stockland_erp_frontend_footer" in (ROOT / "scripts/build/apply-agent-bridge.php").read_text(encoding="utf-8"), "Developer Agent is mounted through the standalone ERP frontend hook")
require("slOpenDeveloperAgent" in admin_js and "slOpenAgentConfiguration" in admin_js and "slProfileMenu" in admin_js, "Developer Agent and Configuration Room launch from the ERP profile menu")
require("new MutationObserver" in admin_js, "launchers remain available after the ERP shell re-renders")
require("admin_menu" not in admin and "admin_enqueue_scripts" not in admin, "Developer Agent does not depend on the WordPress Dashboard")
require("OPENAI_API_KEY" in runner and "store" in runner and '"store":False' in runner, "developer model execution is server-side and provider state is not persisted")
require("def safe_path" in runner and "def run_check" in runner, "developer runner confines file changes and QA commands")
require("STOCKLAND_DEVELOPER_OPENAI_API_KEY" in workflow and "STOCKLAND_DEVELOPER_CALLBACK_SECRET" in workflow, "workflow uses server-side GitHub secrets")
require("contents: write" in workflow and "pull-requests: write" in workflow, "workflow has only scoped branch and PR write permissions")
target_branch = "upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30"
require(f'test "$BASE_REF" = "{target_branch}"' in workflow, "workflow accepts only the integrated 16.2.18 upgrade base")
require(f'if BASE_REF!="{target_branch}"' in runner, "isolated runner rejects any task base outside the integrated 16.2.18 upgrade branch")
require(f"const BASE_REF = '{target_branch}';" in admin, "Admin control plane dispatches Developer Agent tasks to the integrated 16.2.18 upgrade branch")

if errors:
    print(f"ADMIN AGENT CONTRACT CHECKS FAILED: {len(errors)}")
    sys.exit(1)
print("ADMIN DEVELOPER AGENT CONTRACTS PASS")

agent_schema = load_json("config/operational-agent.schema.json")
require(agent_schema.get("additionalProperties") is False, "operational agent JSON schema rejects unexpected fields")
require(agent_schema.get("properties", {}).get("action_tier", {}).get("enum") == ["A0", "A1"], "configuration only publishes currently implemented low-risk operational tiers")
require(agent_schema.get("properties", {}).get("provider", {}).get("enum") == ["openai_responses"], "configuration exposes only the implemented provider adapter")
require(set(agent_schema.get("properties", {}).get("roles", {}).get("items", {}).get("enum", [])) == {"owner","management","branch_manager","sales_employee","warehouse_employee","warehouse_manager","auditor"}, "agent schema uses the canonical Stockland role model")
require(set(agent_schema.get("properties", {}).get("capabilities", {}).get("items", {}).get("enum", [])) == set(admin_class_caps := ["stockland_product_search", "stockland_inventory_get_stock", "stockland_pos_list_import_jobs", "stockland_pos_get_import_job", "stockland_management_dashboard", "stockland_agent_prepare_workflow_brief"]), "agent schema contains only registered runtime capabilities")

if errors:
    print(f"FINAL WORKBENCH CONTRACT CHECKS FAILED: {len(errors)}")
    sys.exit(1)
print("ALL WORKBENCH CONTRACT CHECKS PASS")
