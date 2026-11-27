# Provider Configuration — Runtime Secret Boundary

The initial bridge is disabled until the server has both a provider model ID and secret. The JSON registry declares the adapter and environment variable names; it never stores credentials.

Configure server-side in the disposable Codespace/WordPress configuration (or the production secret manager after a separate release approval):

```php
define( 'STOCKLAND_AGENT_MODEL', 'your-enabled-model-id' );
define( 'STOCKLAND_AGENT_API_KEY', getenv( 'STOCKLAND_AGENT_API_KEY' ) );
```

Do not commit a real key, paste it into chat, put it in browser JavaScript, or store it in a checked-in JSON file. Use a local-only environment variable or Codespaces secret. After setting the key, reload the WordPress service and call the authenticated `stockland-agent/v1/status` endpoint. Status must report only whether the provider is configured; it must never echo the secret.

Provider swap procedure:
1. Implement a new class conforming to the normalized adapter contract.
2. Verify the provider's supported API endpoint, auth and tool-call semantics.
3. Update `config/providers.json` to select the adapter (no secret).
4. Run the same capability, prompt-injection, timeout, privacy and golden-evaluation tests.
5. Enable through an explicit server-side flag.
6. Confirm a provider outage leaves all regular ERP workflows available.

OpenAI Responses is the only runtime adapter implemented in the first slice. Copilot Studio and custom service are intentionally marked not connected until endpoint and auth details are available. Codex is developer-only.
