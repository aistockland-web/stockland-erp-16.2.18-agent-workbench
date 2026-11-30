# Stockland runtime workspace

The runtime workspace separates provider-neutral execution contracts from optional provider adapters.

## Current contents

- `core/worker.js` is a small adapter-injected task worker. It claims one task, reloads live ERP execution context, resolves a versioned allow-listed capability, and records completion, approval wait, retry or failure through an injected task-store adapter.
- `core/worker.test.js` tests worker state transitions with synthetic in-memory adapters.
- `contracts/` contains versioned JSON Schemas for a minimal task envelope and worker result.
- `adapters/cloudflare-worker-reference/` contains a provider-specific source snapshot from ERP PR #164. It is not imported by the provider-neutral core and is not a deployment configuration.

## Core adapter contract

The core uses injected interfaces only. It does not import a database client, cloud SDK, queue client, model SDK, HTTP framework or provider runtime. A deployment supplies:

1. `taskStore`: atomic task claim, lease ownership, idempotent completion, approval-wait, retry and failure persistence;
2. `erp`: live execution-context resolution and typed capability calls that re-check authority in the ERP;
3. `capabilities`: an allow-listed registry keyed by capability ID and immutable version.

The task store must make claims atomic and enforce the lease token on every status mutation. Expired leases must be recoverable. The ERP adapter must reload current role/location permissions and preserve the true actor and execution identity. The capability's domain operation must enforce its own transaction and idempotency. The worker cannot provide these guarantees if an adapter does not implement them correctly.

## Local test

From this directory:

```sh
cd core
npm test
```

The tests use synthetic task and actor fixtures. They do not connect to WordPress, a live database, an external provider or an LLM.

## Not yet implemented

The core package is an execution kernel, not a complete deployed platform. The following still require separate implementation and evidence:

- durable task-store adapter and ERP-side task/outbox/claim/result endpoints;
- signed server-to-server request transport, key rotation and replay storage;
- scheduler and event-source adapters;
- supervised worker process, heartbeat and bounded concurrency;
- concrete four-agent profile-to-capability mappings;
- provider contract tests and external runtime deployment;
- install/upgrade integration and full security, load, recovery and business E2E tests.

Do not treat the presence of this code as production readiness. The ERP host remains the system of record; workers must not connect directly to its MySQL/MariaDB database.
