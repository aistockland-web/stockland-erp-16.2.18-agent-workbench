# Server-Side Execution, Durable Queue and Agent Architecture

**Product:** Stockland Ethiopia ERP 16.2.18  
**Date:** 3 December 2026  
**Status:** implementation and verification record for the ERP-owned runtime

## Product and data boundary

The WordPress/PHP ERP and its MySQL/MariaDB database remain the only Stockland business application and system of record. The queue, task state, audit correlation, idempotency keys and business entities remain inside that installation. The runtime is not a second ERP, business database, approval system or identity service.

## Request execution

Interactive operations—login, POS, stock lookup, receiving preview, user settings and approvals—run through the existing authenticated WordPress/REST application. Server-side identity determines role, branch/location and record scope. All business writes pass through existing Stockland domain services, validation, locks, transactions, idempotency and audit.

The request-driven due-work tick remains a bounded fallback. It performs no queue processing when no due record exists.

## First-party background execution

The ERP-owned durable MySQL queue is processed by the same installed PHP plugin and Stockland domain services. Its runtime provides:
- atomic queue claims and lock ownership;
- lease expiry and recovery of interrupted jobs;
- idempotency keys and duplicate detection;
- bounded time/memory budgets derived from the active PHP execution environment;
- retry/backoff and terminal/dead states;
- metadata-minimized job/event storage and bounded retention;
- observable tick, queue and failure status.

The first-party WP-CLI commands are:
- wp stockland-automation-run — one due-work tick;
- wp stockland-automation-worker — a supervised worker loop with configurable idle delay, bounded diagnostic runs and graceful SIGTERM/SIGINT handling where available.

The continuous worker is a process of this ERP. The deployment environment supervises it as it supervises the application/database processes. The worker uses the same protected WordPress configuration and no second database. No third-party scheduler or queue is required.

The worker code exists in the review branch; exact-head tests must verify its lifecycle, queue recovery and installer packaging before it is described as production-ready. A design note or command definition alone does not prove that a live process is running.

## Event and agent execution

Business events are emitted only after the originating transaction commits. A consumer re-reads the current record and authority before any follow-on action. Replayed event delivery cannot duplicate stock or ledger effects.

The Developer Agent is an engineering capability in Stockland Admin. It edits only an isolated versioned workbench branch and uses a bounded runner with synthetic fixtures. Operational agents run in the ERP UI and access registered typed capabilities; they do not receive source-editing tools, arbitrary SQL or privileged approval/posting functions.

AI/model calls are optional, replaceable and server-side. If a selected adapter is disabled or unreachable, normal ERP functions continue. Model output is untrusted until validated by the ERP.

## Environment and resource budget

The web process, database, background worker and file/document storage may be colocated initially or separated when benchmark data justifies it. Capacity follows measured workload: interactive concurrency, p95/p99 latency, PHP RSS, database hot set/lock waits, import validation cost, POS peaks, warehouse movement, financial/payroll batches, queue age, worker CPU/RSS, storage growth, backup and restore time.

There is no application-wide capacity tier and no provider-derived ceiling. A parser/file validation bound is a safe operation limit, not a reduced ERP edition. Numeric production sizing requires exact-package baseline, expected-peak, burst, soak, DB contention, POS/import/warehouse/finance/payroll/agent and backup/restore benchmarks.

## Operational and business authority

- Daily POS is released only by the assigned Branch Manager, who remains the final and sole business release authority.
- Product Master and Receiving/New Arrival remain separate workflows.
- Workers and agents cannot approve their own work, release POS or bypass maker/checker.
- Finance/payroll, privacy, HR and statutory controls remain in the existing ERP services.
- Core ERP operation does not depend on a model, external connector, network, device or background worker being available.

## Recovery and release

The environment must support tested database/file backup and restore, worker restart, expired lease recovery, dead-letter inspection, queue-age monitoring, package rollback and source/artifact identity. No claim of a successful production restore or deployed worker is made without its exact test/run evidence.
