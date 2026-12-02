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
    "stockland_supplier_search",
    "stockland_purchase_orders_list",
    "stockland_purchase_order_get",
    "stockland_purchase_order_prepare_create",
    "stockland_purchase_order_prepare_submit",
    "stockland_purchase_order_prepare_approve",
    "stockland_purchase_order_prepare_receive",
}
require(len(agents)==5, "Exactly five currently implemented operational specialists are registered.")
require({a.get("id") for a in agents}==agent_ids, "All current operational specialist IDs are present.")
for agent in agents:
    agent_id=agent.get("id","unknown")
    require(set(agent.get("roles",[]))<=roles, f"{agent_id} uses only canonical Stockland ERP roles.")
    require(set(agent.get("capabilities",[]))<=capabilities, f"{agent_id} uses only current registered ERP capabilities.")
    require(isinstance(agent.get("provider"), str) and bool(agent.get("provider")), f"{agent_id} refers to a server-managed provider profile, not a hard-coded vendor.")
    require(agent.get("action_tier") in {"A0","A1"}, f"{agent_id} has only current read/draft action authority.")
    require(agent.get("enabled") is True, f"{agent_id} is active, not a future placeholder.")
pos=next((a for a in agents if a.get("id")=="stockland_retail_pos"),{})
require("sole POS release authority" in pos.get("purpose","") or "final and sole POS release authority" in pos.get("purpose",""), "POS specialist describes Branch Manager as sole/final release authority.")
require(not any(a.get("id") in {"stockland_finance","stockland_hr_payroll","stockland_procurement"} for a in agents), "No specialist is exposed for an unimplemented tool family.")

schema_props=schema.get("properties",{})
require(schema.get("additionalProperties") is False, "Agent JSON Schema rejects undeclared properties.")
require(set(schema_props.get("roles",{}).get("items",{}).get("enum",[]))==roles, "Agent JSON Schema contains the canonical Stockland role model.")
require(set(schema_props.get("capabilities",{}).get("items",{}).get("enum",[]))==capabilities, "Agent JSON Schema only allows registered tools.")
require(schema_props.get("provider",{}).get("type")=="string" and "enum" not in schema_props.get("provider",{}), "Agent JSON Schema does not lock profiles to one provider vendor.")
require(schema_props.get("action_tier",{}).get("enum")==["A0","A1"], "Agent JSON Schema only enables implemented A0/A1 authority.")

gateway=read("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
panel=read("integration/stockland-agent-bridge/assets/agent-panel.js")
admin=read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
automation=read("integration/stockland-agent-bridge/class-stockland-server-automation.php")
capacity_source=ROOT/"integration/stockland-agent-bridge/class-stockland-capacity.php"
require(not capacity_source.exists(), "No historical fixed-capacity module is included in active source.")
require("Stockland_Capacity" not in automation and "class-stockland-capacity.php" not in automation, "Native ERP queue has no full/standard/compact dependency.")
product_preview=gateway.split("public function preview_product_master",1)[1].split("public function preview_daily_pos",1)[0]
pos_preview=gateway.split("public function preview_daily_pos",1)[1].split("private function provider_ready",1)[0]
require("$inner->set_file_params( $files )" in product_preview, "Product Master preview forwards the uploaded workbook to the canonical ERP importer.")
require("$inner->set_file_params( $files )" in pos_preview, "Daily POS preview forwards its independent file to its canonical ERP importer.")
ui=read("integration/stockland-agent-bridge/assets/agent-panel.js")
confirm_ui=ui.split("function renderPendingAction",1)[1].split("function renderAttachmentTray",1)[0]
require("fetch(config.action_confirm" in confirm_ui and "button.addEventListener" in confirm_ui, "Model proposals do not confirm ERP actions without a user click.")
builder=read("scripts/build/apply-agent-bridge.php")
require("'/agents'" in gateway, "Runtime exposes the permission-checked specialist discovery route.")
require("list_available_agents" in gateway and "resolve_agent_for_user" in gateway, "Runtime discovers and re-authorizes specialists.")
require("Stockland_Authority::role()" in gateway, "Runtime derives role from Stockland server-side identity.")
require("in_array( $tool['name'], $assigned, true )" in gateway, "Runtime only sends tools assigned to the selected specialist.")
require("stockland_agent_history_' . $agent['id']" in gateway, "Conversation history is isolated per generic runtime/specialist identity.")
require("operational-agent-defaults.json" in gateway, "Runtime loads the centrally packaged JSON agent registry.")
require("stockland_agent_prepare_workflow_brief" in gateway and "not_authorized" in gateway, "Draft capability is permission-checked.")
require("stockland_pos_release" not in gateway and "stockland_pos_commit" not in gateway, "No operational agent can release or commit Daily POS.")
require("id=\"slAgentSelect\"" in panel and "config.agents" in panel, "Operational chat displays and loads role-authorized specialists.")
require("agentSelect.value || 'stockland_general_runtime'" in panel, "Chat requests default to the generic assistant and can select an optional specialist.")
require("stockland_agent_history_" not in panel or "agent_id=" in panel, "Conversation clearing remains specialist-scoped.")
require("stockland_general_runtime" in gateway, "Generic assistant runs without requiring a bundled specialist profile.")
require("$this->tools_for_agent( $agent )" in gateway, "Generic and named profiles share authorized ERP tools.")
require("Stockland_Agent_Provider_Config::make_adapter" in gateway, "Runtime instantiates the selected replaceable provider adapter.")
require("Stockland_Agent_Attachment_Intake::receive" in gateway, "Multimodal files enter through the authenticated ERP upload path.")
require("voice_session" in gateway and "voice_tool" in gateway, "Live voice routes are registered in the ERP gateway.")
require("attachments[]" in panel and "new FormData()" in panel, "The live composer transmits selected files to the backend.")
require("RTCPeerConnection" in panel and "config.voice_session" in panel, "Live microphone voice uses WebRTC sessions.")
require("function_call_output" in panel and "config.voice_tool" in panel, "Realtime tool calls return through server-authorized Stockland capabilities.")
require("data-sku-picker" in panel and "installSkuPickerControls" in panel, "Shared ERP SKU pickers expose the same scanner resolver.")
require("posCartAddLine" in panel, "POS scanning only invokes the existing Add item to cart action.")
require("stockland_agent_item_not_found" in panel, "Unknown catalogue scans cannot generate a client-side SKU.")

require("stockland_general_runtime" in gateway, "Generic assistant runs without a named specialist profile.")
require("$this->tools_for_agent( $agent )" in gateway, "Generic and named agents share the same server-authorized capability dispatch.")
require("capability_tier_allows_agent" in gateway and "agent_capability_not_assigned" in gateway, "Capability dispatch enforces the active specialist assignment and A0/A1 ceiling.")
require("$this->active_agent = $agent" in gateway and "$this->active_agent = null" in gateway, "Provider tool calls are bound to one request-scoped authenticated specialist.")
require("savedAgentId" in panel and "agentSelect.value = savedAgentId" in panel, "Reopening history restores only a currently authorized saved specialist.")
attachment = read("integration/stockland-agent-bridge/class-stockland-agent-attachment-intake.php")
require("calculate_limits" in attachment and "finite_memory_exhausted" in attachment, "Finite exhausted attachment budgets fail closed rather than falling back to defaults.")
require("Stockland_Agent_Provider_Config::make_adapter" in gateway, "Provider selection is performed through the replaceable adapter factory.")
require("Stockland_Agent_Attachment_Intake::receive" in gateway, "Conversation requests run through authenticated multimodal attachment intake.")
require("voice_session" in gateway and "voice_tool" in gateway, "Realtime voice sessions and server-authorized voice tool callbacks are registered.")
require("attachments[]" in panel and "new FormData()" in panel, "Assistant sends actual selected attachments rather than client-side metadata only.")
require("RTCPeerConnection" in panel and "config.voice_session" in panel, "Assistant has a live WebRTC voice path.")
require("function_call_output" in panel and "config.voice_tool" in panel, "Realtime model function calls return through the Stockland REST gateway.")
require("data-sku-picker" in panel and "installSkuPickerControls" in panel, "Camera and keyboard-wedge scanners share the live ERP SKU picker.")
require("posCartAddLine" in panel, "POS barcode scan adds a selected product to the cart using the existing action.")
require("stockland_agent_item_not_found" in panel, "Unknown item scans route to Product Master draft instead of inventing an SKU.")
require("'/actions/confirm'" in gateway and "confirm_action" in gateway, "Business actions require an explicit user confirmation through the ERP gateway.")
require("PENDING_CONFIRMATION" in gateway and "expires_at" in gateway, "Confirmation proposals are user scoped and expire.")
require("stockland_purchase_order_prepare_create" in gateway and "stockland_purchase_order_prepare_submit" in gateway and "stockland_purchase_order_prepare_approve" in gateway and "stockland_purchase_order_prepare_receive" in gateway, "PO lifecycle actions are separately typed.")
require("can_create_external_purchase_order" in gateway and "can_approve_external_purchase_order" in gateway and "can_receive_external_purchase_order" in gateway, "PO lifecycle uses native Stockland authority checks.")
require("different user from the Management creator" in gateway, "PO Owner approval is separated from its Management creator.")
require("stockland_agent_pending_po_actions" in gateway and "acquire_named_lock" in gateway, "PO confirmation is serialized and cannot be double processed.")
require(all("stockland_purchase_order_prepare_create" in a.get("capabilities",[]) for a in agents if a.get("id") in {"stockland_general","stockland_management"}), "Management and generic assistants can prepare PO drafts; server role checks remain decisive.")
require(all("stockland_purchase_order_prepare_receive" in a.get("capabilities",[]) for a in agents if a.get("id") in {"stockland_general","stockland_inventory"}), "Warehouse/general profiles can prepare receipt requests; server role checks remain decisive.")
require("stockland_purchase_order_prepare_approve" in next(a for a in agents if a.get("id")=="stockland_management").get("capabilities",[]), "Management/Owner operational profile includes PO review capability; active role check selects the actual Owner only.")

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
