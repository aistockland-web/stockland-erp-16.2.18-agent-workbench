# Provider Adapter Change

A provider adapter implements the shared request/response contract without owning ERP business rules.

Required checks:
- Verify official endpoint, supported API and current authentication contract.
- Keep provider secrets server-side, never in the browser or repository.
- Test typed tool schemas, tool-call loop, refusal/incomplete/error handling.
- Enforce timeouts, usage/cost limits, circuit breaker and disable switch.
- Minimize data sent to the provider; redact logs and avoid unnecessary HR/finance/customer information.
- Re-run the same capability evaluation suite for every provider.
- Do not call Codex a runtime data provider. Copilot requires an actual callable service endpoint.
