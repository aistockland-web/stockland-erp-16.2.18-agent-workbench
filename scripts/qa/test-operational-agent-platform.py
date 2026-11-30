#!/usr/bin/env python3
"""Contract tests for the Stockland ERP operational agent registry/runtime."""
from __future__ import annotations
import json
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
errors=[]

def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)

def read(path: str) -> str:
    target=ROOT/path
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

defaults=load("config/operational-agent-defaults.json")
schema=load("config/operational-agent.schema.json")
agents=defaults.get("agents", [])
agent_ids={
    "stockland_general",
    "stockland_product_catalog",
    "stockland_inventory",
    "stockland_retail_pos",
    "stockland_management",
}
roles={
    "owner","management","branch_manager","sales_employee",
    "warehouse_employee","warehouse_manager","auditor",
}
capabilities={
    "stockland_product_search",
    "stockland_inventory_get_stock",
    "stockland_pos_list_import_jobs",
    "stockland_pos_get_import_job",
    "stockland_management_dashboard",
    "stockland_agent_prepare_workflow_brief",
}
require(len(agents)==5, "Exactly five currently implemented operational specialists are registered.")
require({a.get("id") for a in agents}==agent_ids, "All current operational specialist IDs are present.")
for agent in agents:
    agent_id=agent.get("id","unknown")
    require(set(agent.get("roles",[]))<=roles, f"{agent_id} uses only canonical Stockland ERP roles.")
    require(set(agent.get("capabilities",[]))<=capabilities, f"{agent_id} uses only current registered ERP capabilities.")
    require(agent.get("provider")=="openai_responses", f"{agent_id} uses the implemented OpenAI Responses adapter.")
    require(agent.get("action_tier") in {"A0","A1"}, f"{agent_id} has only current read/draft action authority.")
    require(agent.get("enabled") is True, f"{agent_id} is active, not a future placeholder.")
pos=next((a for a in agents if a.get("id")=="stockland_retail_pos"),{})
require("sole POS release authority" in pos.get("purpose","") or "final and sole POS release authority" in pos.get("purpose",""), "POS specialist describes Branch Manager as sole/final release authority.")
require(not any(a.get("id") in {"stockland_finance","stockland_hr_payroll","stockland_procurement"} for a in agents), "No specialist is exposed for an unimplemented tool family.")

schema_props=schema.get("properties",{})
require(schema.get("additionalProperties") is False, "Agent JSON Schema rejects undeclared properties.")
require(set(schema_props.get("roles",{}).get("items",{}).get("enum",[]))==roles, "Agent JSON Schema contains the canonical Stockland role model.")
require(set(schema_props.get("capabilities",{}).get("items",{}).get("enum",[]))==capabilities, "Agent JSON Schema only allows registered tools.")
require(schema_props.get("provider",{}).get("enum")==["openai_responses"], "Agent JSON Schema only enables implemented provider adapter.")
require(schema_props.get("action_tier",{}).get("enum")==["A0","A1"], "Agent JSON Schema only enables implemented A0/A1 authority.")

gateway=read("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
panel=read("integration/stockland-agent-bridge/assets/agent-panel.js")
admin=read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
builder=read("scripts/build/apply-agent-bridge.php")
require("'/agents'" in gateway, "Runtime exposes the permission-checked specialist discovery route.")
require("list_available_agents" in gateway and "resolve_agent_for_user" in gateway, "Runtime discovers and re-authorizes specialists.")
require("Stockland_Authority::role()" in gateway, "Runtime derives role from Stockland server-side identity.")
require("in_array( $tool['name'], $assigned, true )" in gateway, "Runtime only sends tools assigned to the selected specialist.")
require("stockland_agent_history_' . $agent_id" in gateway, "Conversation history is isolated per specialist.")
require("operational-agent-defaults.json" in gateway, "Runtime loads the centrally packaged JSON agent registry.")
require("stockland_agent_prepare_workflow_brief" in gateway and "not_authorized" in gateway, "Draft capability is permission-checked.")
require("stockland_pos_release" not in gateway and "stockland_pos_commit" not in gateway, "No operational agent can release or commit Daily POS.")
require("id=\"slAgentSelect\"" in panel and "config.agents" in panel, "Operational chat displays and loads role-authorized specialists.")
require("agent_id: agentSelect" in panel, "Chat requests identify the selected specialist.")
require("stockland_agent_history_" not in panel or "agent_id=" in panel, "Conversation clearing remains specialist-scoped.")
require("operational-agent-defaults.json" in admin, "Owner Configuration Room loads packaged default profiles.")
require("warehouse_employee" in admin and "auditor" in admin, "Owner Configuration Room validates the canonical Stockland role list.")
require("stockland_agent_prepare_workflow_brief" in admin, "Configuration Room only exposes current registered tools.")
require("operational-agent-defaults.json" in builder, "Integrated upgrade packages operational agent defaults.")
require("operational-agent.schema.json" in builder, "Integrated upgrade packages the JSON Schema.")

if errors:
    print(f"OPERATIONAL AGENT CONTRACTS FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("OPERATIONAL AGENT CONTRACTS PASS")
