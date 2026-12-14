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
- **Live configuration checked 2026-12-14:** the deployed Worker has the AI binding, model variables and a `secret_text` binding named `STOCKLAND_ROUTER_API_KEY`. The secret value was not read. Binding presence does not prove the value is valid or that authenticated HTTP inference succeeds. Verify the endpoint and all five ERP routes from the Owner configuration screen before enabling them.

## Separation of responsibilities

The Worker only performs model inference. It does not connect to WordPress, the ERP database, or ERP tools. The ERP Gateway remains responsible for user identity, role and branch scope, tool authorization, confirmation, posting rules and audit records. Disabling all five provider routes does not disable ERP screens, POS, inventory, finance, HR or the ERP-owned automation queue.

Changing a route to another provider is done in the Owner Agent Configuration Room by changing that agent's endpoint, protocol, model and key. The five routes remain independent. This Worker only handles Cloudflare Workers AI model IDs.

## Model allowlist and per-agent model choices

The initial `ALLOWED_MODELS` Worker variable contains only `@cf/zai-org/glm-4.7-flash`. Each ERP route may select a model in this list. To allow another Cloudflare model later, add its exact model ID to the comma-separated `ALLOWED_MODELS` Worker variable and then change the relevant agent's `model` field in the ERP JSON. Keep only models with function/tool calling enabled.

The Worker disables model thinking output, caps completions at 512 tokens, and returns only the OpenAI-compatible completion/tool-call structure expected by the ERP adapter. It never logs prompts, ERP records, API keys or model responses. The Worker has no ERP database connection, ERP tools, D1 binding, Queue or workflow; it is an optional inference adapter only.

## Free-tier boundaries

Cloudflare Workers AI currently includes 10,000 Neurons per day on Workers Free; exceeding the free allocation requires the Workers Paid plan. Workers Free includes 100,000 Worker requests per day. These are Cloudflare account-wide allocations, not dedicated Stockland quotas. Monitor Neuron use in the Cloudflare dashboard and keep a hard cap on request volume and completion length. Some models require paid billing; the initial model must be rechecked against the current model page before changing it.

## Activate the hosted endpoint

1. In Cloudflare Dashboard, open **Workers & Pages → stockland-agent-router → Settings → Variables and Secrets**.
2. Confirm the **Secret** named exactly `STOCKLAND_ROUTER_API_KEY` exists. The connected account currently reports this secret binding. Only create or rotate it when it is missing or known to be invalid. Use a password manager to generate a high-entropy value of at least 48 characters; do not put it in repository files, shell history, chat or logs.
3. In Stockland ERP, open **Agent Configuration Room → independent provider routes** and load the Cloudflare Workers AI route configuration. Paste the same secret into the `api_key` field of all five specialist routes. The ERP encrypts the five saved credentials independently.
4. Keep `enabled: false` for all five routes while saving. Check the external provider data-handling acknowledgment and run **Test all five routes**. Enable a route only after its live function-calling test passes.

The `/health` endpoint is informational and does not prove inference authentication. The inference route is fail-closed: without the Worker secret or with an invalid bearer key, it returns HTTP 401. Do not enable the ERP routes until the secret is configured and the five provider probes pass.

## Live verification record — 2026-12-14

The connected Cloudflare account was inspected without reading or exporting the Worker secret:

- The deployed Worker source was downloaded and matched byte-for-byte against `cloudflare/stockland-agent-router/worker.js` on the checked-out GitHub branch.
- The deployed Worker settings expose the Workers AI binding, the configured `@cf/zai-org/glm-4.7-flash` model allowlist and a secret binding named `STOCKLAND_ROUTER_API_KEY`. The secret value was not read or disclosed.
- A direct Workers AI text request returned the exact test response `STOCKLAND_ROUTER_TEST_OK`; the model returned a normal stop finish and no reasoning content.
- A direct Workers AI tool-call request returned a standard OpenAI-compatible `tool_calls` item for a harmless test-only function and test SKU `STK-001`. It did not call the ERP or access business data.
- The Cloudflare Observability query returned no agent traces, no recorded Worker event usage and no active Worker issues for the router in the checked seven-day window.

These tests verify Cloudflare model availability and the model's function-call output format. They do **not** verify the Worker's authenticated public HTTP route, the saved ERP key, any of the five ERP provider probes, real ERP capability execution, or owner/operator browser acceptance. No production ERP data was read or changed. No new AI Gateway, Pages project, D1 database, Queue or R2 bucket was created. The existing Workers AI router remains optional; the ERP does not depend on Cloudflare hosting.

The JSON template in `config/cloudflare-workers-ai-five-agent-routes.template.json deliberately leaves API keys blank. Never commit a live secret. The endpoint is optional: changing any agent's endpoint, protocol, model and key in the ERP route JSON can move that specialist to another compatible provider without changing ERP business logic.
