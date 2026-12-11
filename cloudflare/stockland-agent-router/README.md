# Stockland optional Workers AI router

This Worker supplies a real OpenAI Chat Completions-compatible endpoint for the five Stockland specialist text/tool routes.

## Hosted service

- Worker: `stockland-agent-router`
- API: `POST https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions`
- Health: `GET https://stockland-agent-router.aistockland.workers.dev/health`
- Initial model: `@cf/zai-org/glm-4.7-flash`
- Runtime binding: Cloudflare Workers AI (`AI`)
- Protocol: OpenAI Chat Completions with function/tool calling
- Auth: one 48-byte random bearer credential stored as a Cloudflare Worker secret; enter the same value in each of the five ERP route API-key fields. The ERP encrypts each route credential at rest.

## Separation of responsibilities

The Worker only performs model inference. It does not connect to WordPress, the ERP database, or ERP tools. The ERP Gateway remains responsible for user identity, role and branch scope, tool authorization, confirmation, posting rules and audit records. Disabling all five provider routes does not disable ERP screens, POS, inventory, finance, HR or the ERP-owned automation queue.

Changing a route to another provider is done in the Owner Agent Configuration Room by changing that agent's endpoint, protocol, model and key. The five routes remain independent. This Worker only handles Cloudflare Workers AI model IDs.

## Model allowlist and per-agent model choices

The initial `ALLOWED_MODELS` Worker variable contains only `@cf/zai-org/glm-4.7-flash`. Each ERP route may select a model in this list. To allow another Cloudflare model later, add its exact model ID to the comma-separated `ALLOWED_MODELS` Worker variable and then change the relevant agent's `model` field in the ERP JSON. Keep only models with function/tool calling enabled.

The Worker sets `reasoning_effort=low`, disables model thinking output, caps completions at 512 tokens, and removes any reasoning fields before returning the OpenAI-compatible response. It never logs prompts, ERP records, API keys or model responses.

## Free-tier boundaries

Cloudflare Workers AI currently includes 10,000 Neurons per day on Workers Free; exceeding the free allocation requires the Workers Paid plan. Workers Free includes 100,000 Worker requests per day. These are Cloudflare account-wide allocations, not dedicated Stockland quotas. Monitor Neuron use in the Cloudflare dashboard and keep a hard cap on request volume and completion length. Some models require paid billing; the initial model must be rechecked against the current model page before changing it.

## Deployment secret

Set `STOCKLAND_ROUTER_API_KEY` as a Cloudflare Worker secret named exactly that. Never commit the secret to this repository. The JSON template in `config/cloudflare-workers-ai-five-agent-routes.template.json` deliberately leaves API keys blank.
