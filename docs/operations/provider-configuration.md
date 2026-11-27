# Provider Configuration — Runtime Secret Boundary

The runtime bridge is disabled by default. Enable it only when a model ID and API key are configured on the server. The JSON registry declares adapter and environment variable names; it never contains credentials.

Configure in local Codespaces/WordPress server configuration (never in Git or browser JavaScript):

```php
define( 'STOCKLAND_AGENT_ENABLED', true );
define( 'STOCKLAND_AGENT_MODEL', 'your-enabled-model-id' );
define( 'STOCKLAND_AGENT_API_KEY', getenv( 'STOCKLAND_AGENT_API_KEY' ) );
```

Set `STOCKLAND_AGENT_API_KEY` in the server environment or Codespaces secret. Do not commit a real key, paste it into chat, or put it in a JSON config. Reload the WordPress service and call authenticated `stockland-agent/v1/status`. The response reports only configured/not-configured state and never echoes secrets.

Provider swap:
1. Implement a class using the normalized adapter contract.
2. Verify the official endpoint, API/auth and function-call semantics.
3. Change `config/providers.json` selection without changing ERP domain tools.
4. Re-run capability, prompt-injection, timeout, privacy and golden evaluation tests.
5. Enable using a server-side flag.
6. Confirm provider outage leaves regular ERP functions available.

OpenAI Responses is the only runtime adapter implemented in the first slice. Copilot Studio and custom service are unconnected until their callable endpoints and auth are provided. Codex is developer tooling, not a runtime data provider.
