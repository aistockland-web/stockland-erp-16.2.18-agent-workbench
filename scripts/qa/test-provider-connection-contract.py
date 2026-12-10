#!/usr/bin/env python3
"""Source and packaging contracts for the current Owner-managed provider diagnostics."""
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
openai = read("integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php")
provider_store = read("integration/stockland-agent-bridge/class-stockland-agent-provider-store.php")
admin = read("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
panel = read("integration/stockland-agent-bridge/assets/admin-agent.js")
admin_css = read("integration/stockland-agent-bridge/assets/admin-agent.css")
builder = read("scripts/build/build-integrated-agent-upgrade.py")
integration_test = read("scripts/qa/test-agent-provider-settings-integration.php")
route_store = read("integration/stockland-agent-bridge/class-stockland-agent-route-store.php")
route_integration_test = read("scripts/qa/test-agent-provider-routes-integration.php")
runner = read("scripts/developer-agent/run_task.py")

# Server-owned provider transport: redirects are disabled, remote destinations
# use WordPress safe HTTP, and the only HTTP exception is the narrow local Ollama loopback.
require("public static function remote_post(" in config, "provider requests share one server-owned transport")
require("wp_safe_remote_post( $url, $args )" in config, "remote provider requests use WordPress safe HTTP")
require("$args['redirection'] = 0" in config, "provider credentials are not forwarded through redirects")
require("stockland_provider_destination_rejected" in config, "unapproved provider destinations are rejected before dispatch")
require("'ollama_local' === self::adapter_id()" in config and "'127.0.0.1', 'localhost', '::1'" in config and "11434" in config, "plain HTTP is restricted to the Owner-selected local Ollama loopback endpoint")
require("unset( $args['reject_unsafe_urls'] )" in config and "return wp_remote_post( $url, $args )" in config, "the loopback exception is explicit and isolated from remote providers")
require("Stockland_Agent_Provider_Config::remote_post(" in openai, "OpenAI text, transcription and Realtime requests share the safe transport")

# Saved OpenRouter diagnostic: key storage is encrypted, never returned,
# rate-limited, Owner-only, and uses a harmless bounded probe without ERP data.
require("class Stockland_Agent_Provider_Store" in provider_store, "the encrypted specialist-provider store is installed")
require("private static function encrypt_key(" in provider_store and "private static function decrypt_key(" in provider_store, "provider credentials are encrypted at rest")
require("'api_key_encrypted'" in provider_store and "'api_key_present' => $key_present" in provider_store, "public provider configuration exposes key presence but not key ciphertext")
require("public static function test_connection(" in provider_store, "the Owner can test the saved OpenRouter connection on the server")
require("STOCKLAND_PROVIDER_CONNECTION_TEST" in provider_store and "STOCKLAND_PROVIDER_CONNECTION_OK" in provider_store, "provider diagnostics use a fixed harmless marker prompt")
require("'redirection' => 0" in provider_store and "'reject_unsafe_urls' => true" in provider_store and "self::ENDPOINT" in provider_store, "the fixed OpenRouter diagnostic refuses redirects and unsafe destinations")
require("set_transient( $lock_key, 1, 30 )" in provider_store, "provider connection diagnostics are rate-limited per user and specialist")
require("'max_tokens' => 32" in provider_store and "'allow_fallbacks' => false" in provider_store, "provider diagnostics are bounded and disable silent model fallback")

# The separate multimodal runtime diagnostic is also server-side and does
# not persist provider-side conversation state.
require("public function test_runtime_provider_connection()" in admin, "the Owner can test the configured multimodal provider")
require("'store' => false" in admin and "'max_output_tokens' => 32" in admin, "multimodal diagnostics are harmless, bounded and non-persistent")
require("Stockland_Agent_Provider_Config::remote_post(" in admin, "multimodal diagnostics use the same safe provider transport")

# The Owner-only control plane has the current plural route names and the
# existing permission callback on both provider settings and test actions.
require("'/configuration/providers'" in admin and "'/configuration/providers/test'" in admin, "specialist provider settings and test routes are registered")
require("'/configuration/runtime-provider'" in admin and "'/configuration/runtime-provider/test'" in admin, "multimodal provider settings and test routes are registered")
require("'permission_callback' => array( $this, 'admin_permission' )" in admin, "provider settings and diagnostics use the Owner workbench authorization")
require("public function test_provider_connection(" in admin and "Stockland_Agent_Provider_Store::test_connection(" in admin, "the specialist diagnostic delegates only to the saved server-side credential")

# Product UI exposes password-only keys, per-specialist tests and multimodal
# connection diagnostics through the authenticated existing REST helper.
require("'data-providers-url'" in admin and "'data-provider-test-url'" in admin, "the Owner workspace receives the protected specialist-provider URLs")
require("'data-runtime-provider-test-url'" in admin, "the Owner workspace receives the protected multimodal test URL")
require('id="slAgentProviderApiKey"' in admin and 'id="slAgentProviderTest"' in admin, "the specialist provider UI has a write-only credential field and a five-model test control")
require('id="slAgentRuntimeProviderApiKey"' in admin and 'id="slAgentRuntimeProviderTest"' in admin, "the multimodal provider UI has a write-only credential field and test control")
require("cfg.providerConfigUrl" in panel and "cfg.providerTestUrl" in panel and "testProviderConnection()" in panel, "the specialist UI calls its authenticated save and test routes")
require("cfg.runtimeProviderTestUrl" in panel and "testRuntimeProviderConnection()" in panel, "the multimodal UI calls its authenticated connection-test route")
require('id="slAgentProviderConnect"' in admin, "the Owner workspace renders a frontend OpenRouter account-connect action")
require("openrouter.ai/settings/keys" not in admin and "platform.openai.com/api-keys" not in admin, "the Owner workspace renders no external provider-console links; keys are entered or connected in the ERP front end")
require("https://openrouter.ai/auth" in panel and "code_challenge_method" in panel and "code_verifier" in panel, "OpenRouter account connection uses the PKCE authorization flow")
require("callbackUrl.searchParams.set('state', state)" in panel and "state !== pending.state" in panel, "OAuth callback validates its one-time session state")
require("window.crypto.subtle.digest('SHA-256'" in panel and "randomUrlSafe(32)" in panel, "OAuth verifier and S256 challenge use cryptographic randomness")
require("https://openrouter.ai/api/v1/auth/keys" in panel and "credentials: 'omit'" in panel and "redirect: 'error'" in panel, "OAuth code exchange omits ERP cookies and rejects redirects")
require("window.sessionStorage.removeItem(OPENROUTER_OAUTH_SESSION_KEY)" in panel, "OAuth state is consumed once from same-tab session storage")
require("await saveProviderConfiguration()" in panel and "api_key: apiKey" in panel, "OAuth key is handed to the existing authenticated encrypted ERP save path")
require("#slAgentProviderConnect" in admin_css, "provider account controls have responsive frontend styles")
require(".sl-agent-provider-card" in admin_css, "provider controls have dedicated responsive product styling")

# Integration tests cover encrypted storage, key omission, redirect disabling,
# and refusal of unknown remote destinations.
require("pre_http_request" in integration_test and "reject_unsafe_urls" in integration_test, "provider integration tests exercise safe HTTP dispatch")
require("the API key is not stored in plain text" in integration_test and "the API key never appears in the Owner view" in integration_test, "provider integration tests protect saved credential confidentiality")
require("unapproved provider destinations are refused before HTTP dispatch" in integration_test, "provider integration tests fail closed on an unapproved destination")

# The five independent Owner-managed routes use encrypted credentials, exact
# endpoint allow-listing, no redirects, and a harmless function-calling probe.
require("class Stockland_Agent_Route_Store" in route_store, "the per-agent route store is installed")
require("aes-256-gcm" in route_store and "api_key_encrypted" in route_store, "each route credential is encrypted at rest")
require("function route_for_agent(" in route_store and "function ready_for_agent(" in route_store, "the runtime can resolve a distinct route per specialist")
require("function endpoint_allowed(" in route_store and "function valid_endpoint(" in route_store, "custom provider endpoints are exact-URL allow-listed and validated as HTTPS")
require("function_calling" in route_store and "tool_choice" in route_store and "STOCKLAND_PROVIDER_TOOL_CALL_TEST" in route_store, "route testing requires actual function/tool-calling compatibility without ERP data")
route_public = route_store.split("public static function public_config()", 1)[1].split("public static function test_connection", 1)[0]
require("'configured_agent_count'" in route_public and "'api_key_present'" in route_public and "'api_key_encrypted' =>" not in route_public, "public route configuration never returns ciphertext")
require("Stockland_Agent_Route_Store::route_for_agent" in config and "Stockland_Agent_Compatible_Chat_Provider" in config, "agent-specific routes use the vendor-neutral compatible adapter while preserving multimodal fallback")
require("class Stockland_Agent_OpenRouter_Provider extends Stockland_Agent_Compatible_Chat_Provider" in read("integration/stockland-agent-bridge/class-stockland-agent-openrouter-provider.php"), "the previous OpenRouter adapter class remains a backwards-compatible alias")
compatible_adapter = read("integration/stockland-agent-bridge/class-stockland-agent-openrouter-provider.php")
require("$endpoint, $key, $provider_id" in compatible_adapter and "if ( 'openrouter' === sanitize_key( (string) $provider_id ) )" in compatible_adapter, "the compatible adapter uses each specialist endpoint/key and sends vendor-specific extensions only to that vendor")
gateway = read("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
rate_guard = gateway.split("private function consume_rate_limit()", 1)[1].split("private function conversation_id", 1)[0]
require("Stockland_Agent_Capability_Rate_Limiter::consume(" in rate_guard and "set_transient(" not in rate_guard, "chat and voice requests use the atomic fixed-window database limiter rather than a sliding transient")
require("'/configuration/provider-routes'" in admin and "'/configuration/provider-routes/test'" in admin, "Owner-only route read/save/test REST endpoints are registered")
require('id="slAgentProviderRoutesJson"' in admin and 'id="slAgentProviderRoutesTest"' in admin, "the ERP frontend renders the five-agent route JSON editor and test control")
require("cloudflareFiveAgentRouteTemplate" in panel and "'@cf/zai-org/glm-4.7-flash'" in panel and "setupProviderRoutes()" in panel and "testProviderRoutes()" in panel, "the Owner route editor has a disabled current Cloudflare tool-calling example, authenticated save and five-route tests")
route_doc = read("docs/architecture/AGENT_PROVIDER_ROUTE_CONFIGURATION.md")
require("agent-provider-routes.schema.json" in builder and "Cloudflare Workers AI example" in route_doc and "Owner setup" in route_doc and "Route contract and boundaries" in route_doc, "the versioned route schema and Owner setup guide are present")
require("class-stockland-agent-route-store.php" in builder and "includes/class-stockland-agent-route-store.php" in builder, "the integrated builder packages and validates the five-agent route store")
require("pre_http_request" in route_integration_test and "tool_calls" in route_integration_test and "api_key_encrypted" in route_integration_test, "runtime route tests verify encryption, per-agent dispatch and real tool-call envelope")

# The integrated build must retain the current business-integrity hardening.
require("audit chain verification could not complete" in builder.lower(), "the installer build applies fail-closed audit-chain read handling")
require("inventory_variant_" in builder and "acquire_named_lock" in builder and "rebuild_balance_for_variant" in builder, "ledger append and rebuild share a per-variant lock")
require("at most two decimal places" in builder and "seen_minor" in builder, "requisition quantities are validated and normalized exactly")
require("create_payment_batch" in builder and "FOR UPDATE" in builder, "payroll batch creation serializes against the posted run")
require("hr_payroll_payment_items" in builder and "'PENDING' !== (string) $i['status']" in builder, "payroll payment outcomes preserve recipient immutability and retry rules")

# Developer Agent outbound network requests use the shared DNS-pinned HTTPS client.
require("safe_https_post(" in runner and "safe_provider_post(" in runner and "CALLBACK_ALLOWED_HOSTS" in runner, "Developer Agent API and callback traffic uses the pinned HTTPS transport")
require("socket.getaddrinfo(host, port" in runner and "raw_socket.connect(sockaddr)" in runner, "Developer Agent connects to the already-validated numeric DNS address")
require("if not address.is_global" in runner and "ssl.create_default_context()" in runner and "server_hostname=host" in runner, "Developer Agent blocks private DNS resolutions and verifies TLS for the original host")
require("response.status < 200 or response.status >= 300" in runner and "response.read(max_response_bytes + 1)" in runner, "Developer Agent rejects redirects/non-success statuses and bounds response size")
require("urllib.request" not in runner, "Developer Agent has no generic URL opener that can bypass the pinned transport")

if errors:
    print(f"PROVIDER/OWNER DIAGNOSTIC CONTRACTS FAILED: {len(errors)}")
    for error in errors:
        print(f"- {error}")
    sys.exit(1)
print("PROVIDER/OWNER DIAGNOSTIC CONTRACTS PASS")
