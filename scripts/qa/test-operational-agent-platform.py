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
require("Stockland_Agent_Registry_Store::validate_registry" in admin, "Owner imports are validated by the v2 schema/validator.")
require("default_profiles" in registry_store and "procurement-receiving" in registry_store, "Server-side baseline profiles mirror the packaged five-profile registry.")
require("calculate_limits" in attachment and "finite_memory_exhausted" in attachment, "Attachment intake fails closed when finite PHP memory/upload budgets are exhausted.")
require("cli_worker" in automation, "Durable ERP automation exposes the first-party PHP worker lifecycle.")
require("operational-agent-defaults.json" in builder and "operational-agent-registry.v2.schema.json" in builder, "Integrated installer packages both the specialist defaults and v2 schema.")

if errors:
    print(f"OPERATIONAL AGENT CONTRACTS FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("OPERATIONAL AGENT CONTRACTS PASS")
