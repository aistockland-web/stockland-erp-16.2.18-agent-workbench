# Provider-neutral execution architecture for Stockland ERP 16.2.18

**Status:** owner-directed architecture baseline  
**Product:** one Stockland ERP 16.2.18 application and one authoritative business database

## Decision

The ERP owns its runtime, business state and required background operations. It must not depend on a named external host, cloud vendor, managed scheduler, workflow SaaS, AI vendor, queue vendor or a second ERP. The product may use infrastructure chosen by the customer, but infrastructure choice cannot change ERP capability or business authority.

The product's core consists of:
- the existing WordPress/PHP web and REST application;
- the existing MySQL/MariaDB business database;
- the native, first-party PHP queue and background worker;
- role/location-aware domain services and audit;
- installation-local media and private-document storage;
- backups, telemetry, health and recovery interfaces.

These components may be colocated or scaled across customer-owned servers. Placement and capacity follow measured workload, not provider-specific deployment assumptions.

## Work execution

### Request path

Short interactive work (login, POS screens, item lookup, stock availability, previews, normal settings and approvals) stays on the web/API path. Requests authenticate through the current ERP session, resolve Stockland identity and location scope server-side, call existing domain services, and complete without waiting for long model or batch operations.

### Durable background path

The first-party worker is implemented as the WP-CLI command wp stockland-automation-worker. It boots the same installed WordPress/ERP plugin, claims due work using the ERP-owned durable queue, and invokes registered handlers through existing domain services. It is run as a supervised CLI process in the ERP environment. The service can run alongside the web/database node or on additional compute under the customer's control. The worker implementation and operations runbook are present in the current review branch; exact-head CI and integration tests determine its verified delivery status.

A process supervisor is an operating-system facility used to keep the ERP's own worker alive; it is not a business-system dependency or another SaaS. The worker and its deployment template are shipped by the ERP workbench. The request-driven tick remains a safe fallback and local development path, not the only possible execution mode for installations that require continuous processing.

Queue processing must support atomic claims, lease expiry, retries with backoff, dead-letter/recovery, idempotency, bounded per-job resource use, concurrency controls and health reporting. No direct generic SQL capability is exposed to agents. A model or worker cannot invent an approval or post a transaction outside the existing business workflow.

### Event path

Business events are recorded only after the originating business transaction commits. They identify the domain record and event; they are not a substitute for approval, authority or business state. Consumers use idempotency keys and re-check the current record and authorization. Duplicate delivery cannot duplicate a stock or ledger effect.

### Agent path

The Developer Agent is an engineering capability within Stockland Admin; its isolated runner edits versioned workbench branches only. Operational agents run inside the ERP interface and use the same registered, role-aware capabilities as authorized users. Engineering tools are never exposed to operational specialists.

AI calls are optional and replaceable. If no model adapter is configured or a model service is unavailable, standard ERP functions still work. Model-generated content is untrusted input until validated by the ERP.

## Authority invariants

- The ERP database remains the only business system of record.
- Server-side authenticated identity determines user, role, branch, warehouse and record scope.
- All mutations pass through existing Stockland domain services, validations, locks, transactions, idempotency and audit.
- Daily POS remains a Branch Manager release process. No agent, event, worker or service process may release it.
- Product Master and Receiving/New Arrival remain separate from Daily POS.
- Agents cannot approve their own actions or bypass maker/checker, statutory, privacy, finance or payroll controls.

## Provider independence

The core imports no provider SDK for compute, scheduling, queue, document storage or AI. Stable interfaces permit compatible adapters, but business services do not call vendor APIs directly. Provider credentials are stored in the selected deployment's secret facility, never in source code, browser storage, ERP business tables or installer packages.

Provider-specific deployment examples are not part of this repository. The release package contains the first-party product runtime and provider contracts only.

## Resource budgeting

The worker samples real memory and execution availability and applies an operation-specific safety budget. CPU, memory, storage and parallelism are calculated from measured workload and benchmark data in the companion [environment requirements](ERP_ENVIRONMENT_REQUIREMENTS_2026-12-03.md).

There is no application-wide capacity profile and no hosting-plan ceiling. A safe parser/file validation bound is a security/resource guard for that operation; it is not a reduction of the business scope or a preset server tier.

## Availability and recovery

The environment must include:
- persistent database and uploaded-file storage;
- automatic backups outside the primary failure domain;
- tested database and file restore;
- health, worker queue, resource and backup freshness status;
- alerting for oldest queued task, repeated retries, dead-letter work, disk pressure, database saturation, PHP worker exhaustion and backup failure;
- an upgrade/rollback mechanism based on the exact installed package identity.

Recovery objectives (RPO/RTO) and numeric sizing must be recorded from the Owner's business continuity requirements and demonstrated in restore drills. Do not invent a claim that an unmeasured backup, service or worker is available. Worker operations are documented in docs/operations/first-party-worker-operations.md.

## Implementation evidence

The workbench must test the installed worker lifecycle, restart, lease expiry, duplicate delivery, parallel workers, retry and recovery, PHP 8.3/8.4, MySQL/MariaDB, POS release invariants, warehouse/finance/payroll regression and package rollback. The architecture document is not proof of a live worker or production deployment.
