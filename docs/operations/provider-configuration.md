# Provider Configuration — Runtime Secret Boundary

Stockland ERP 16.2.18 keeps the ERP database, business logic, transaction posting, role permissions, audit records and approval workflow inside the WordPress/PHP/MySQL application. External AI providers are optional inference adapters only. With no external provider configured, the five operational specialists use a built-in rule-based text engine for selected read-only product, stock, POS-import-status, supplier, purchase-order, management-dashboard and document lookups. It runs inside the ERP through the same permission-filtered capability gateway, makes no outside network call and never writes records. It is not a language model; file, image, camera, recorded-audio, video and live-voice handling still requires an optional multimodal provider.

The Owner-only Agent Configuration Room now uses one guided **Provider** dropdown for the five operational specialists. It preselects Cloudflare AI Gateway as an editable starting configuration, not as a required service. The Owner may choose the existing Stockland Workers AI router, OpenRouter, direct Anthropic Messages, or another OpenAI-compatible HTTPS endpoint. Account ID, gateway name, endpoint and model are editable; a per-specialist JSON editor remains under Advanced.

## Five operational specialist routes

Each specialist has its own route and can be assigned the same provider or a different provider/model. The guided setup saves disabled routes, encrypts the token on the ERP server, then sends a harmless function-calling compatibility probe to each endpoint. Only routes that pass are enabled. The probe contains no Stockland business data. A route can be tested while disabled, so first-time setup never requires enabling an unverified endpoint.

The five specialists are:
- Product Master
- Warehouse & Inventory
- Retail & POS
- Procurement & Receiving
- Management Intelligence

The provider adapter transports text and tool/function calls only. Every tool call still passes through Stockland's role/capability checks, branch/location restrictions, transaction services, confirmations, maker/checker rules and audit trail. A provider cannot execute SQL, shell or direct database mutations. Image/document/audio/live voice/video support is separately managed by the multimodal provider configuration.

## Optional Cloudflare AI Gateway preset

The first dropdown option uses Cloudflare's current account REST API, rather than the deprecated single-model `/compat/chat/completions` route. Its editable starting values are:

- Account ID: `e74b389577416bb02b84ee0027581ce9`
- Gateway name: `default`
- Endpoint: `https://api.cloudflare.com/client/v4/accounts/e74b389577416bb02b84ee0027581ce9/ai/v1/chat/completions`
- Model: `@cf/meta/llama-3.3-70b-instruct-fp8-fast`

The Account ID, gateway name, endpoint and model are all editable. The gateway name is sent as `cf-aig-gateway-id`; Cloudflare automatically creates the default gateway on the first authenticated request if needed. The separate `stockland-agent-router` Worker remains another optional dropdown choice; this setup neither deploys nor depends on that Worker.

For the REST request, the ERP server sends:
- `Authorization: Bearer <token>` using the Owner's Cloudflare API token.
- `cf-aig-gateway-id: <gateway-name>` selecting the Gateway.

Cloudflare's current documentation requires **Workers AI: Read** for the `/accounts/{account_id}/ai/*` request. **AI Gateway: Read/Edit** applies to separate gateway-management operations, and is only needed when that token also manages gateway settings. The legacy provider-native `/compat` mode remains a separate backend option using `cf-aig-authorization`; the default REST mode does not mix those headers.

The credential is submitted only to the ERP over HTTPS and encrypted at rest. It is never returned to browser JavaScript or stored in the repository. Do not paste the token into ChatGPT, GitHub, task descriptions or source files.

A live provider test requires the Owner's valid token and an accessible Cloudflare account. CI uses synthetic HTTP fixtures to verify the exact REST URL, token header, gateway-ID header, request protocol and test-before-enable logic; CI fixtures do not prove the Owner's Cloudflare account has a live credential.

## Shared OpenRouter fallback

The separate shared OpenRouter configuration under Advanced remains available for generic agent sessions and compatibility with existing Developer Agent settings. It is not required for the five specialist routes when those routes are configured. The Developer Agent continues to use its isolated GitHub Actions integration and its own configured development-provider path; it does not depend on the operational Cloudflare route.

## Connect the in-product Developer Agent

The Developer Agent is presented in the same Owner workbench, under the **Developer Agent** tab. It runs in the repository's isolated GitHub Actions workflow; it does not run arbitrary code on the live ERP web server.

1. First connect and test the OpenRouter account in **Agent Configuration Room**. The Developer Agent reuses that existing encrypted OpenRouter key; a second model-provider key is not required.
2. Create a GitHub fine-grained personal access token limited to `aistockland-web/stockland-erp-16.2.18-agent-workbench`. Grant **Actions: read and write**, **Secrets: read and write**, and **Variables: read and write** for this repository. The token is only used by the ERP to dispatch the fixed Developer Agent workflow and synchronize its repository-scoped settings.
3. In the Developer Agent connection card, enter that token and select `openrouter/free` or a free model ID ending in `:free`. Press **Connect and sync**. The GitHub token is encrypted with AES-256-GCM in the ERP's WordPress options. The ERP generates a callback signing secret, encrypts it at rest, and sends both the callback secret and the saved OpenRouter key to GitHub Actions secrets using GitHub's repository public-key sealed-box encryption. The ERP creates or updates the four fixed provider/callback variables and allow-lists only `openrouter.ai` plus the ERP's HTTPS callback hostname.
4. Use **Test connection** to verify that the connected token can read the active Developer Agent workflow. The save operation itself must successfully synchronize both Actions secrets and all four variables before the ERP marks the runner connected. The test does not run a model task; use the provider's separate harmless model test for that.
5. Once GitHub, the provider key, the signed callback secret, and the current callback hostname are synchronized, the ERP enables **Start development**. Task requests are sent to the fixed workflow on `main`; the workflow uses its bounded workspace, repository token permissions, and the project's source-editing policy.

No GitHub token, provider API key or callback secret is returned to browser JavaScript. The setup screen never accepts secrets over plain HTTP. Do not paste credentials into task descriptions, specifications, support conversations, GitHub issues, pull requests or logs. Reconnect and synchronize if the GitHub token, OpenRouter key, or ERP HTTPS hostname changes.

## Gmail and Google Drive

The Google Cloud links in the configuration room are setup destinations only. Gmail and Drive are **Not connected** until a separate Google OAuth client, consent configuration, ERP-side callback handling, approved-label / approved-folder authorization and actual synchronization handlers are implemented and verified. Opening a Google setup link does not grant the ERP access and does not enable document ingestion.

## Encryption, backup and provider replacement

Never commit provider credentials. Keep secrets out of agent profiles, GitHub issues/PRs, source code, client-side logs and installer archives. The OpenRouter provider key is encrypted with AES-256-GCM using the site's WordPress salts unless `STOCKLAND_AGENT_PROVIDER_ENCRYPTION_KEY` is set as a stable server secret. The Developer Agent GitHub token and callback secret are independently encrypted using the WordPress salts. Preserve the original salts and any stable encryption secret during backup/restore; after a restore, verify the key can decrypt or reconnect the account.

OpenRouter controls its free-model availability and rate limits. The ERP does not silently switch to paid models. Keep confidential Stockland data out of external model prompts until the Owner has approved the provider's data-handling terms for that information.

Provider replacement remains source-controlled: implement `Stockland_Agent_Provider_Interface`, register the adapter through the existing provider-adapter filter, and pass the same modality, ERP authorization, audit, timeout, privacy and business-regression tests. Codex and GitHub Actions are developer/CI tools, not operational model providers.

See [first-five-agents-provider-installation.md](first-five-agents-provider-installation.md) for the complete provider setup, verification, replacement, backup/recovery and troubleshooting procedure.


## OpenAI Responses: one credential, five models

The operational OpenAI setup has two layers. The shared Owner-managed `openai_responses` configuration uses `https://api.openai.com/v1/responses`, host allowlist `api.openai.com`, and one encrypted OpenAI project key. It supplies the shared inbox's document/image path, `gpt-transcribe` recorded-audio transcription and `gpt-realtime-2.1-mini` live voice/camera configuration. The shared text model may be `gpt-6.2-sol`.

The five specialist route records independently use the Responses API, bearer auth and their own model IDs:

- `product-master`: `gpt-6.2-sol`
- `warehouse-inventory`: `gpt-6-luna`
- `retail-pos`: `gpt-6.1-terra`
- `procurement-receiving`: `gpt-6.2-sol`
- `management-intelligence`: `gpt-6.3-astra`

The five records intentionally have blank `api_key` fields and reuse the shared Owner-encrypted OpenAI Responses credential. The route store will not carry an old route-specific credential over when provider, protocol, authentication mode or endpoint changes. Every route is saved disabled first; only a successful live Responses function-calling probe enables that specialist. Failed or unavailable model IDs remain disabled.

Use `config/openai-five-agent-multimodel-routes.template.json` for the advanced editor, or select the OpenAI Responses guided preset in the Owner Configuration Room. Never paste a provider key into repository files, GitHub, route JSON, task prompts or browser code. The Developer Agent's repository runner credentials are a separate integration.

A specialist model does not change the ERP's tool permissions or business authority. All tool use still passes through the authenticated Stockland gateway, role/location checks, typed capability catalogue, approval policy and audit trail. Check the provider's current model access, price and usage limits before production use.
