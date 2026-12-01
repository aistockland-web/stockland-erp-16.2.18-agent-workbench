# Stockland runtime workspace

The runtime workspace separates provider-neutral execution contracts from optional provider adapters.

## Current contents

- `core/worker.js` is an adapter-injected task worker. It atomically claims at most one task, verifies the returned worker identity and lease, reloads live ERP execution context, resolves a versioned allow-listed capability, enforces capability authorization, applies a bounded execution timeout with an abort signal, and reports completion, approval wait, retry or failure through a task-store adapter.
- `core/worker.test.js` exercises the state transitions with synthetic in-memory adapters, including wrong-worker claims, expired leases, unsafe payloads, excessive configuration, missing authorization and timeout cancellation.
- `contracts/task-envelope.v1.json` and `contracts/claimed-task.v1.json` distinguish the event/task request from the worker's leased claim response.
- `contracts/worker-result.v1.json` describes a transport result; it cannot approve a business action or substitute for an ERP transaction receipt.
- `adapters/cloudflare-worker-reference/` contains a provider-specific source snapshot from ERP PR #164. It is not imported by the provider-neutral core and is not a deployment configuration.

## Core adapter contract

The core uses injected interfaces only. It does not import a database client, cloud SDK, queue client, model SDK, HTTP framework or provider runtime. A deployment supplies:

1. `taskStore`: atomic task claim, lease ownership, idempotent completion, approval-wait, retry and failure persistence;
2. `erp`: live execution-context resolution and typed capability calls that re-check authority in the ERP;
3. `capabilities`: an allow-listed registry keyed by capability ID and immutable version.

A claimed task must include the worker ID that acquired it, an unexpired lease token and expiry, a unique idempotency key, correlation ID, capability ID/version, bounded attempt count and a small JSON payload. Every state mutation must enforce task ID, worker ID and lease token. Expired leases must be recoverable. The ERP adapter must reload current role/location permissions; task payload identity fields are never trusted.

Capability execution receives an `AbortSignal` and must honor it. Domain operations must remain idempotent because a timed-out capability may have completed a remote side effect before the worker receives the timeout. The ERP domain service—not the worker—owns transaction and duplicate prevention.

## Local test

From this directory:

```sh
cd core
npm test
```

The tests use synthetic task and actor fixtures. They do not connect to WordPress, a live database, an external provider or an LLM.

## Not yet implemented

The core package is an execution kernel, not a complete deployed platform. The following still require separate implementation and evidence:

- durable ERP-owned task/outbox tables and ERP-side task creation, claim, heartbeat, result and recovery APIs;
- signed server-to-server request transport, key rotation and persistent nonce/replay storage;
- scheduler and authenticated event-source adapters;
- supervised worker process, heartbeat, bounded concurrency, queue backpressure and alerts;
- concrete Explorer/Implementer/QA/Reviewer profile-to-tool policies and a separate Miret role-to-operational-capability mapping;
- provider contract tests and external runtime deployment;
- disposable ERP E2E, cross-tenant/location negative tests, security, load, outage, recovery, backup/restore and exact integrated release provenance.

Do not treat the presence of this code as production readiness. The ERP remains the system of record; workers must not connect directly to its MySQL/MariaDB database or release Daily POS.
