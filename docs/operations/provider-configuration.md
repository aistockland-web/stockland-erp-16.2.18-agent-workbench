# Model and Connector Adapter Configuration — Runtime Secret Boundary

The Stockland ERP agent gateway is disabled by default. A model adapter can be enabled only after an authorized administrator has configured a registered adapter, an approved HTTPS endpoint, the correct authentication secret, model identifier, timeout and evaluation policy.

The product configuration contains adapter identifiers and environment-variable names only. Credentials are read by the server-side adapter from the installation's protected environment/secret facility. Never store a credential in Git, browser JavaScript, a JSON agent profile, the ERP business database or an installer artifact.

## Configuration responsibilities

1. Confirm the requested model/connector implements the registered Stockland adapter contract.
2. Register the adapter through the server-side adapter registry. The ERP validates the class/interface and the selected identifier; business capabilities do not contain provider-specific SDK calls.
3. Configure its endpoint and permitted HTTPS host names through protected server configuration. The runtime must reject destinations outside the Owner-configured allow-list, including redirects to an unapproved host.
4. Configure credentials in the server's secret facility. Never pass a secret into the browser, task prompt, logs or user-readable system status.
5. Select a supported model/connector identifier, request timeout, bounded tool rounds, retry behavior, rate/cost budget and retention controls.
6. Run capability, authorization, prompt-injection, schema, timeout, data-retention, provider-outage and golden-evaluation tests before enabling it.
7. Verify that ERP business operations continue when this adapter is disabled, disconnected or unavailable.

## Replace or remove an adapter

A replacement must implement the same adapter interface and structured input/output contract. Run the complete contract and evaluation suite before changing the installation's selected adapter. Disabling an adapter must not remove operational capabilities that do not require model calls. The original adapter may be removed only when no active profile/configuration depends on it and its replacement has passed the same tests.

The current workbench contains one concrete model adapter implementation. It is optional and disabled by default; it is not a mandatory ERP dependency or the only allowed architecture. Additional implementations require a real endpoint, authentication, egress policy, error handling and end-to-end test evidence.

## Developer Agent credentials

The Developer Agent runner uses a separate server-held model/API credential and callback-signing secret. Those secrets are delivered to the isolated job through protected CI secret variables. The model never receives repository-write tokens, source-artifact read tokens, callback secrets or live ERP credentials. The browser receives none of them.

## Status and incident response

The authenticated status endpoint reports only whether the adapter is enabled/configured and its non-secret adapter identity. It never echoes endpoint credentials, tokens, headers or private key material. An adapter outage is recorded as a provider/runtime error with request correlation, not as a failure of the ERP business database. Pause the adapter, rotate its server-side secret, review its allowed destinations and run the evaluation suite before re-enabling.
