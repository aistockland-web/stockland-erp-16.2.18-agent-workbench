#!/usr/bin/env python3
"""Contract tests for Stockland's provider-neutral and replaceable agent runtime."""
from __future__ import annotations
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []

def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)

def read(path: str) -> str:
    target = ROOT / path
    if not target.is_file():
        errors.append(f"Missing required source file: {path}")
        return ""
    return target.read_text(encoding="utf-8")

def load(path: str):
    try:
        return json.loads(read(path))
    except json.JSONDecodeError as exc:
        errors.append(f"Invalid JSON in {path}: {exc}")
        return {}

defaults = load("config/operational-agent-defaults.json")
schema = load("config/operational-agent-registry.v2.schema.json")
legacy_fixture = load("tests/fixtures/legacy-operational-agent-seed-profiles.json")
cap_catalog = load("config/capabilities.json")
profiles = defaults.get("profiles", [])
known_capabilities = {item.get("name") for item in cap_catalog.get("capabilities", [])}

roles = {
    "owner", "management", "branch_manager", "sales_employee",
    "warehouse_employee", "warehouse_manager", "auditor",
}

require(defaults.get("schema_version") == "2.0.0", "production operational-agent defaults use registry v2")
require(defaults.get("registry_id") == "stockland-operational-agents", "production registry has the stable Stockland registry ID")
require(profiles == [], "production named-agent registry is empty by default")
require(schema.get("$id") == "urn:stockland:operational-agent-registry:v2", "registry v2 JSON Schema is packaged and versioned")
require(schema.get("additionalProperties") is False, "registry root rejects unsupported properties")
profile_schema = schema.get("properties", {}).get("profiles", {}).get("items", {})
profile_properties = profile_schema.get("properties", {})
require(profile_schema.get("additionalProperties") is False, "agent profile objects reject unknown fields")
require(profile_properties.get("action_tier", {}).get("enum") == ["A0", "A1"], "agent configuration is limited to currently implemented A0/A1 autonomy")
require(set(profile_properties.get("roles", {}).get("items", {}).get("enum", [])) == roles, "registry schema uses the canonical Stockland role model")
require(profile_properties.get("capabilities", {}).get("items", {}).get("pattern") == "^stockland_[a-z0-9_]{1,55}$", "registry references Stockland capability IDs through a typed pattern")
require("provider" not in profile_properties and "endpoint" not in profile_properties and "api_key" not in profile_properties, "agent profiles do not choose vendors, endpoints or credentials")
require(len(known_capabilities) >= 13, "typed ERP capability catalogue contains the existing store operations")

legacy_agents = legacy_fixture.get("agents", [])
require(legacy_fixture.get("fixture_only") is True, "old five specialist profiles are retained only as a test fixture")
require(len(legacy_agents) == 5, "the legacy profile fixture preserves the five original examples")
require(all(isinstance(agent.get("capabilities"), list) for agent in legacy_agents), "legacy test profiles retain their capability references")

gateway = read("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
panel = read("integration/stockland-agent-bridge/assets/agent-panel.js")
admin = read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
admin_js = read("integration/stockland-agent-bridge/assets/admin-agent.js")
provider_interface = read("integration/stockland-agent-bridge/class-stockland-agent-provider-interface.php")
provider_config = read("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
provider_openai = read("integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php")
registry_store = read("integration/stockland-agent-bridge/class-stockland-agent-registry-store.php")
conversation_store = read("integration/stockland-agent-bridge/class-stockland-agent-conversation-store.php")
attachment = read("integration/stockland-agent-bridge/class-stockland-agent-attachment-intake.php")
automation = read("integration/stockland-agent-bridge/class-stockland-server-automation.php")
builder = read("scripts/build/build-integrated-agent-upgrade.py")
disposable_runner = read("scripts/qa/run-disposable-wordpress-agent-install.sh")

# Generic assistant and optional specialists.
require("stockland_general_runtime" in gateway, "generic Stockland assistant is a built-in runtime, not a named profile")
require("private function load_agent_definitions()" in gateway and "Stockland_Agent_Registry_Store::load" in gateway, "Gateway loads optional profiles from the replaceable v2 registry")
require("public function resolve_agent_for_user( $agent_id )" in gateway, "Gateway re-authorizes every selected specialist")
require("$this->tools_for_agent( $agent )" in gateway, "generic and named profiles share the server-authorized capability dispatcher")
require("public function registered_capability_names()" in gateway, "Gateway exposes the actual server-side capability catalogue to Owner configuration")
require("in_array( $role, $roles, true )" in gateway, "named agents are filtered by the authenticated Stockland role")
require("array_diff( $capabilities, $known_capabilities )" in gateway, "profiles cannot invent capabilities outside the installed ERP")
require("agentSelect.value || 'stockland_general_runtime'" in panel, "assistant uses the generic profile when no specialist is selected")
require("id=\"slAgentSelect\"" in panel and "config.agents" in panel, "assistant can select role-authorized optional specialists")
require("Stockland_Agent_Registry_Store::load" in admin, "Owner Configuration Room reads the same v2 registry as the Gateway")

# Owner whole-registry configuration: export, import, preview, atomic replacement, rollback.
require("public function get_agent_registry()" in admin, "Owner can export/read the complete registry")
require("public function preview_agent_registry(" in admin, "Owner can preview a full replacement without writing")
require("public function replace_agent_registry(" in admin, "Owner can atomically replace the complete profile set")
require("public function rollback_agent_registry(" in admin, "Owner can restore a prior registry revision")
require("Stockland_Agent_Registry_Store::preview" in admin and "Stockland_Agent_Registry_Store::replace" in admin and "Stockland_Agent_Registry_Store::rollback" in admin, "Owner endpoints use the versioned registry store")
require("public static function validate_registry(" in registry_store and "public static function diff(" in registry_store, "server validates and compares profile JSON")
require("expected_revision" in registry_store and "revision_conflict" in registry_store, "registry import rejects stale revisions")
require("stockland_agent_registry_v2_history" in registry_store and "sha256" in registry_store, "replaced registry revisions retain audit hashes and rollback snapshots")
require("slAgentRegistryImportButton" in admin and "slAgentRegistryPreview" in admin and "slAgentRegistryReplace" in admin and "slAgentRegistryRollback" in admin, "Owner UI contains full registry controls")
require("bindRegistryControls" in admin_js and "previewAgentRegistry" in admin_js and "replaceAgentRegistry" in admin_js and "rollbackAgentRegistry" in admin_js, "Owner UI validates, previews, replaces and rolls back complete JSON registries")
require("class-stockland-agent-registry-store.php" in builder and "operational-agent-registry.v2.schema.json" in builder, "integrated ZIP packages the registry runtime and schema")

# Provider/vendor independence and model-declared features.
require("interface Stockland_Agent_Provider_Interface" in provider_interface, "provider interface is a first-class replaceable contract")
require("public function capabilities()" in provider_interface, "each provider adapter must declare modality support")
require("stockland_agent_provider_adapters" in provider_config and "make_adapter" in provider_config, "provider adapters can be registered without changing ERP domain modules")
require("ollama_local" in load("config/providers.json")["providers"][1]["adapter"], "local Ollama provider is listed as an optional adapter")
require("public function capabilities()" in provider_openai, "built-in adapter publishes its actual modality support")
ollama_config = read("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
ollama_provider = read("integration/stockland-agent-bridge/class-stockland-agent-ollama-provider.php")
require("'ollama_local' => 'Stockland_Agent_Ollama_Responses_Provider'" in ollama_config, "local Ollama provider is registered behind the shared interface")
require("127.0.0.1" in ollama_config and "11434" in ollama_config and "is_local_ollama" in ollama_config, "Ollama HTTP is restricted to loopback on its default service port")
require("'ollama_local' === self::adapter_id()" in ollama_config and "parent::run" in ollama_provider, "local provider path requires no cloud key and reuses the common tool-call contract")
require("realtime_audio_input" in ollama_provider and "false" in ollama_provider, "Ollama does not advertise unsupported realtime voice")
require("provider_capabilities" in gateway and "capabilities()" in gateway, "Gateway reports adapter-declared modality support")
require("if ( ! empty( $declared['native_video_input'] )" in gateway or "'native_video' => ! empty( $declared['native_video_input'] )" in gateway, "native video is advertised only if the selected adapter declares it")
require("Stockland_Agent_Provider_Config::make_adapter" in gateway, "all model calls use the replaceable adapter factory")
require("STOCKLAND_AGENT_API_KEY" in provider_config, "provider credential is resolved only from server configuration")
require("RTCPeerConnection" in panel and "config.voice_session" in panel, "live browser voice uses a server-issued realtime session")
require("function_call_output" in panel and "config.voice_tool" in panel, "realtime tool events return through authorized ERP APIs")
require("MediaRecorder" in panel and "getUserMedia" in panel, "assistant supports explicit camera/microphone capture in the live ERP panel")
require("attachmentBudget()" in panel and "config.attachment_limits" in panel, "browser upload size/count budgets come from actual server limits")
require("function limits()" in attachment and "memory_get_usage( true )" in attachment and "post_max_size" in attachment, "multimodal upload limits derive from host/provider request and memory budgets")
require("Stockland_Agent_Attachment_Intake::receive" in gateway, "uploads are received through authenticated server intake")
require("attachments[]" in panel and "new FormData()" in panel, "the live assistant composer sends real file bytes to the backend")

# Store item resolution and the real business workflow separation.
require("data-sku-picker" in panel and "installSkuPickerControls" in panel, "shared ERP SKU pickers use the same item resolver")
require("posCartAddLine" in panel, "POS barcode scans invoke the existing cart-add action")
require("stockland_agent_item_not_found" in panel, "unknown scans do not silently invent Product Master identities")
require("stockland_purchase_order_prepare_create" in gateway and "stockland_purchase_order_prepare_submit" in gateway and "stockland_purchase_order_prepare_approve" in gateway and "stockland_purchase_order_prepare_receive" in gateway, "PO lifecycle actions are separately typed")
require("can_create_external_purchase_order" in gateway and "can_approve_external_purchase_order" in gateway and "can_receive_external_purchase_order" in gateway, "PO lifecycle uses native Stockland authorization")
require("different user from the Management creator" in gateway, "PO approval requires separation between Management creator and Owner")
require("PENDING_CONFIRMATION" in gateway and "expires_at" in gateway and "confirm_action" in gateway, "material PO actions require a short-lived explicit confirmation")
require("stockland_pos_release" not in gateway and "stockland_pos_commit" not in gateway, "agents do not own the Daily POS final release/commit authority")

# Persistent history, no arbitrary message expiry/count truncation.
require("Stockland_Agent_Conversation_Store::append_message" in gateway and "Stockland_Agent_Conversation_Store::context_messages" in gateway, "user and assistant turns are archived and loaded for provider context")
require("DAY_IN_SECONDS" not in gateway and "HISTORY_LIMIT" not in gateway, "the former one-day/20-message history deletion is removed")
require("CREATE TABLE " in conversation_store and "longtext NOT NULL" in conversation_store, "persistent conversation history uses additive MySQL tables")
require("public static function list_messages" in conversation_store and "public static function delete_conversation" in conversation_store, "conversation history can be paged and explicitly deleted by its owner")
require("conversation_list" in gateway and "conversation_messages" in gateway and "list_conversation_messages" in gateway, "assistant exposes owner-scoped conversation history APIs")

# Native automation and integrated QA.
require("TICK_INTERVAL = 60" in automation and "add_filter( 'cron_schedules'" in automation, "ERP registers native one-minute WordPress cron")
require("stockland_agent_jobs" in automation and "private static function claim_job" in automation and "private static function finish_job" in automation, "automation jobs are durable, leased and retryable in MySQL")
require("hash_hmac( 'sha256'" in automation and "stockland_agent_trigger_nonces" in automation, "optional external trigger has signed request and persistent replay protection")
require("external_scheduler_required_for_quiet_site" in automation, "quiet-site behavior is explicit; no false always-on daemon claim")
require("test-agent-registry-v2-integration.php" in disposable_runner, "MariaDB/MySQL disposable install exercises complete registry replacement and rollback")
require("test-server-automation-queue-integration.php" in disposable_runner, "MariaDB/MySQL disposable install exercises durable queue E2E")
require("test-agent-conversation-store-integration.php" in disposable_runner, "MariaDB/MySQL disposable install exercises persistent conversation E2E")

if errors:
    print(f"OPERATIONAL AGENT CONTRACTS FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("OPERATIONAL AGENT CONTRACTS PASS")
