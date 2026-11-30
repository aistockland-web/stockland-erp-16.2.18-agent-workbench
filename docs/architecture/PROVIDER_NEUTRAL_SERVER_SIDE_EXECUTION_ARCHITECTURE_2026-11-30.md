# Provider-neutral server-side execution and four-agent runtime architecture

Date: 30 November 2026  
Status: architecture baseline for isolated workbench development; implementation and deployment are not yet evidenced.  
Repository: aistockland-web/stockland-erp-16.2.18-agent-workbench  
Source design branch: reconcile/server-side-agent-runtime-2026-11-30  
Integrated implementation branch: upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30

## 1. Decision and scope

Stockland ERP 16.2.18 remains the business system of record. This design moves scheduled work, event-triggered work and agent execution out of the user's browser and away from the constrained ERP web-host process. It does not make the ERP depend on Oracle Cloud, Cloudflare, n8n, a particular virtual machine, a particular queue vendor or an LLM provider.

The owner-provided hosting constraint is approximately 510 MB of available memory on the ERP host. Treat this as a design constraint, not as a measured benchmark from this repository. Do not place four resident agent processes, model runtimes, large import workers or a general-purpose orchestration stack on that host. Its WordPress/PHP application should handle short, bounded authenticated requests and continue to own the ERP database, business rules, role/location authority, transactions and audit history.

The four-agent capability is to execute in a separate server-side execution plane. “Server-side” means supervised backend execution independent of a user's browser session; it does not mean that every worker must run on the same server as WordPress. The execution plane can be hosted by any compatible provider through adapters that implement the contracts in this document.

This document is a design and reconciliation baseline. It does not claim that a worker runtime, provider, external server, queue, memory service or production integration is deployed. No Oracle host, Cloudflare account, n8n instance or external source server was contacted or connected as part of this repository change.

## 2. System boundaries

### 2.1 ERP host — system of record

The ERP host retains:
- WordPress authentication and Stockland user profiles;
- role, branch and warehouse authority resolution;
- the authoritative business database and transaction services;
- the durable task and event-outbox records, subject to a separately reviewed additive schema;
- approval state, audit correlation and business ledgers;
- small, bounded REST endpoints for task claim, heartbeat, result acknowledgement and event intake.

The ERP host must not run long model calls, wait for external AI APIs, run document extraction in a PHP request, or host four permanent agent processes. Each HTTP request should validate, persist or return a small result and then finish.

### 2.2 Remote execution plane — provider-neutral

The remote plane contains logical services, not mandatory named vendors:
1. Scheduler adapter — emits due schedule events and wakes workers.
2. Event intake adapter — authenticates approved external event sources and forwards minimal envelopes.
3. Worker supervisor — runs bounded worker instances, tracks heartbeat and enforces concurrency and timeouts.
4. Durable dispatch channel — carries task references or wake-up signals. It is not a second ERP ledger.
5. Agent orchestrator — selects a registered agent profile and a versioned capability from an allow-list.
6. Agent runtime — performs bounded retrieval, validation, classification, extraction or drafting.
7. ERP connector — calls authenticated Stockland endpoints; it has no direct database connection.
8. Telemetry and recovery — records task IDs, status, latency, retry classification and operational alerts without logging secrets or unnecessary business data.

A provider may implement these services with containers, serverless functions, managed schedulers, a workflow engine or a small supervised VM. The core interface must not import that provider's SDK or require its proprietary database, workflow engine or identity service.

### 2.3 Four-agent execution

The four-agent design must be represented as four registered logical agent profiles under one orchestrator, not four privileged services installed on the ERP web host. Each profile must have:
- a stable agent ID and immutable configuration version;
- a declared purpose and explicit allow-list of capabilities;
- a data classification and branch/location scope;
- memory and tool budgets, request timeout and maximum task duration;
- a model/provider adapter selected by deployment configuration, not hardcoded into ERP code;
- structured input/output validation and a traceable task ID;
- a kill switch, per-agent concurrency limit and auditable denial path.

The Explorer, Implementer, QA and Reviewer definitions in the source technology work are engineering-agent profiles. They must remain isolated from operational ERP staff capabilities. Repository-editing and deployment tools belong only to an isolated engineering workspace; operational agents must not receive arbitrary shell, GitHub write, deployment or database tools. Do not infer that four TOML agent definitions are four production-ready ERP agents.

The runtime must support a concurrency setting of one or another explicitly bounded value for each profile. Do not run all four concurrently by default. The provider's actual memory and CPU limits must be measured before selecting concurrency.

## 3. Scheduled and event-triggered work

All substantial scheduled and event-triggered work should execute in the remote server-side plane. The ERP host remains the durable authority for whether a job exists, who requested it, what business scope applies and what final result was recorded.

### 3.1 Schedule flow

1. A provider-neutral scheduler adapter emits a schedule identifier, schedule version, due time and correlation ID.
2. The ERP intake validates the schedule allow-list and creates or locates the durable task using a unique idempotency key.
3. The worker supervisor wakes a bounded worker.
4. The worker claims a task through the ERP API using a short lease.
5. The worker reloads the current actor permissions, branch scope and current business record through ERP APIs.
6. The worker invokes one registered capability and reports progress or completion through the ERP API.
7. The ERP records the final status and audit correlation.

Do not rely on a visitor opening the website to run required jobs. WP-Cron may remain for lightweight compatibility tasks only where the hosting plan supports it; it must not be the execution engine for large imports, AI calls or four-agent orchestration. A request-triggered callback must never be treated as proof that a background task completed.

### 3.2 Business-event flow

Business events should be written to an ERP-owned transactional outbox in the same database transaction as the business change. A dispatcher publishes a signed minimal envelope. The receiving plane validates signature, timestamp, nonce/replay window, event ID, event version and source allow-list before it acknowledges durable acceptance.

The envelope should contain only an opaque event/task identifier, event type/version, source record reference, occurred-at value and correlation ID. Do not send passwords, raw HR/payroll data, complete sales exports, customer/employee records or arbitrary prompts in the envelope.

Use at-least-once delivery and idempotent consumers. Do not claim exactly-once network delivery. Protect task claims with atomic leases/locks and unique idempotency keys. A duplicate event must return the existing task/result or safely no-op without repeating a stock or ledger effect.

### 3.3 Proposed task lifecycle

The following states are a target contract, not a claim that the schema is already implemented:

- queued
- claimed
- running
- awaiting_input
- awaiting_approval
- completed
- failed
- cancelled
- recovery

The durable record should include task ID, request actor, source event, capability and version, branch scope, idempotency key, attempt count, next-attempt time, lease owner/expiry, status timestamps and audit correlation. Task payloads should contain the minimum required data; sensitive business facts should be reloaded through the ERP API after authorization.

## 4. ERP connector and authority boundary

The remote worker must not connect directly to WordPress MySQL/MariaDB. It must not receive a database password, shared administrator credential or arbitrary WP-CLI identity switch.

The ERP connector authenticates server-to-server using a dedicated, revocable service identity and signed requests. The ERP resolves the effective actor, active profile, role, branch/location access and allowed capability at execution time. Do not trust a role, user ID, branch ID or approval status supplied by a model, webhook body or stale task payload.

The worker calls a small, versioned capability API. That API must delegate to existing Stockland domain services and repeat the relevant authorization check inside the business transaction. A capability name in an allow-list is not itself proof of permission.

The result acknowledgement must be idempotent and correlated to the originating task. Worker retries must not duplicate postings. The ERP audit chain records the actual initiating actor, actual approving actor where required, execution identity, source event, task ID and domain transaction result.

## 5. Daily POS and business approval invariants

The mandatory Daily POS flow remains:

**Upload → validate → stage → reconcile → Branch Manager review → Branch Manager release → exactly-once ERP posting.**

The assigned Branch Manager release remains the final and sole business release approval for Daily POS. Do not add another Owner/Management approval after it. A schedule, event trigger, external worker, agent, service account or successful preview response cannot release sales or create a release receipt.

The agent/worker may validate, compare, reconcile and prepare the job within existing permissions. It must stop at the existing Branch Manager approval boundary. Posting may proceed only when the ERP verifies the real Branch Manager release record and uses the existing transaction, lock, idempotency and audit services.

Keep the three import workflows distinct:
- Daily third-party POS sales import;
- Product Master catalog import;
- Receiving/New Arrival import.

Product Master import must not create physical stock. Receiving must retain its existing PO, authority and warehouse acceptance path. No generic agent upload may collapse these workflows.

The same boundary applies to requisitions, stock movements, transfers, returns, finance, procurement and HR/payroll. Agents may not approve their own work, mutate audit history, set statutory payroll rules, issue payouts or bypass maker/checker controls.

## 6. Memory and model-provider boundary

Separate short-lived conversation context, durable operational task state, curated knowledge and transactional ERP data. The ERP database remains authoritative for stock, sales, price, tax, payroll, balances and approval status. Vector search is never a source of current balances or authorization.

Only approved, versioned SOPs and non-sensitive reference material may enter curated knowledge memory. HR/payroll vault content, employee identity documents, salary/bank data, raw customer/supplier records, credentials and unreviewed model output must not be embedded. Retrieval permissions are applied before content is shown to a model and must derive from the authenticated ERP actor.

LLM/model calls are optional adapters. ERP operations must continue when a model provider is unavailable. Persist only approved summaries with source, hash, version, classification, allowed roles/locations, reviewer and expiry metadata. Conversation deletion, knowledge-source withdrawal and retention must include cache/vector deletion.

## 7. Provider neutrality and deployment examples

The ERP core and provider-neutral worker contract must not depend on Oracle, Cloudflare, n8n, a named VM image, a proprietary queue, a proprietary vector service or a particular LLM provider.

- The directory deploy/oracle-free is retained as an optional Oracle Cloud reference example only. Its VM sizing, container topology and setup steps are not mandatory Stockland architecture and are not evidence of a live Oracle deployment.
- PR #164 in aistockland-web/Erp-version-16.1.89 currently contains a Cloudflare Workers/Workflows/D1/Wrangler implementation slice. Treat it as a provider-specific adapter candidate and security-contract reference, not as the provider-neutral core.
- n8n may be an optional event adapter. The ERP cannot require n8n to post POS, move stock, run payroll or close finance.
- A database or queue chosen by a provider is a dispatch/metadata adapter only. It must not replace the ERP ledger or authoritative task status.

A provider adapter may be adopted only after it implements the stable worker, scheduler, event, secret, telemetry and recovery contracts; passes contract tests; and has a documented exit path to another compatible provider. No provider-specific resource is provisioned by this design.

## 8. One-pack installer and upgrade boundary

The target deliverable remains one integrated Stockland ERP installer/upgrade pack, not a separate agent installer. The eventual integrated pack may include the ERP-side bridge, additive schema migrations, capability registry, configuration validation, health checks, deployment manifests, runtime source bundle and verification evidence.

The constrained ERP host must not run the four agents simply because their source ships in the same installer ZIP. The installer must register/configure the ERP-side connector and describe the external runtime deployment. Worker processes execute in the separate provider adapter environment.

Do not change the frozen/certified 16.2.18 installer or its baseline branch as part of this work. Reconcile and test in the isolated workbench first. A future additive installer must have an exact source commit, deterministic build, manifest, SHA-256, SBOM/provenance, migration test, rollback evidence and end-to-end proof against a disposable copy. No separate agent-only installer is to be created.

## 9. Required engineering gates before activation

At minimum, the implementation needs reproducible evidence for:
1. Contract tests proving provider-neutral adapters can be substituted without changing ERP business logic.
2. Authentication, HMAC/signature verification, replay protection, request limits and secret rotation.
3. Atomic task claim, lease expiry/recovery, duplicate delivery, concurrent worker and idempotency tests.
4. Live role/branch re-check, capability allow-list, stale permission and unauthorized service-account tests.
5. Daily POS release-boundary tests proving agents cannot release and cannot post before the real Branch Manager release.
6. Separate Product Master and Receiving workflow regression tests.
7. Stock, ledger, requisition, finance and HR/payroll regression tests for any capability that touches those domains.
8. Timeout, retry/backoff, dead-letter, worker restart, provider outage, queue backlog and alert-delivery tests.
9. Data minimization, log redaction, retention/deletion, knowledge retrieval ACL and prompt-injection tests.
10. Load and memory tests under the user's actual host/runtime limits, including the ERP host's approximately 510 MB budget and external worker concurrency.
11. Backup/restore, off-host backup, numeric RPO/RTO and operational runbook evidence.
12. Exact commit CI, security scans, SBOM, immutable dependency references and artifact checksum verification.

Engineering acceptance remains evidence-based and exact-commit-specific. The current branch adoption and implementation disposition is recorded in docs/engineering/BRANCH_TECHNOLOGY_ADOPTION_REGISTER_2026-11-30.md and the integrated installer upgrade plan. This architecture document does not close an engineering gate, change a legal/payroll acceptance decision or authorize production activation.

## 10. Implementation sequence

1. Freeze the provider-neutral contracts and task state model in this workbench.
2. Build and test a small provider-neutral worker kernel with injected task-store, ERP connector, scheduler and capability adapters.
3. Extract/review the safe contracts from PR #164; isolate Cloudflare-specific code behind an optional adapter rather than copying it into core.
4. Implement ERP-side additive task/outbox/claim/result APIs against the exact 16.2.18 source in an isolated development branch.
5. Add external schedule and event adapters, first with synthetic fixtures and no production secrets.
6. Map the four logical agent profiles to scoped capabilities and explicit concurrency/resource budgets.
7. Run authority, idempotency, stock/ledger, payroll, security, performance, recovery and cross-provider contract tests.
8. Reconcile the remaining open PR content as recorded in docs/RECONCILIATION_LEDGER_ERP_PULL_REQUESTS_2026-11-30.md.
9. Produce one integrated installer/upgrade artifact only after the applicable engineering gates are evidenced.

## 11. Change record

This document is the provider-neutral design baseline adopted into the isolated 16.2.18 upgrade branch. It records architecture and sequencing, not proof of runtime completion. It does not connect to a provider, deploy a service, change the ERP source repository, modify the immutable installer, execute a production migration or update production data. The implementation steps above remain pending until their exact source and test evidence is committed.
