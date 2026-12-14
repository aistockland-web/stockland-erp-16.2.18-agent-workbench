# Stockland ERP 16.2.18 — first five agents and provider installation

## Product and access boundary

This is one additive upgrade to the existing Stockland Ethiopia ERP 16.2.18 product. It does not create a separate assistant application. The Owner opens **AI Agents & Configuration** from the standalone ERP application's header. The existing floating inbox, specialist registry, Stockland capability gateway, audit trail and business services remain the execution path.

## Provider selection and multimodal operation

The five operational agents share the active Owner-selected provider adapter and the same ERP capability/security gateway. The Owner can select the provider in the in-product **AI Provider Settings** card; an explicit server or Owner-saved adapter choice takes precedence over the optional five-specialist OpenRouter settings. When no explicit adapter has been selected, a saved OpenRouter configuration may be used as the fallback.

For the full multimodal inbox, select **OpenAI Responses** in Owner AI Provider Settings and configure its encrypted API key, text model, transcription model and Realtime model. The OpenAI Responses adapter declares support for image, document and spreadsheet inputs, audio-file transcription, Realtime voice and image-capable live-camera frames when the configured Realtime model supports them. Native video input is not declared; uploaded video uses the implemented file-processing path, and live camera uses bounded image frames. Do not assume every model supports every modality: the capability/status response controls which controls are enabled.

The optional five-agent OpenRouter room provides a text-and-tool fallback. Its initial per-specialist assignment is openrouter/free:

| Specialist | Real ERP work scope |
|---|---|
| Product Master | Search and validate SKU/product records; prepare workflow briefs |
| Warehouse & Inventory | Read SKU stock at locations authorized to the signed-in user; prepare workflow briefs |
| Retail & POS | Read daily POS import jobs and reconciliation state; prepare workflow briefs |
| Procurement & Receiving | Search suppliers and POs; prepare purchase-order draft, submit, approval or receiving proposals through existing ERP confirmation and role checks |
| Management Intelligence | Read the authorized management dashboard and prepare workflow briefs |

Each specialist has its own OpenRouter model assignment field. The Owner can replace a single model with another supported :free model ID without editing Stockland business services. These five OpenRouter assignments are active only while OpenRouter is the selected adapter; they do not override an explicit OpenAI Responses or Ollama selection. The provider adapter itself remains replaceable through the existing Stockland provider interface.

The model is not the authority for business actions. The current ERP user, specialist profile, registered capabilities, location scope, capability quotas, audit events and confirmation boundary remain authoritative. No generic SQL, unrestricted CRUD, self-approval or direct agent posting is added.

## Installation and initial connection

1. Back up the existing ERP plugin directory and authoritative database.
2. Install the integrated upgrade ZIP over the existing Stockland ERP 16.2.18 plugin. Do not install a second ERP plugin or create another application/database.
3. Sign in with the Stockland Owner account and open **AI Agents & Configuration** from the ERP header.
4. Choose the active adapter in **Owner AI Provider Settings**. For full multimodal use, select **OpenAI Responses**, enter the server-side API key and text/transcription/Realtime model IDs, and save the configuration. The key is encrypted on the ERP server and is never returned to the browser.
5. To test the optional OpenRouter route instead, open **Agent Configuration Room → Live AI provider and five specialist models**. Have an adult authorized Stockland account holder/company administrator manage the provider account and API key, following the provider's age and organization terms. Never paste the key into ChatGPT, GitHub, source files, JSON agent definitions, pull-request comments, a Codespace notebook or a browser console.
6. Paste the key into the Owner-only **OpenRouter API key** field. Leave the five initial model values as openrouter/free, or enter a supported free model ID ending in :free for an individual specialist.
7. Read and accept the external data-handling acknowledgement, then select **Save provider and model assignments**.
8. Select **Test all 5 model assignments**. The ERP sends one harmless fixed test prompt for each specialist from the server. It sends no Stockland records and no ERP tool definitions for these connection checks.
9. Start a new conversation in the existing floating ERP inbox and select each specialist. Commission with test/non-confidential data first.
10. Review the specialist registry revision and Runtime Observability after test activities.

The provider API key is accepted for saving only over HTTPS and is encrypted server-side with AES-256-GCM before it is stored. The API key and encrypted ciphertext are not returned by provider-status REST responses. The UI only receives a boolean indicating whether a key is present. The status “Credential saved” means the key is stored; it does not claim network connectivity. Use **Test all 5 model assignments** for that verification.

## Five commissioning activities

Use a test SKU and test records. Each task should be performed under a Stockland user role that is permitted to see the relevant data.

- **Product Master:** ask for an exact lookup of a known test SKU. Confirm the response uses the existing Product Master capability rather than invented catalog data.
- **Warehouse & Inventory:** ask for the stock quantity of that same SKU at one authorized location. Confirm that a location outside the current user's scope is not returned.
- **Retail & POS:** ask the specialist to list daily POS import jobs and explain their validation/reconciliation status. It must not release or post an import.
- **Procurement & Receiving:** ask the specialist to find a test supplier, read a test PO, and prepare a draft workflow proposal. Any action requiring confirmation must remain pending until the existing authorized ERP user confirms it.
- **Management Intelligence:** ask the specialist to summarize the management dashboard available to the current role.

CI contains a fake-HTTP, synthetic-data protocol test for all five specialist IDs. It verifies that each calls its intended capability through the Stockland gateway and that a deliberately unassigned finance action is rejected. This proves application wiring and gateway boundaries; it does not prove that a live provider account has been connected.

## Free-tier behavior

The openrouter/free router chooses an available free model compatible with the request features; the application does not add paid-model fallbacks. Explicit :free model IDs are also accepted. Availability, response quality and rate limits are controlled by the external provider and may change. A free provider is suitable for low-volume commissioning and experimentation, not a production service-level guarantee.

The OpenRouter free adapter supports text and Stockland ERP function calling only. It intentionally declares image, document, spreadsheet, recorded-audio, live voice, camera and video as unsupported. It rejects attachments instead of silently claiming to analyze them. For the full multimodal workflow, select the configured OpenAI Responses adapter; the five specialists remain available through the same inbox and role-filtered gateway. Provider/model capability flags determine which specific media controls are available at runtime.

## Security and recovery

- The long-lived API key is held only by the server-side provider store and encrypted with AES-256-GCM.
- The encryption key is derived from the WordPress installation salts unless STOCKLAND_AGENT_PROVIDER_ENCRYPTION_KEY is configured as a stable server secret.
- Preserve the original salts and any stable encryption-key environment secret in backup/restore and migration procedures. Changing salts without preserving the original encryption key can make a stored provider key unreadable; after restore, enter a fresh key in the Owner configuration room.
- Provider secrets are excluded from the installer, registry JSON, browser read responses and observability events.
- External model providers process prompts and tool results sent to them. Keep customer, employee, payroll, supplier and finance-confidential data out of provider prompts until the Owner has explicitly approved the provider's data-handling terms for that information.

## Troubleshooting

| Problem | Check |
|---|---|
| Provider shows not connected | Key saved, data-handling acknowledgement, outbound HTTPS and provider account allowance |
| Live connection test fails | Re-enter/rotate the key, check current free-model availability and account rate limits |
| Specialist is missing from the inbox | Confirm the agent profile is enabled and the signed-in role is assigned to it |
| An action returns not authorized | Review that user's native ERP role and specialist capability list; do not broaden access to silence a denial |
| Attachment is rejected by OpenRouter free adapter | Expected for this text-only adapter; switch to the existing multimodal-capable provider |
| Key cannot be decrypted after a restore | Restore the original salts/stable encryption secret or re-enter a new provider key |
| Provider unavailable | Normal ERP workflows remain available; the agent call fails closed and no ERP transaction is posted |


## OpenAI Responses — five-agent multi-model configuration

The first-class OpenAI configuration uses one Owner-managed OpenAI API credential for five independent Responses API routes. Each specialist has its own model ID, while all model requests continue through the Stockland ERP gateway and its existing role, branch/location, typed-capability, confirmation and audit controls.

### Shared OpenAI credential and multimodal inbox

An authorized Stockland Owner or account administrator should configure the provider credential in **Agent Configuration Room → Multimodal provider for the floating inbox**:

| Field | Value |
|---|---|
| Adapter | `openai_responses` |
| API endpoint | `https://api.openai.com/v1/responses` |
| Allowed hostname | `api.openai.com` |
| Shared text model | `gpt-6.2-sol` |
| Recorded-audio transcription | `gpt-transcribe` |
| Live voice / camera Realtime | `gpt-realtime-2.1-mini` |

Enter the OpenAI project API key only in this Owner-only password field. Enable the provider, accept the external data-handling notice, **Save multimodal provider**, and run **Test provider connection**. The ERP encrypts the credential at rest and only returns a set/not-set indicator. Do not put the key in route JSON, GitHub, source files, a support conversation or a browser console.

The shared OpenAI adapter remains responsible for attachments, recorded-audio transcription, live Realtime voice and eligible camera frames. The text routes described below do not replace this shared multimodal configuration.

### Five independent model assignments

Choose **OpenAI Responses · five independent GPT models** in the five-agent provider selector. The setup uses these currently published model IDs:

| Specialist | Responses model | Intended workload |
|---|---|---|
| Product Master | `gpt-6.2-sol` | Catalogue, SKU and product-data assistance |
| Warehouse & Inventory | `gpt-6-luna` | Focused, high-volume stock and location questions |
| Retail & POS | `gpt-6.1-terra` | Fast POS and retail workflow assistance |
| Procurement & Receiving | `gpt-6.2-sol` | Supplier, purchase-order and receiving assistance |
| Management Intelligence | `gpt-6.3-astra` | More complex cross-domain management summaries |

This is a multi-model deployment using four model families; Sol is intentionally shared by Product Master and Procurement & Receiving. Model names and availability are subject to the provider's current catalogue and project access. Check current pricing and usage limits before enabling routine production traffic. Astra is the premium assignment and should be reserved for the more complex management workload.

The quick setup does not ask for a second key in the five-route form. It reuses the shared OpenAI key held by the Owner-only multimodal provider store. The five route JSON records leave `api_key` blank intentionally. Route-specific credentials, where separately chosen, are still encrypted independently.

### Safe activation sequence

1. Confirm the shared OpenAI Responses provider is saved, enabled and its own connection test passes.
2. Select **OpenAI Responses · five independent GPT models** in the guided five-agent setup.
3. Confirm the provider data-handling acknowledgement.
4. Select **Save provider and test all five specialists**. The ERP first saves all five routes disabled.
5. The server sends a small, fixed function-calling probe to each configured model using the Responses API. No Stockland customer, supplier, employee, inventory, financial or other business records are included in these probes.
6. After the five individual tests finish, the ERP enables only the specialists that passed. Any model that is unavailable, not entitled, or fails function calling stays disabled.
7. Start with non-confidential test records and role-appropriate read-only questions. Review the results in Runtime Observability before normal business use.

The route template is `config/openai-five-agent-multimodel-routes.template.json`. It deliberately contains no API credential and has every route disabled. The Developer Agent's GitHub runner configuration remains separate; do not replace its integration key or callback credentials with the operational OpenAI key.

This configuration does not give a model direct database access or permission to perform business transactions. Every tool call continues through the existing ERP capability gateway; existing business permissions, approval tiers, maker-checker controls and audit records remain authoritative.
