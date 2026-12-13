# Stockland ERP five-agent provider routes

## Purpose

The Owner-only Agent Configuration Room configures one provider route for each of the five installed Stockland specialists. The route dropdown is a guided first-time setup; endpoint, model, account ID, gateway name and provider credential remain editable. Per-agent JSON stays available under Advanced.

Provider routes are optional model-inference adapters. They do not host the ERP, store ERP records, authorize users or post ERP transactions. The Stockland WordPress/PHP/MySQL application remains the ERP system of record and transaction authority. If every model route is disabled or a provider is unavailable, the ordinary ERP workflows continue to work.

## Guided provider choices

The first dropdown defaults to **Cloudflare AI Gateway**, using the editable starting values below:

- Cloudflare account ID: `e74b389577416bb02b84ee0027581ce9`
- Gateway name: `default`
- Endpoint: `https://gateway.ai.cloudflare.com/v1/e74b389577416bb02b84ee0027581ce9/default/compat/chat/completions`
- Model: `workers-ai/@cf/meta/llama-3.3-70b-instruct-fp8-fast`
- Protocol: `openai_chat_completions`
- Authentication mode: `cloudflare_ai_gateway`

These are defaults, not fixed infrastructure. The Account ID, gateway name, full HTTPS endpoint and model ID can all be edited in the ERP screen. The existing `stockland-agent-router` Worker is a separate optional preset; the AI Gateway setup does not require that Worker and does not deploy or modify the ERP Worker.

Other dropdown choices include OpenRouter, direct Anthropic Messages, and a custom OpenAI-compatible endpoint. A route's provider, protocol and authentication mode must match its endpoint. The five specialists can also have different endpoints and models in Advanced.

## Cloudflare token and request headers

For the Cloudflare AI Gateway preset using a Workers AI model, create an account API token with the least permissions required by the selected path:
- **AI Gateway: Run** for requests through the Gateway.
- **Workers AI: Read** for the Workers AI model behind the Gateway.

The Owner pastes that token into the HTTPS-protected Agent Configuration Room. The ERP encrypts it on the server. It is never returned to browser JavaScript or written into the repository.

For `cloudflare_ai_gateway`, the server sends the encrypted token as both:
- `cf-aig-authorization: Bearer <token>` — gateway authentication.
- `Authorization: Bearer <token>` — Workers AI provider authentication.

The same token is therefore expected to have both permissions. Bearer-based providers use `Authorization`; direct Anthropic Messages uses `x-api-key` and `anthropic-version`. Authentication mode is saved with each route, not guessed solely from the URL.

Cloudflare's OpenAI-compatible Gateway path accepts `/compat/chat/completions`; Cloudflare also documents a newer REST API for direct Workers AI calls. Keep the endpoint editable so the Owner can change it as Cloudflare's API recommendations evolve.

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
