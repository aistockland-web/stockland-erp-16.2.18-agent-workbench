# Provider Configuration — Runtime Secret Boundary

Stockland ERP 16.2.18 supports three distinct provider configuration surfaces: the five-agent Cloudflare/OpenAI-compatible route form, the optional OpenRouter account integration, and the separate OpenAI Responses/Realtimes adapter for the multimodal floating inbox. These surfaces are not interchangeable. Operational-route keys are encrypted server-side with AES-256-GCM and never returned by provider-status responses.

The five operational specialist model assignments are independent:
- Product Master
- Warehouse & Inventory
- Retail & POS
- Procurement & Receiving
- Management Intelligence

The initial model is `openrouter/free`. The operational provider accepts this router or explicit free-model IDs ending in `:free`; paid model IDs are rejected. The Developer Agent uses the same saved OpenRouter account and the same free-only model policy. OpenRouter's free router selects a free model at request time and supports the Responses API used by the isolated developer runner. Free-model availability, capabilities and request quotas are controlled by OpenRouter and may change.

The operational adapter uses text and Stockland ERP function calling. It routes every tool call through the existing ERP capability gateway and does not claim image, document, spreadsheet, audio, camera, live voice or video support. Modality claims for the floating inbox are controlled separately by its selected provider configuration.

## Connect the operational provider

The Owner opens **AI Agents & Configuration** in the ERP header, then **Agent Configuration Room**. For Cloudflare Workers AI, use the primary **Connect the five Stockland specialists** form: generate a fresh key locally, copy it into the Cloudflare Worker secret named STOCKLAND_ROUTER_API_KEY, deploy, return to the form, approve provider data handling, and run the five live function-call tests. The form supplies the endpoint, protocol, model and five route records automatically; raw route JSON is not needed. The five route credentials are encrypted independently by the ERP. The secret value is write-only at Cloudflare and cannot be confirmed by reading its binding metadata.

For the optional OpenRouter alternative, expand **Optional: alternative OpenRouter provider configuration**. Its one-click account flow uses PKCE (S256), validates the returned state in the browser session, exchanges the one-time authorization code, and passes the resulting key to the authenticated ERP save route. Manual API-key entry remains available there.

The Owner saves the five free-model assignments, acknowledges that prompts and selected ERP tool results may be sent to the external provider, and runs **Test all 5 model assignments**. The harmless test sends no Stockland ERP records. An account is not considered configured until the key is saved, data-handling acknowledgement is recorded, and the provider test succeeds.

The OpenAI API-key shortcut opens the OpenAI Platform credentials page. The Cloudflare operational route is not a substitute for the OpenAI Responses provider: it does not power the floating inbox image/document/audio/Realtime features or the Developer Agent Responses-compatible runner.

See [Existing Cloudflare Workers — deployment boundary review](cloudflare-existing-workers.md) before changing either deployed Worker. The current `erp` Worker is separate from the `stockland-agent-router`; the supplied Agents SDK/Assistant Durable Object sample is not a deployment configuration for this WordPress ERP.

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
