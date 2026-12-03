# Stockland ERP 16.2.18 — Technology Advancement and Full-Operation Roadmap

## 1. Product decision

Advance the existing Stockland Ethiopia ERP as one complete WordPress/PHP application, one authoritative MySQL/MariaDB business database and two integrated agent planes. Do not replace it with another ERP or make business operations depend on an unrelated hosting provider, cloud service, scheduler, queue product or model vendor.

The environment is specified by Stockland's workloads and service objectives. There is no product-wide capacity tier or legacy hosting ceiling. Numeric server sizing is derived from reproducible workload benchmarks of the exact installer and overlay.

## 2. Two integrated agent planes

### ERP Developer Agent — Stockland Admin

The Developer Agent accepts change requests and structured input such as API/OpenAPI, JSON/JSON Schema, configurations and sample files. It inspects the exact product source and capability registry, implements complete frontend/backend/domain changes in an isolated versioned branch, runs targeted and regression tests, and creates one deterministic integrated upgrade with source identity, manifest, SBOM, SHA-256, receipt and rollback instructions.

The Admin page remains the user's control surface. The runner is a bounded implementation detail, not a separate user-operated application. It cannot access live production data or secrets, approve its own output or bypass policy and tests.

### Operational agents — normal ERP experience

Operational agents participate in real Stockland work through typed, role/location-aware capabilities: Product Master, POS, Central and User Warehouse Management, Receiving/New Arrival, requisitions, transfers, stock counts, wholesale, procurement, supplier/customer, accounting, HR/payroll and management reporting.

The Agent Configuration Room manages operational profiles, triggers, approved knowledge, provider adapters and capability permissions. A profile cannot create a missing business capability; the Developer Agent must implement and test that reusable function first.

## 3. First-party execution and data

- The existing ERP PHP application and MySQL/MariaDB database remain authoritative.
- Durable background work uses the ERP-owned MySQL queue and first-party PHP CLI worker. The one-shot CLI run and request-driven fallback remain available.
- The worker uses the same installed plugin, authorization, handlers and domain services. It does not expose generic SQL or post around Stockland business authority.
- Queue jobs use atomic claims, leases, idempotency, bounded execution/memory budgets, retry/backoff, terminal-state retention and recovery.
- Process supervision is a deployment-level OS function that keeps the ERP's own worker alive; it is not another SaaS or business-system dependency.
- AI/model, document, device, POS connector and storage integrations use replaceable adapters and remain optional. Core ERP operations must continue when an adapter is unavailable.

## 4. Complete current business scope

Current ERP scope includes Product Master and variants; retail/wholesale POS; third-party Daily POS import/reconciliation; Central and User Warehouse Management; Receiving/New Arrival; requisitions, reservations, transfers, returns, damage, adjustments, physical counts and daily close; customers/suppliers/procurement; AP/AR, expenses, cash/bank, VAT, COGS, journals, GL/PLEDGER and reports; HR lifecycle, attendance, leave, compensation and Ethiopian payroll/remittance/final settlement; notifications, audit/history, documents, printing/export, SOP/knowledge and responsive PWA.

No current function may be downgraded to a mock, empty screen or provider-dependent placeholder. A workflow is described as active only after its real end-to-end tests pass.

## 5. Workload-derived environment

Measure web/API concurrency, PHP request RSS and latency, database query/lock/working-set behavior, import sizes and validation cost, POS peaks, stock movement concurrency, reporting and payroll batches, agent queue depth, worker CPU/RSS, file growth, backup size and restore time.

Benchmark the exact package using baseline, expected-peak, burst, soak, DB contention, Product Master import, POS preview/reconciliation, transfer/count, finance close, payroll, queue recovery and backup/restore tests. Publish numeric CPU/RAM/IOPS/storage/worker sizing only from those measurements plus explicit headroom. An unrelated VM catalogue or old hosting plan is not a capacity study.

## 6. Per-installation white-label identity

An authorized settings administrator can change ERP display name, company/organization name, tagline and uploaded logo. Defaults remain Stockland ERP and Stockland Ethiopia. Uploaded logos are validated raster images stored in the installation's WordPress Media Library and referenced from audited ERP settings.

This is installation-level white-labelling, not multi-tenant data isolation. Internal class names, database prefixes, API namespaces, audit keys, package provenance and product version do not change with branding.

## 7. Implementation sequence

1. Preserve exact canonical 16.2.18 source and immutable Owner reference; keep generated-source and integrated-package hashes separate.
2. Retain provider-neutral Developer Agent and operational-agent foundations, with server-side credentials, allow-listed HTTPS egress, bounded tool execution and replay-safe callbacks.
3. Complete the ERP-owned worker lifecycle, shutdown/restart/recovery, multi-worker contention and resource/queue observability tests.
4. Integrate the audited branding service into installer bootstrap, REST settings, app shell, login and PWA metadata; test allow/deny, image validation and clean-install/upgrade behavior.
5. Build workload benchmark fixtures and capacity reporting using synthetic business data, then publish measured reference environment sizing.
6. Build one integrated upgrade, verify manifest/SBOM/checksum, PHP/database matrix, fresh-install and upgrade paths, business authority invariants and rollback.
7. Keep PR and CI review open until exact-head verification passes. No merge, formal release or production install without the configured Owner release decision.

## 8. Evidence discipline

A design document, adapter interface, source-contract assertion, ZIP build or local preview is not proof of a live external connection, resident worker, production capacity or full business acceptance. Record exact commit, source hash, overlay hash, CI run, environment, test result and artifact identity. Do not invent a PASS or a numeric capacity result.
