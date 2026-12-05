#!/usr/bin/env python3
"""Source and packaging contracts for safe Owner-managed provider diagnostics."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []

def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)

def read(path: str) -> str:
    try:
        return (ROOT / path).read_text(encoding="utf-8")
    except OSError as exc:
        errors.append(f"Required source file is unavailable: {path}: {exc}")
        return ""

config = read("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
provider = read("integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php")
admin = read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
panel = read("integration/stockland-agent-bridge/assets/admin-agent.js")
admin_css = read("integration/stockland-agent-bridge/assets/admin-agent.css")
builder = read("scripts/build/build-integrated-agent-upgrade.py")
integration_test = read("scripts/qa/test-agent-provider-settings-integration.php")

require("public static function remote_post(" in config, "provider requests share one server-owned transport")
require("wp_safe_remote_post( $url, $args )" in config, "remote provider transport validates resolved destinations through WordPress safe HTTP")
require("$args['redirection'] = 0" in config, "remote provider requests never forward credentials through redirects")
require("stockland_provider_destination_rejected" in config, "unapproved provider destinations are rejected before transport")
require("public function test_connection()" in provider, "the installed provider supports a real saved-connection test")
require("$is_local = 'ollama_local' === Stockland_Agent_Provider_Config::adapter_id()" in provider and "'headers' => $is_local ? array(" in provider, "local Ollama connection test sends no cloud bearer credential")
require("ollama_local" in integration_test and "127.0.0.1:11434/v1/responses" in integration_test, "provider integration suite exercises the local loopback connection test")
require("'store' => false" in provider, "connection diagnostic does not persist provider-side conversation state")
require("'max_output_tokens' => 8" in provider, "connection diagnostic is a minimal bounded provider request")
require("Stockland_Agent_Provider_Config::remote_post(" in provider, "text, transcription and realtime provider requests share the safe transport")
require("'/configuration/provider'" in admin and "'/configuration/provider/test'" in admin, "Owner multimodal provider settings and diagnostics have authenticated control-plane routes")
require("function get_provider_settings()" in admin and "function save_provider_settings(" in admin, "Owner can read and save provider configuration through the ERP")
require("function test_saved_provider_connection(" in admin and "Stockland_Agent_Provider_Config::make_adapter( null )" in admin, "saved-connection test executes the selected server-side adapter without accepting a key")
require("'permission_callback' => array( $this, 'admin_permission' )" in admin, "provider settings and tests use existing Owner/admin authorization")
require("data-provider-settings-url" in admin and "data-provider-settings-test-url" in admin, "Owner workspace receives the protected settings and test endpoints")
require('id="slGlobalProviderTest"' in admin and 'id="slGlobalProviderKey"' in admin and "Test saved connection" in admin, "Owner provider panel exposes write-only credentials and a saved-connection control")
require("providerSettingsUrl" in panel and "providerSettingsTestUrl" in panel and "testGlobalProviderConnection()" in panel, "provider panel calls the test endpoint through the existing REST helper")
require(".sl-agent-global-provider-card" in admin_css and "slGlobalProviderEndpoint" in admin, "multimodal provider controls are styled and mounted in the product UI")
require("pre_http_request" in integration_test and "authentication_failed" in integration_test and "ollama_local" in integration_test, "provider integration tests mock cloud auth failure and local Ollama connection checks")
require("audit chain verification could not complete" in builder.lower(), "installer builder applies fail-closed audit-chain read handling")
require("hr_payroll_payment_items" in builder and "'PENDING' !== (string) $i['status']" in builder, "installer builder preserves immutable recipient outcomes")
require("FOR UPDATE" in builder and "create_payment_batch" in builder, "installer builder serializes payroll batch creation against the parent run")
require("at most two decimal places" in builder and "seen_minor" in builder, "installer builder validates and decimal-normalizes requisition quantities")

require("inventory_variant_" in builder and "acquire_named_lock" in builder and "rebuild_balance_for_variant" in builder, "ledger append and rebuild share a per-variant serialization lock")

runner = read("scripts/developer-agent/run_task.py")
require("https://api.github.com/repos/aistockland-web/stockland-erp-16.2.18-agent-workbench/pulls" in runner and '{"api.github.com"}' in runner and "safe_https_post(" in runner and "urllib.request" not in runner and "safe_https_post(\n            callback_url" in runner and "CALLBACK_ALLOWED_HOSTS" in runner, "Developer Agent provider, callback and GitHub API traffic use the shared DNS-pinned HTTPS transport")

if errors:
    print(f"PROVIDER/BUSINESS HARDENING CONTRACTS FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("PROVIDER/BUSINESS HARDENING CONTRACTS PASS")
