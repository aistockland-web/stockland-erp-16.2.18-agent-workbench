# Provider Configuration — Runtime Secret Boundary

The Stockland ERP 16.2.18 Agent Configuration Room now supports an Owner-managed OpenRouter free-tier adapter. The key is entered through the standalone ERP frontend, encrypted server-side with AES-256-GCM, and never returned by the provider-settings read endpoint. The original OpenAI Responses adapter remains available for compatible multimodal configuration.

The first five independently configurable specialist model assignments are:
- Product Master
- Warehouse & Inventory
- Retail & POS
- Procurement & Receiving
- Management Intelligence

The initial free model is openrouter/free. The server accepts only this free router or explicit model IDs ending in :free; it rejects paid model IDs. The adapter uses text and Stockland ERP function calling, and routes every tool call back through the existing ERP capability gateway. It does not claim image, document, spreadsheet, audio, camera, live voice or video support.

The Owner opens **AI Agents & Configuration** in the ERP header, saves the provider key and five model assignments, confirms the external data-handling notice, then runs the harmless **Test live provider connection**. That probe sends no Stockland ERP records or tool definitions. The live model call is not considered verified until the provider key has been saved and this probe succeeds.

The detailed integrated installation, five-agent activity checks, replacement procedure, backup/recovery guidance and troubleshooting are in [first-five-agents-provider-installation.md](first-five-agents-provider-installation.md).

Never commit provider credentials. Keep secrets out of agent profiles, GitHub issues/PRs, source code, client-side logs and installer archives. The encryption key is derived from the site's WordPress salts unless STOCKLAND_AGENT_PROVIDER_ENCRYPTION_KEY is set as a stable server secret. Preserve the original salts and any stable encryption secret during backup/restore; after a restore, verify the key can decrypt or enter a new provider key.

OpenRouter free models have provider-controlled availability and rate limits. The router is free-only and the ERP does not configure paid-model fallbacks. Keep confidential Stockland data out of external model prompts until the Owner has explicitly approved the provider's data-handling terms for that information.

Provider replacement remains source-controlled: implement Stockland_Agent_Provider_Interface, register the adapter through the existing provider-adapter filter and pass the same modality, ERP authorization, audit, timeout, privacy and business-regression tests. Codex and GitHub Actions remain developer/CI tools, not operational model providers.
