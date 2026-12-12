# Stockland public Workers AI endpoint

This separately hosted Worker provides the preconfigured, OpenAI Chat Completions-compatible inference endpoint used by a fresh Stockland ERP 16.2.18 installation.

## Preconfigured endpoint

- Worker: `stockland-agent-router`
- API: `POST https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions`
- Health: `GET https://stockland-agent-router.aistockland.workers.dev/health`
- Default model: `@cf/zai-org/glm-4.7-flash`
- Protocol: OpenAI Chat Completions with function/tool calling
- Authentication: none; this is intentionally a public inference endpoint
- ERP setup: no Cloudflare Account ID, Cloudflare API token, Worker bearer secret or per-install provider key is required

The five specialist routes are preloaded with this endpoint and model. Their provider settings remain independent, so any single specialist can later be moved to another HTTPS provider and protocol.

## Separation from the ERP

The Worker performs model inference only. It has no WordPress connection, ERP database connection, ERP capability registry, or business posting API. It cannot approve or post POS, receiving, inventory, transfer, journal, payroll, payment or payout operations. The Stockland PHP gateway remains responsible for user identity, role and location scope, tool authorization, approvals, audit records and business-service calls.

The public endpoint accepts only the configured model allowlist, JSON Chat Completions requests, bounded request sizes and bounded completion length. Streaming is disabled. It does not log prompts, ERP records, credentials or model responses in application code. It returns function-call proposals to the ERP; the ERP gateway independently validates and executes only the capabilities authorized for the signed-in user.

## First installation

1. Install and activate the integrated Stockland ERP 16.2.18 plugin ZIP.
2. Open the ERP Agent Configuration Room. On a new installation, the five public Cloudflare provider routes and the default model are loaded automatically.
3. Review and acknowledge the external provider data-handling notice. This authorizes the selected prompts and requested ERP tool results to be processed by the configured model provider.
4. Save the routes.
5. Run **Test all five routes**. Each route receives a synthetic function-call probe with no Stockland business data.
6. Use the floating ERP agent after the five routes pass.

No API key or account-ID replacement step is needed.

## Replace a provider

The Owner can independently change the provider, protocol, HTTPS endpoint and model for any specialist in the Agent Configuration Room. Direct Claude Messages routes use the Anthropic protocol and require an Anthropic API key. OpenAI-compatible providers that require authentication retain their own bearer key. These credentials are stored encrypted by the ERP server and are not returned to the browser. The built-in public Stockland endpoint is the only route allowed to omit a key; its provider ID is restricted to the exact hosted URL and OpenAI Chat Completions protocol.

The safe route export removes credentials, disables routes and resets data-handling approval for the destination ERP.

## Model and usage limits

The initial model allowlist contains only `@cf/zai-org/glm-4.7-flash`. The Worker caps generated completion tokens at 512, caps request bodies at 1 MiB, limits message and tool counts and rejects streaming. The model's availability and Cloudflare's free usage allowance are controlled by Cloudflare and can change. The public endpoint shares the connected Cloudflare account's Workers AI allocation; high public traffic can consume that allowance and cause requests to fail until the allowance resets or the account's plan changes. This endpoint is an optional, replaceable provider adapter, not a dependency for ERP screens, records or ordinary business workflows.
