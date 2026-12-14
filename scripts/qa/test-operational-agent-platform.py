#!/usr/bin/env python3
"""Verify the packaged v2 specialist registry and the live role/capability controls."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []

def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

def load(path: str):
    try:
        return json.loads(read(path))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"Invalid or missing JSON in {path}: {exc}")
        return {}

def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)

defaults = load("config/operational-agent-defaults.json")
schema = load("config/operational-agent-registry.v2.schema.json")
capability_doc = load("config/capabilities.json")
profiles = defaults.get("profiles", [])
profile_ids = {
    "product-master",
    "warehouse-inventory",
    "retail-pos",
    "procurement-receiving",
    "management-intelligence",
}
allowed_roles = {
    "owner", "management", "branch_manager", "sales_employee",
    "warehouse_employee", "warehouse_manager", "auditor",
}
known_capabilities = {
    item.get("name") for item in capability_doc.get("capabilities", [])
    if isinstance(item, dict) and item.get("name")
}
known_capabilities.add("stockland_agent_prepare_workflow_brief")

require(defaults.get("schema_version") == "2.0.0", "Packaged operational defaults use the v2 registry schema.")
require(defaults.get("registry_id") == "stockland-operational-agents", "Packaged defaults use the canonical registry ID.")
require(len(profiles) == 5, "Exactly five currently implemented operational specialists are packaged.")
require({p.get("id") for p in profiles} == profile_ids, "All five operational specialist IDs are present.")
for profile in profiles:
    agent_id = profile.get("id", "unknown")
    require(re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,47}", agent_id) is not None, f"{agent_id} has a valid immutable registry ID.")
    require(profile.get("version") == "1.0.0", f"{agent_id} is versioned.")
    require(set(profile.get("roles", [])) <= allowed_roles, f"{agent_id} uses only canonical Stockland role IDs.")
    require(set(profile.get("capabilities", [])) <= known_capabilities, f"{agent_id} uses only implemented ERP capability IDs.")
    require(profile.get("action_tier") in {"A0", "A1"}, f"{agent_id} has only read/draft action authority.")
    require(profile.get("enabled") is True, f"{agent_id} is included as an active baseline specialist.")
    require("provider" not in profile, f"{agent_id} does not hard-code a provider vendor or credential.")
    instructions = profile.get("instructions", "")
    require(not re.search(r"(?:sk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)", instructions), f"{agent_id} contains no provider secrets.")
pos = next((p for p in profiles if p.get("id") == "retail-pos"), {})
require("Branch Manager final release" in pos.get("instructions", ""), "POS specialist preserves Branch Manager as final and sole release authority.")
procurement = next((p for p in profiles if p.get("id") == "procurement-receiving"), {})
require(all(name in procurement.get("capabilities", []) for name in (
    "stockland_purchase_order_prepare_create",
    "stockland_purchase_order_prepare_submit",
    "stockland_purchase_order_prepare_approve",
    "stockland_purchase_order_prepare_receive",
)), "Procurement/receiving specialist uses only the existing typed proposal capabilities.")
require(not any(p.get("domain") in {"finance_payroll", "hr_payroll", "finance"} for p in profiles), "No specialist is exposed for finance/HR/payroll tool families not yet registered.")

schema_props = schema.get("properties", {})
profile_schema = schema_props.get("profiles", {}).get("items", {})
require(schema.get("additionalProperties") is False, "Registry JSON Schema rejects undeclared root properties.")
require(profile_schema.get("additionalProperties") is False, "Registry JSON Schema rejects undeclared profile properties.")
required_fields = set(profile_schema.get("required", []))
require({"id", "version", "name", "purpose", "domain", "roles", "capabilities", "action_tier", "enabled"} <= required_fields, "V2 profile schema requires the server-validated operational fields.")

gateway = read("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
panel = read("integration/stockland-agent-bridge/assets/agent-panel.js")
admin = read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
registry_store = read("integration/stockland-agent-bridge/class-stockland-agent-registry-store.php")
attachment = read("integration/stockland-agent-bridge/class-stockland-agent-attachment-intake.php")
automation = read("integration/stockland-agent-bridge/class-stockland-server-automation.php")
builder = read("scripts/build/build-integrated-agent-upgrade.py")

require("Stockland_Agent_Registry_Store::load" in gateway, "Gateway reads the single v2 Owner-managed registry.")
require("capability_tier_allows_agent" in gateway and "agent_capability_not_assigned" in gateway, "Capability dispatch enforces assigned tools and the active A0/A1 ceiling.")
require("$this->active_agent = $agent" in gateway and "$this->active_agent = null" in gateway, "Provider tool calls bind to one request-scoped authenticated specialist.")
require("list_available_agents" in gateway and "resolve_agent_for_user" in gateway, "Runtime discovers and re-authorizes specialists for each user.")
require("Stockland_Authority::role()" in gateway, "Runtime derives role from Stockland server-side identity.")
require("in_array( $tool['name'], $assigned, true )" in gateway, "Runtime only sends tools assigned to the selected specialist.")
require("stockland_general_runtime" in gateway, "Generic assistant remains available independently of named specialists.")
require("Stockland_Agent_Provider_Config::make_adapter" in gateway, "Runtime instantiates the configured provider adapter.")
ollama = read("integration/stockland-agent-bridge/class-stockland-agent-ollama-provider.php")
provider_config = read("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
php_overlay = read("scripts/build/apply-agent-bridge.php")
require("ollama_local" in provider_config and "Stockland_Agent_Ollama_Responses_Provider" in provider_config, "Provider factory has an explicit local Ollama adapter registration.")
require("http://127.0.0.1:11434/v1/responses" in provider_config and "in_array( $host, array( '127.0.0.1', 'localhost', '::1' ), true )" in provider_config, "Local inference is confined to loopback and the Ollama Responses port.")
require("function capabilities()" in ollama and "'document_input' => false" in ollama and "'realtime_audio_input' => false" in ollama, "Ollama advertises only text and explicitly enabled image input, not unsupported modalities.")
require('"class-stockland-agent-ollama-provider.php"' in builder and 'archive_path("includes/class-stockland-agent-ollama-provider.php")' in builder, "Integrated installer packages and verifies the Ollama adapter.")
require("'class-stockland-agent-ollama-provider.php'" in php_overlay, "PHP overlay copies the Ollama adapter.");
builtin = read("integration/stockland-agent-bridge/class-stockland-agent-builtin-provider.php")
require("implements Stockland_Agent_Provider_Interface" in builtin and "wp_remote" not in builtin and "curl_" not in builtin, "Built-in engine implements the provider contract and makes no outside network call.")
require("class_exists( 'Stockland_Agent_Builtin_Provider' )" in gateway and "new Stockland_Agent_Builtin_Provider( $gateway )" in provider_config, "Assistant falls back to the built-in in-ERP engine when no external provider is configured.")
require("Stockland_Agent_Attachment_Intake::receive" in gateway, "Multimodal files enter through authenticated ERP intake.")
require("voice_session" in gateway and "voice_tool" in gateway, "Realtime voice callbacks use the same Stockland authorization path.")
require("stockland_pos_release" not in gateway and "stockland_pos_commit" not in gateway, "No agent capability can release or commit a Daily POS import.")
require("'/actions/confirm'" in gateway and "confirm_action" in gateway, "Business proposals require explicit user confirmation.")
require("PENDING_CONFIRMATION" in gateway and "expires_at" in gateway, "Confirmation proposals are user-scoped and expire.")
require("stockland_purchase_order_prepare_approve" in gateway and "different user from the Management creator" in gateway, "PO approval is separated from its Management creator.")
require("stockland_agent_pending_po_actions" in gateway and "acquire_named_lock" in gateway, "PO confirmation is serialized against duplicate processing.")
require("id=\"slAgentSelect\"" in panel and "config.agents" in panel, "ERP chat lists role-authorized specialist profiles.")
require("agentSelect.value || 'stockland_general_runtime'" in panel, "Generic assistant remains the safe chat default.")
require("Agent Configuration Room" in admin and "registry/preview" in admin and "registry/rollback" in admin, "Owner has v2 registry preview and rollback controls.")
registry_store = read("integration/stockland-agent-bridge/class-stockland-agent-registry-store.php")
require("Stockland_Agent_Registry_Store::replace(" in admin and "public static function validate_registry(" in registry_store, "Owner imports are validated by the v2 registry store.")
require("default_profiles" in registry_store and "procurement-receiving" in registry_store, "Server-side baseline profiles mirror the packaged five-profile registry.")
require("calculate_limits" in attachment and "finite_memory_exhausted" in attachment, "Attachment intake fails closed when finite PHP memory/upload budgets are exhausted.")
require("cli_worker" in automation, "Durable ERP automation exposes the first-party PHP worker lifecycle.")
require("operational-agent-defaults.json" in builder and "operational-agent-registry.v2.schema.json" in builder and "config/operational-agent-registry.v2.schema.json" in builder, "Integrated installer packages both the specialist defaults and v2 schema.")
memory = read("integration/stockland-agent-bridge/class-stockland-agent-memory-store.php")
observability = read("integration/stockland-agent-bridge/class-stockland-agent-observability.php")
gateway = read("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
chat_panel = read("integration/stockland-agent-bridge/assets/agent-panel.js")
admin_page = read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
admin_panel = read("integration/stockland-agent-bridge/assets/admin-agent.js")
builder = read("scripts/build/build-integrated-agent-upgrade.py")
document_library = read("integration/stockland-agent-bridge/class-stockland-agent-document-library.php")
capability_doc = load("config/capabilities.json")

require('"class-stockland-agent-document-library.php"' in builder and 'archive_path("includes/class-stockland-agent-document-library.php")' in builder, "Integrated installer packages and verifies the private document service.")
require("aes-256-gcm" in document_library and "DOCUMENT_ROOT" in document_library and "download_request" in document_library, "Original documents are authenticated-encrypted outside the web root and have an authenticated download handler.")
require("Stockland_Agent_Document_Library::context_for_user" in gateway and "Stockland_Agent_Document_Library::search_for_user" in gateway, "Chat and A0 tool retrieval are scoped to the authenticated user's document access.")
require("slAgentDocumentsForm" in chat_panel and "slAgentDocumentSearchForm" in chat_panel and "download_url" in chat_panel, "ERP Agent panel includes private upload, search and download controls.")
require(any(item.get("name") == "stockland_document_search" and item.get("risk") == "A0" and item.get("status") == "implemented_read_scope_checked" for item in capability_doc.get("capabilities", [])), "Private document search is registered as a scoped A0 capability.")

require("aes-256-gcm" in memory and "wp_salt( 'auth' )" in memory, "Personal memory uses authenticated encryption derived from the WordPress installation secret.")
require("stockland_agent_memory_enabled" in memory and "MAX_ITEMS" in memory and "MAX_NOTE_CHARS" in memory, "Personal memory is user-opt-in and bounded by count and note size.")
require("save_for_user" in memory and "delete_for_user" in memory and "delete_all_for_user" in memory, "Users can explicitly save and erase their own notes.")
require("contains_secret_material" in memory and "context_for_user" in memory, "Memory rejects obvious credentials and is only inserted as untrusted user-approved context.")
require("MAX_CONTEXT" in memory and "is_user_meta" not in memory, "Memory prompt injection is bounded and note contents are stored encrypted in a separate table.")
require("RETENTION_DAYS = 90" in observability and "stored_payloads" in observability, "Observability has bounded retention and explicitly records that prompts/replies are not stored.")
require("duration_ms" in observability and "error_code" in observability and "function summary" in observability, "Observability exposes event timing and grouped runtime metrics.")
require("Stockland_Agent_Memory_Store::context_for_user" in gateway and "Stockland_Agent_Memory_Store::set_enabled" in gateway, "Memory controls and user-approved context are wired into the Agent gateway.")
require("Stockland_Agent_Observability::record" in gateway and "Stockland_Agent_Observability::summary" in gateway, "Runtime event telemetry is recorded and queryable.")
require("MCP_PROTOCOL_VERSION = '2026-07-28'" in gateway and "public function mcp_endpoint" in gateway, "Gateway provides the current stateless MCP endpoint.")
require("mcp-protocol-version" in gateway and "mcp_origin_allowed" in gateway and "tools/list" in gateway and "tools/call" in gateway, "MCP verifies transport metadata, Origin and tools RPC methods.")
require("'A0' !== ( $tool['risk'] ?? '' )" in gateway, "MCP only exposes read-only A0 tools, not A1 proposals or commit paths.")
require("'/memory'" in gateway and "'/observability'" in gateway and "'/mcp'" in gateway, "Memory, Owner telemetry and MCP routes are registered.")
require("slAgentMemoryEnabled" in chat_panel and "slAgentMemoryClear" in chat_panel and "DELETE" in chat_panel, "ERP chat has user-facing memory opt-in and erase controls.")
require("Runtime observability" in admin_page and "slAgentObservabilityRefresh" in admin_page, "Owner panel contains a dedicated observability view.")
require("loadObservability" in admin_panel and "observabilityUrl" in admin_panel, "Owner panel fetches privacy-minimized metrics from the restricted endpoint.")
require('"class-stockland-agent-memory-store.php"' in builder and '"class-stockland-agent-observability.php"' in builder, "Python integrated installer copies both runtime service classes.")
require('"class-stockland-agent-capability-rate-limiter.php"' in builder and 'archive_path("includes/class-stockland-agent-capability-rate-limiter.php")' in builder, "Python integrated installer copies and requires the atomic Agent rate limiter.")
require('archive_path("includes/class-stockland-agent-memory-store.php")' in builder and 'archive_path("includes/class-stockland-agent-observability.php")' in builder, "Integrated archive verifier requires both runtime service classes.")
require('archive_path("includes/class-stockland-agent-capability-rate-limiter.php")' in builder, "Integrated archive verifier requires the atomic Agent rate limiter.")
require("'class-stockland-agent-memory-store.php'" in php_overlay and "'class-stockland-agent-observability.php'" in php_overlay, "PHP bridge overlay copies both runtime service classes.")
require("'class-stockland-agent-capability-rate-limiter.php'" in php_overlay, "PHP bridge overlay copies the atomic Agent rate limiter.")

if errors:
    print(f"OPERATIONAL AGENT CONTRACTS FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("OPERATIONAL AGENT CONTRACTS PASS")
