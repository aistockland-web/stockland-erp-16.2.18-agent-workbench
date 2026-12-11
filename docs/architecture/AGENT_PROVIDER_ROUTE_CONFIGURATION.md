# Stockland ERP five-agent provider routes

## Purpose

The Owner-only Agent Configuration Room assigns an independent provider route to each of the five installed specialists. Every route has its own provider label, protocol, HTTPS endpoint, model and API token. A provider change for one specialist does not change the other four.

The router is optional. The ERP does not require Cloudflare, OpenRouter, OpenAI, Anthropic, or any one gateway. It accepts approved public HTTPS endpoints using either the OpenAI Chat Completions protocol or the native Anthropic Messages protocol. The protocol controls the wire format and authentication headers; changing only the URL is not enough when the provider uses a different protocol.

Stockland authorization remains authoritative: the model receives only the tool definitions allowed by the authenticated user's role and location. Calls pass through the existing capability allow-list, server-side ERP gateway, approval rules and audit chain. Models never receive database credentials, arbitrary SQL or shell access.

## Template A — Cloudflare Workers AI directly (no separate router)

The Owner Room's **Load direct Cloudflare five-agent example** button prepares five independent routes that call Cloudflare directly:

```text
POST https://api.cloudflare.com/client/v4/accounts/REPLACE_ACCOUNT_ID/ai/v1/chat/completions
Model: @cf/zai-org/glm-4.7-flash
Protocol: openai_chat_completions
```

No Stockland-specific Worker, custom domain, router secret or extra proxy needs to be deployed. Replace `REPLACE_ACCOUNT_ID` with the Cloudflare Account ID. Enter a Cloudflare API token with the **Account → Workers AI → Read** permission in each route's `api_key` field. The token is sent as a Bearer credential by the existing adapter and encrypted independently by the ERP server.

The starter uses `@cf/zai-org/glm-4.7-flash`, which Cloudflare lists as supporting function calling. Model availability and free allocations can change. Workers AI Free currently includes 10,000 Neurons per account per day; the allowance is shared with other workloads in the account, resets daily at 00:00 UTC, and requests can fail after it is exhausted. Usage above the daily free allocation requires Workers Paid billing. This is a practical starter, not an unlimited-service guarantee.

Cloudflare references:
- [OpenAI-compatible Workers AI endpoints](https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/)
- [GLM-4.7-Flash model and function calling](https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/)
- [Workers AI pricing and free allocation](https://developers.cloudflare.com/workers-ai/platform/pricing/)

## Template B — Anthropic Claude directly

The Owner Room's **Load direct Claude five-agent example** button prepares five independent direct Anthropic Messages routes:

```json
{
  "enabled": false,
  "provider": "anthropic",
  "protocol": "anthropic_messages",
  "label": "Anthropic Claude",
  "endpoint": "https://api.anthropic.com/v1/messages",
  "model": "REPLACE_WITH_ANTHROPIC_MODEL_ID",
  "api_key": "",
  "function_calling": true
}
```

Replace the model placeholder with a model available to your Anthropic account, then enter the Anthropic API key in the ERP Owner screen. The adapter sends the native `x-api-key` and `anthropic-version` headers and maps Stockland function definitions to Anthropic tools. Do not change the protocol to `openai_chat_completions` for a direct Anthropic Messages URL.

## Switching a route to another provider or domain

Each specialist route can be set separately. To switch later, load the current routes, edit the selected route's `provider`, `protocol`, `endpoint`, `model` and key in the JSON editor, then save and run **Test all five routes**. To copy the route definitions to another Stockland ERP domain, use **Copy JSON without API keys**. The export is built from an allow-list of non-secret fields; it blanks every API key, disables every route and resets `data_handling_acknowledged` to `false`. Enter destination credentials and approve the data-handling notice only in the destination ERP Owner room. For a provider implementing OpenAI Chat Completions, select `openai_chat_completions`; for an Anthropic Messages API, select `anthropic_messages`. A custom proxy/router is allowed when it uses the selected protocol and a public HTTPS endpoint on port 443. Redirects are disabled. Private/local addresses, URL credentials, query strings and fragments are rejected.

The five required specialist IDs are:

- `product-master`
- `warehouse-inventory`
- `retail-pos`
- `procurement-receiving`
- `management-intelligence`

Both preset buttons load routes with `enabled: false`, blank API-key fields and `data_handling_acknowledged: false`. Replace placeholders, submit the external-provider data-handling acknowledgment, save, and test all five routes. The probe uses a harmless Stockland test function and sends no ERP business records or actual business tools. Enable only the routes whose live function-calling tests pass.

## Optional Stockland Cloudflare Worker router

The repository still includes `cloudflare/stockland-agent-router/` as an optional, separately deployable adapter for teams that prefer to use a dedicated Worker hostname. It is not the default preset and is not required for the ERP to operate. That optional Worker uses the Cloudflare AI binding, has no ERP database connection or ERP tools, and fails closed until its own `STOCKLAND_ROUTER_API_KEY` secret is installed. Use that endpoint only when you intentionally deploy and manage the Worker; otherwise use Template A's Cloudflare account endpoint or any other provider route.

## Security and modality boundaries

- Route credentials are encrypted at rest with AES-256-GCM and are never returned to the browser in the saved configuration response. Blank key fields retain the existing saved credential.
- Provider calls use the centralized WordPress safe HTTP transport; redirects are disabled and HTTPS is required.
- A model tool call is a proposal to the Stockland gateway, not permission to perform an action. Role/location authorization, the fixed capability allow-list, maker/checker approvals and audit logging remain in force.
- These five specialist routes are for text and guarded ERP function calling. The shared floating inbox's image, document, recorded audio, video and live voice features continue to use the separately configured multimodal provider adapter.
- Never put API tokens in Git, JSON templates, repository files, issue comments, chat messages or logs. Enter live keys only in the authenticated HTTPS Owner configuration room.
