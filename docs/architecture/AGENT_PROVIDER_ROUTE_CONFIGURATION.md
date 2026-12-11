# Stockland ERP five-agent provider routes

## Purpose

The Owner-only Agent Configuration Room can configure a distinct provider route for each installed specialist. Each route has an explicit protocol (`openai_chat_completions` or `anthropic_messages`), provider label, exact HTTPS endpoint, model ID, server-side API token and function-calling declaration. Routes are independent; changing one specialist's provider does not change the other four.

This is an adapter contract, not a Cloudflare or router dependency. OpenAI-compatible endpoints can point to Workers AI, an AI Gateway, OpenRouter or another compatible endpoint. The Anthropic Messages protocol can point directly to an Anthropic Messages API endpoint. The selected protocol controls the request shape and credential headers; changing only the URL is not sufficient when a provider uses a different API protocol. The ERP's existing Stockland authorization, capability allow-list, branch/location restrictions, human approvals, audit chain and database remain authoritative. A model never receives credentials or direct SQL/shell access.

## Optional Cloudflare Workers AI endpoint

The repository's Cloudflare route template points to the dedicated Stockland Worker:

```text
POST https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions
GET  https://stockland-agent-router.aistockland.workers.dev/health
```

The Worker uses the Cloudflare Workers AI binding and the `@cf/zai-org/glm-4.7-flash` model. Cloudflare lists this model as supporting function calling. The Worker is an optional OpenAI Chat Completions adapter only: it has no ERP database connection, no ERP business tools, and no ERP queue or scheduler. The existing WordPress ERP remains the system of record and continues to operate when all provider routes are disabled or Cloudflare is unavailable.

**Activation state:** the Cloudflare account contains the `stockland-agent-router` Worker and its `AI` binding/model variables. At the time of this update, the `STOCKLAND_ROUTER_API_KEY` secret was not present. The Worker is therefore fail-closed on inference requests (HTTP 401) until the Owner adds the secret. This repository does not contain that secret.

Cloudflare's current Free allocations are 10,000 Workers AI Neurons per account per day and 100,000 Workers requests per account per day. These limits are shared with other workloads on the same account, not reserved for Stockland. The Workers AI allocation resets daily at 00:00 UTC; when the free daily allocation is exhausted, inference requests fail until reset or plan change. This is a useful first text/tool provider, not an unlimited service guarantee.

Official references:
- GLM-4.7-Flash model and function-calling support: https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/
- Workers AI free allocation and pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- Workers request limits: https://developers.cloudflare.com/workers/platform/limits/

## Owner activation procedure

1. In Cloudflare Dashboard, open **Workers & Pages → stockland-agent-router → Settings → Variables and Secrets**.
2. Add a **Secret** named exactly `STOCKLAND_ROUTER_API_KEY`. Generate a high-entropy value of at least 48 characters with a password manager. Do not put it in Git, chat, source files or logs.
3. In Stockland ERP, open **Agent Configuration Room → independent provider routes**. Load the Cloudflare Workers AI configuration and paste the same secret into each of the five route `api_key` fields. The ERP encrypts each credential independently at rest and never returns it to the browser.
4. Keep all five `enabled` fields false while saving. Confirm the external data-handling acknowledgment and run **Test all five routes**. Enable only the routes whose live function-calling tests pass.

A successful `/health` response only confirms the informational Worker route. It does not verify inference authentication or model availability. Do not enable the ERP routes until the secret is set and the five provider probes pass.

## Route contract and boundaries

- Exactly five IDs are required: `product-master`, `warehouse-inventory`, `retail-pos`, `procurement-receiving` and `management-intelligence`.
- Each enabled route must use HTTPS, a public hostname, the exact saved endpoint, a single-line API token and a model verified to support tool/function calling.
- Redirects are disabled. Provider calls use the centralized WordPress safe HTTP transport. Credentials are encrypted with AES-256-GCM and omitted from the public configuration response.
- Routes currently support text and ERP function calling. Document/image/audio/video/live voice must use a separately configured shared multimodal provider. The UI rejects attachments when no compatible multimodal fallback is ready.
- A provider's function call is only a proposal to the ERP gateway. The current Stockland role/location authorization, hard-coded tool allow-list, maker/checker and confirmation rules still control each operation.
- Do not paste provider API tokens into chat, repository files, issue comments, logs or source-controlled JSON. Keep route JSON free of secrets when storing examples in version control.

The Cloudflare Worker secret must be provisioned by the Owner in Cloudflare Dashboard and then entered in the ERP Owner room; it is not present in the repository or shared through chat. The repository contains no live provider credentials and makes no assumption that any vendor's free tier is permanently available.


## Direct Anthropic Messages protocol

A route can select `"protocol": "anthropic_messages"` and use the direct Messages endpoint:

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

The adapter sends `x-api-key` and `anthropic-version` headers, maps Stockland tool definitions to Anthropic tools, and processes `tool_use` / `tool_result` blocks. Do not change the protocol to OpenAI-compatible for a direct Anthropic endpoint. Conversely, Cloudflare Workers AI and OpenRouter use `openai_chat_completions`.

Keys are submitted through the Owner-only HTTPS configuration room. Never put a live key in this JSON file, a Git commit, a chat message or an exported backup. Exported route JSON deliberately omits encrypted/clear key values.
