# Stockland ERP five-agent provider routes

## Purpose

The Owner-only Agent Configuration Room configures one provider route for each of the five installed Stockland specialists. The route dropdown is a guided first-time setup; endpoint, model, account ID, gateway name and provider credential remain editable. Per-agent JSON stays available under Advanced.

Provider routes are optional model-inference adapters. They do not host the ERP, store ERP records, authorize users or post ERP transactions. The Stockland WordPress/PHP/MySQL application remains the ERP system of record and transaction authority. If every model route is disabled or a provider is unavailable, ordinary ERP workflows continue to work.

When no specialist route or shared provider is configured, the provider factory selects the built-in `Stockland_Agent_Builtin_Provider`. This is a rule-based, read-only text fallback that makes no external network call and invokes only the tools already exposed to the selected specialist for the signed-in user. It supports selected product, stock, POS-import-status, supplier, purchase-order, management-dashboard and document lookups. It is not a language model, does not create or edit records, and does not process attachments, images, video, audio or live voice. Those modalities require an optional provider that explicitly supports them.

## Guided provider choices

The first dropdown defaults to **Cloudflare AI Gateway using the current account REST API**, with editable starting values:

- Cloudflare account ID: `e74b389577416bb02b84ee0027581ce9`
- Gateway name: `default`
- Endpoint: `https://api.cloudflare.com/client/v4/accounts/e74b389577416bb02b84ee0027581ce9/ai/v1/chat/completions`
- Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast`
- Protocol: `openai_chat_completions`
- Authentication mode: `cloudflare_ai_gateway_rest`

The Account ID, gateway name, complete HTTPS endpoint and model remain editable in the ERP screen. The gateway name is not embedded in a Worker URL: it is sent as the `cf-aig-gateway-id` header. Changing the gateway does not require moving or deploying the ERP.

The previous provider-native `gateway.ai.cloudflare.com/.../compat/chat/completions` path remains supported as a separate legacy authentication mode. It is not preselected: Cloudflare now marks the Unified API compatibility route deprecated for new single-model integrations and recommends its account REST API.

Other dropdown choices include the existing Stockland Workers AI router, OpenRouter, direct Anthropic Messages, and a custom OpenAI-compatible endpoint. Each route's provider, protocol and authentication mode must match its endpoint. The five specialists can also use separate endpoints and models in Advanced.

## Cloudflare token and request headers

For the default Cloudflare Workers AI REST route:

- Request URL: `https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1/chat/completions`.
- Model naming: `@cf/{author}/{model}`.
- Account API token: `Authorization: Bearer <token>`.
- Gateway selection: `cf-aig-gateway-id: <gateway-name>`.

Cloudflare's current REST documentation requires the **Workers AI: Read** permission for requests to `/accounts/{account_id}/ai/*`. AI Gateway Read/Edit permissions apply to the separate gateway-management endpoints; add them only when the same token must manage gateway configuration. The `default` gateway is created automatically on the first authenticated REST request if it does not already exist. The ERP does not create or manage Cloudflare resources.

The legacy provider-native compatibility mode uses `cf-aig-authorization` for Gateway authentication. It remains separately implemented so the current REST mode does not mix old compatibility headers with the REST token and gateway-ID header.

The Owner pastes the token only into the HTTPS-protected Agent Configuration Room. The ERP encrypts it on the server. It is never returned to browser JavaScript or written into the repository.

## Real connection test and enablement

The guided button does not report a simulated connection. It:
1. Saves all five route drafts with `enabled=false` and encrypts the supplied credential.
2. Calls the ERP's authenticated `/configuration/provider-routes/test` REST endpoint once per specialist.
3. Sends a harmless function-calling probe to the selected provider endpoint. No Stockland records or ERP business tools are sent.
4. Enables only routes whose provider returns the expected tool call. Failed routes remain disabled.

A route can be tested while disabled, so first-time setup does not require enabling an unverified endpoint. The advanced Test button uses the same server-side probe. Tests are rate-limited and use the exact saved HTTPS endpoint with redirects disabled and WordPress safe-URL validation active.

## Security and business boundaries

- Exactly five specialist IDs are accepted: `product-master`, `warehouse-inventory`, `retail-pos`, `procurement-receiving` and `management-intelligence`.
- API tokens are encrypted at rest with authenticated encryption and omitted from public configuration responses.
- Only the ERP Owner can save or test provider routes. Requests that save secrets require HTTPS.
- SSRF controls reject non-HTTPS, local/private destinations, credentials in URLs, query strings, fragments and non-standard ports. Redirects are disabled.
- Provider calls pass through the existing Stockland role/capability and branch/location authorization gateway. The model has no SQL or shell capability.
- A route must pass the real function-calling probe before the guided UI enables it. The configured model still receives only tools authorized for the signed-in ERP actor.
- The provider adapter supports text and ERP function calling. Camera, documents, recorded audio and live voice remain separately capability-gated by the multimodal provider. Do not imply the text/tool route provides those modalities.
- No Cloudflare D1, KV, R2 or Worker is required for ERP inventory, finance, POS, payroll, approvals or accounting. No API token is included in a source-controlled template.

## Optional existing Stockland router

The existing `stockland-agent-router` Worker can be selected from the dropdown as another provider route. It is an optional inference adapter only. Its Worker URL is shown as an editable endpoint default; the Owner can change the endpoint or choose another provider. The ERP does not require that Worker to remain deployed.

## Example disabled route

The repository template `config/cloudflare-workers-ai-five-agent-routes.template.json` contains five disabled Cloudflare AI Gateway route drafts, blank credentials and the editable starting endpoint. It is an example only; the ERP UI provides the guided setup and the live test.

Official Cloudflare references:
- AI Gateway authentication: https://developers.cloudflare.com/ai-gateway/usage/authentication/
- OpenAI-compatible Gateway API: https://developers.cloudflare.com/ai-gateway/usage/compatibility/
- Workers AI model catalogue: https://developers.cloudflare.com/workers-ai/models/
