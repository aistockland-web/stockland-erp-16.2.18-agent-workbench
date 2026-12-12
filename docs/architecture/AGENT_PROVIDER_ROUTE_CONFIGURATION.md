# Stockland ERP five-agent provider routes

## Purpose

The Owner-only Agent Configuration Room assigns an independent provider route to each of the five installed specialists. Every route has its own provider label, protocol, HTTPS endpoint, model and (only when needed) API credential. A provider change for one specialist does not change the other four.

The ERP includes a preconfigured, keyless Stockland-hosted Cloudflare Workers AI inference endpoint as its first-install default. The ERP does not require Cloudflare to operate its business modules: the endpoint is a replaceable model adapter. The route protocol controls the wire format and authentication headers; changing only the URL is not enough when the provider uses a different protocol.

Stockland authorization remains authoritative. The model receives only tool definitions allowed by the authenticated user's role and location. Calls pass through the existing Stockland capability allow-list, server-side ERP gateway, approval rules and audit chain. Models never receive database credentials, arbitrary SQL or shell access.

## Default — Stockland public Cloudflare Workers AI endpoint

A fresh integrated plugin installation preloads these five specialist routes automatically:

```text
POST https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions
Model: @cf/zai-org/glm-4.7-flash
Protocol: openai_chat_completions
Authentication: none
```

No Cloudflare Account ID, Cloudflare API token, Worker bearer secret or per-install API key is required. The model adapter is hosted independently of the ERP and performs inference only. It has no WordPress, ERP database, business-table, or posting capability. The ERP gateway validates every returned function call against the authenticated user's authorized Stockland capabilities.

On first use, the Owner reviews the provider data-handling acknowledgment, saves the preloaded routes and runs **Test all five routes**. Those tests send a synthetic tool-call probe only; they do not send Stockland business records. Normal agent use starts after the Owner has acknowledged external model processing and the route tests pass.

## Alternative Template — direct Anthropic Claude

The Owner Room can load five independent Anthropic Messages routes:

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

Replace the model placeholder with a model available to the Anthropic account, then enter the Anthropic API key in the ERP Owner screen. The adapter sends native `x-api-key` and `anthropic-version` headers and maps Stockland function definitions to Anthropic tools.

## Switching a route to another provider or domain

Each specialist route can be changed independently. Edit that specialist's `provider`, `protocol`, `endpoint`, `model` and credential in the Owner JSON editor, then save and run the provider function-calling test. For an OpenAI Chat Completions provider, select `openai_chat_completions`; for Anthropic Messages, select `anthropic_messages`. A compatible public HTTPS proxy/router is also supported. Redirects are disabled. Private/local addresses, URL credentials, query strings and fragments are rejected.

The built-in keyless provider is restricted server-side to provider ID `cloudflare_workers_ai_public`, protocol `openai_chat_completions` and the exact Stockland hosted endpoint above. A blank API key is accepted only for that exact route. Other providers retain their required server-side credential checks and encrypted storage.

Use **Copy JSON without API keys** to move route definitions to another ERP domain. The export is built from an allow-list of non-secret fields; it blanks credentials, disables the routes and resets `data_handling_acknowledged` to `false`. The destination Owner must review and acknowledge provider data handling before saving.

The five specialist IDs are:

- `product-master`
- `warehouse-inventory`
- `retail-pos`
- `procurement-receiving`
- `management-intelligence`

## Model availability and usage

The initial Worker allowlist contains `@cf/zai-org/glm-4.7-flash`. The hosted Worker caps completions at 512 tokens, request bodies at 1 MiB, message count and tool count, and disables streaming. Cloudflare controls model availability and the account-wide Workers AI free allowance. The endpoint is public and shares that account allocation; public demand can use the allocation and temporarily prevent additional inference when it is exhausted.

## Modality and business boundaries

These five specialist routes handle text and guarded ERP function calling. The shared floating inbox's image, document, recorded audio, video and live voice features continue to use the separately configured multimodal provider adapter.

Provider inference does not mutate Stockland's MySQL database. A model tool call is only a proposal to the Stockland gateway. Role/location authorization, the fixed capability allow-list, maker/checker approvals, the Daily POS Branch Manager release rule and audit logging remain in force. Disabling all model routes does not disable ERP screens, POS, inventory, finance, HR or the ERP-owned automation queue.
