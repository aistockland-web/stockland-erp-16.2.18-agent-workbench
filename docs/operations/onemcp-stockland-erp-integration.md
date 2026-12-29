# Stockland ERP integration with OneMCP

## Purpose

Stockland ERP 16.2.18 registers its own WordPress Abilities API tools. OneMCP v1.1.0 exposes those abilities from the WordPress site's existing Streamable HTTP MCP endpoint. This is an in-process integration: the tools execute in the existing Stockland WordPress/PHP application and database. No second MCP server, external router, relay or Cloudflare Worker is required for the MCP transport.

## Endpoint and authentication

Use the exact endpoint displayed by the installed OneMCP plugin. The standard route is:

```text
https://YOUR-WORDPRESS-HOST/wp-json/onemcp/v1/mcp
```

OneMCP authenticates remote clients with a WordPress Application Password over HTTPS Basic Authentication. Generate the password in the OneMCP Connection screen and keep it in the client's secure local configuration. Never put it in Git, the ERP route JSON, a prompt, a screenshot or a support message.

The Application Password inherits the WordPress user's permissions. Use a dedicated WordPress account that has an active Stockland ERP profile and the narrowest role appropriate to the intended tools. Do not use a general WordPress Administrator account for routine MCP activity. In OneMCP's Abilities screen, enable only the required `stockland-erp/*` abilities and disable unrelated WordPress write abilities (content, users, plugins, themes, menus and media writes) unless explicitly required.

## Registered Stockland abilities

### Operational read tools

- `stockland-erp/search-products` — Product Master / Warehouse SKU lookup.
- `stockland-erp/get-stock` — authenticated location-scoped stock lookup.
- `stockland-erp/list-pos-import-jobs` and `stockland-erp/get-pos-import-job` — Retail & POS import status.
- `stockland-erp/search-suppliers`, `stockland-erp/list-purchase-orders` and `stockland-erp/get-purchase-order` — authorized Procurement lookups.
- `stockland-erp/search-private-documents` — only the current user's own or explicitly shared documents.
- `stockland-erp/get-management-dashboard` — only when native Management Intelligence and cost/profit permissions allow it.

Every execution re-checks the authenticated WordPress user, active Stockland ERP profile, selected specialist's assigned capability, native ERP permissions, current branch/location scope, capability schema, atomic rate limit and metadata-only tool audit. External calls cannot choose an ERP role or widen a location scope. The first OneMCP release exposes only A0 read-only business capabilities.

### Owner-only specialist route controls

- `stockland-erp/get-agent-router-status` — read the five independent route statuses, endpoint/model labels and key-present flags. No key or ciphertext is returned.
- `stockland-erp/save-agent-router-draft` — save one specialist's provider/endpoint/model/auth draft; it is always left disabled.
- `stockland-erp/test-agent-router` — send a harmless provider function-calling probe for one specialist.
- `stockland-erp/activate-agent-router` — repeat the live probe and activate only that specialist if it passes and its own credential is already stored.
- `stockland-erp/disable-agent-router` — disable one specialist without changing the other four.

These controls require the authenticated Stockland Owner role; a WordPress Administrator flag alone is insufficient. The route-draft ability deliberately does not accept an API key. Enter each provider credential directly in the encrypted Owner Agent Configuration Room. The route store retains a key only while that same agent's provider, protocol, authentication mode, gateway and endpoint remain unchanged; changing route identity clears the old key. No credentials are shared between agents.

The current route protocol allow-list is OpenAI-compatible Chat Completions and Anthropic Messages. OpenAI Responses API route support is a separate protocol upgrade and is not implied by installing OneMCP.

## ChatGPT compatibility

OneMCP's Application Password / HTTP Basic authentication is suitable for MCP clients that support the OneMCP connection format. It is not the OAuth 2.1 authorization flow required by ChatGPT's authenticated custom MCP server connection. ChatGPT's current custom MCP connection availability is limited by workspace plan and policy; a Free ChatGPT account cannot be assumed to attach a custom remote MCP server.

Do not put an Application Password into the ChatGPT conversation or a tool call. A future ChatGPT-specific integration needs an OAuth 2.1 authorization layer in the Stockland WordPress application and an eligible ChatGPT workspace. It can still use the same OneMCP/Stockland ability contracts and does not require a separate business data server.

## What this does not enable

These are ERP business/configuration tools, not an AI inference provider. Installing OneMCP does not activate OpenAI models, recorded audio, live voice, image analysis, video processing or the floating inbox's multimodal provider. Those provider modalities remain configured and tested separately in the ERP Owner Configuration Room.
