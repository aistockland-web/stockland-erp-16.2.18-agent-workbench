# Stockland optional Workers AI router

This Worker supplies a real OpenAI Chat Completions-compatible endpoint for the five Stockland specialist text/tool routes.

## Hosted service

- Worker: `stockland-agent-router`
- API: `POST https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions`
- Health: `GET https://stockland-agent-router.aistockland.workers.dev/health`
- Initial model: `@cf/zai-org/glm-4.7-flash`
- Runtime binding: Cloudflare Workers AI (`AI`)
- Protocol: OpenAI Chat Completions with function/tool calling
- Auth: a high-entropy bearer secret stored as a Cloudflare Worker secret named `STOCKLAND_ROUTER_API_KEY`; use at least 48 characters (64 hex characters from 32 random bytes is a suitable format). Enter the same secret in each of the five ERP route API-key fields. The ERP encrypts each route credential at rest.
- **Secret handling:** Cloudflare exposes the secret binding name and type, but not its value. Seeing `STOCKLAND_ROUTER_API_KEY` in the dashboard does not prove that it matches the key saved in the ERP. The Owner must use the same value on both sides and run the live ERP route tests.

## Separation of responsibilities

The Worker only performs model inference. It does not connect to WordPress, the ERP database, or ERP tools. The ERP Gateway remains responsible for user identity, role and branch scope, tool authorization, confirmation, posting rules and audit records. Disabling all five provider routes does not disable ERP screens, POS, inventory, finance, HR or the ERP-owned automation queue.

Changing a route to another provider is done in the Owner Agent Configuration Room by changing that agent's endpoint, protocol, model and key. The five routes remain independent. This Worker only handles Cloudflare Workers AI model IDs.

## Model allowlist and per-agent model choices

The initial `ALLOWED_MODELS` Worker variable contains only `@cf/zai-org/glm-4.7-flash`. Each ERP route may select a model in this list. To allow another Cloudflare model later, add its exact model ID to the comma-separated `ALLOWED_MODELS` Worker variable and then change the relevant agent's `model` field in the ERP JSON. Keep only models with function/tool calling enabled.

The Worker disables model thinking output, caps completions at 512 tokens, and returns only the OpenAI-compatible completion/tool-call structure expected by the ERP adapter. It never logs prompts, ERP records, API keys or model responses. The Worker has no ERP database connection, ERP tools, D1 binding, Queue or workflow; it is an optional inference adapter only.

## Free-tier boundaries

Cloudflare Workers AI currently includes 10,000 Neurons per day on Workers Free; exceeding the free allocation requires the Workers Paid plan. Workers Free includes 100,000 Worker requests per day. These are Cloudflare account-wide allocations, not dedicated Stockland quotas. Monitor Neuron use in the Cloudflare dashboard and keep a hard cap on request volume and completion length. Some models require paid billing; the initial model must be rechecked against the current model page before changing it.

## Activate the hosted endpoint

1. In Stockland ERP, open **Agent Configuration Room → Connect the five Stockland specialists** and choose **Generate a new secure key**. The browser creates a 256-bit key locally; the key is not sent to the repository.
2. Select **Copy key for Cloudflare**, open the Cloudflare Worker settings link in that same section, and add or update the **Secret** named exactly `STOCKLAND_ROUTER_API_KEY`. Paste the copied value and deploy the Worker.
3. Return to the ERP without clearing the key field. Confirm the external-provider data-handling notice and select **Connect five agents and test live function calling**. The guided setup constructs all five route records; you do not need to edit route JSON.
4. The ERP runs one harmless function-calling probe per specialist and enables only those whose live tests pass. Each saved route credential is encrypted independently.

The `/health` endpoint is informational and does not prove inference authentication. The inference route is fail-closed: without the Worker secret or with an invalid bearer key, it returns HTTP 401. Do not enable the ERP routes until the secret is configured and the five provider probes pass.

The JSON template in `config/cloudflare-workers-ai-five-agent-routes.template.json` deliberately leaves API keys blank. Raw route JSON is now an advanced control; standard Cloudflare setup is handled by the guided form. Never commit a live secret or paste credentials into chat, issue comments, logs or repository files. Rotate any key that has been shared outside the Owner-only ERP and Cloudflare secret interfaces.
