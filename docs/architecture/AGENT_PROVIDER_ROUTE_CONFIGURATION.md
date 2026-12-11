# Stockland ERP five-agent provider routes

## Purpose

The Owner-only Agent Configuration Room can configure a distinct provider route for each installed specialist. Each route has an explicit protocol (`openai_chat_completions` or `anthropic_messages`), provider label, exact HTTPS endpoint, model ID, server-side API token and function-calling declaration. Routes are independent; changing one specialist's provider does not change the other four.

This is an adapter contract, not a Cloudflare or router dependency. OpenAI-compatible endpoints can point to Workers AI, an AI Gateway, OpenRouter or another compatible endpoint. The Anthropic Messages protocol can point directly to an Anthropic Messages API endpoint. The selected protocol controls the request shape and credential headers; changing only the URL is not sufficient when a provider uses a different API protocol. The ERP's existing Stockland authorization, capability allow-list, branch/location restrictions, human approvals, audit chain and database remain authoritative. A model never receives credentials or direct SQL/shell access.

## Cloudflare Workers AI example

The UI's disabled template uses this documented Workers AI Chat Completions endpoint shape:

```text
https://api.cloudflare.com/client/v4/accounts/ACCOUNT_ID/ai/v1/chat/completions
```

The template model is `@cf/zai-org/glm-4.7-flash`. Cloudflare's current model page identifies it as supporting function calling and its current pricing documentation describes a 10,000-Neuron daily free allocation on the Workers Free plan. This is a capped allocation, not unlimited free usage. Cloudflare can change pricing, model access, quotas and catalogues; test the specific route in the ERP before enabling business use.

Official references:
- OpenAI-compatible endpoint: https://developers.cloudflare.com/workers-ai/configuration/open-ai-compatibility/
- GLM-4.7-Flash model/capabilities: https://developers.cloudflare.com/workers-ai/models/glm-4.7-flash/
- Free allocation and usage pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/

## Owner setup

1. Sign in to the Stockland ERP over HTTPS with an Owner-authorized account.
2. Open **Agent Configuration Room → Independent provider and router for each of the five specialists**.
3. Load the Cloudflare example or paste a complete JSON object conforming to `config/agent-provider-routes.schema.json`.
4. Replace `REPLACE_ACCOUNT_ID` with the account ID from the Cloudflare account. Enter each route token into the ERP form; tokens are encrypted on the ERP server and never returned to the browser.
5. Check the data-handling acknowledgment, save, and run **Test all five routes**. The test sends a fixed harmless function-calling probe only; it does not send ERP records or expose Stockland tools.
6. Only enable a specialist after its provider's route test passes and its data policy, model licence and quota are acceptable.

## Route contract and boundaries

- Exactly five IDs are required: `product-master`, `warehouse-inventory`, `retail-pos`, `procurement-receiving` and `management-intelligence`.
- Each enabled route must use HTTPS, a public hostname, the exact saved endpoint, a single-line API token and a model verified to support tool/function calling.
- Redirects are disabled. Provider calls use the centralized WordPress safe HTTP transport. Credentials are encrypted with AES-256-GCM and omitted from the public configuration response.
- Routes currently support text and ERP function calling. Document/image/audio/video/live voice must use a separately configured shared multimodal provider. The UI rejects attachments when no compatible multimodal fallback is ready.
- A provider's function call is only a proposal to the ERP gateway. The current Stockland role/location authorization, hard-coded tool allow-list, maker/checker and confirmation rules still control each operation.
- Do not paste provider API tokens into chat, repository files, issue comments, logs or source-controlled JSON. Keep route JSON free of secrets when storing examples in version control.

The user must supply their own account ID and tokens. The repository contains no live provider credentials and makes no assumption that any vendor's free tier is permanently available.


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
