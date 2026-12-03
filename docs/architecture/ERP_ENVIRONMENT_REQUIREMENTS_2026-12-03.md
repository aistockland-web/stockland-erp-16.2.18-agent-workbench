# Stockland ERP 16.2.18 — Product-owned environment and capacity requirements

**Decision date:** 3 December 2026  
**Product version:** 16.2.18  
**Status:** Owner architecture direction for implementation and measured deployment sizing  
**System identity:** one Stockland ERP product, one authoritative ERP database, one integrated WordPress/PHP application

## 1. Governing decision

The ERP defines the environment it requires. A hosting company's free tier, paid tier, VM catalogue, application platform or sample deployment must never define the ERP's feature set, import ceiling, worker concurrency, memory ceiling, scheduling behavior or data-retention policy.

The ERP is not designed around a named hosting provider, VM size, external ERP, workflow SaaS, cloud scheduler, queue vendor, AI vendor or external database. The environment is provisioned to satisfy the product's measured workload and service-level objectives. Any compatible infrastructure may host it, but no infrastructure vendor is part of the business logic or installer identity.

The historical environment examples and their capacity assumptions are retired. The product has no `full`, `standard` or `compact` operating mode. It has one complete ERP capability set. Safe request, file-format, parser, transaction and worker budgets are determined by the operation being executed and the measurable resources available to that execution; they are not a disguised hosting tier.

## 2. Product capabilities that determine the environment

The deployment must be designed and load-tested against the actual 16.2.18 functional surface, not an unrelated application template.

| Workload family | Environment demand to measure |
|---|---|
| ERP browser, authentication and REST | Concurrent sessions, login bursts, API request rate, page payloads, p95/p99 response time, PHP-FPM worker memory and CPU |
| Product Master and catalog | SKU count, variants, brands, images, workbook size, validation CPU/memory, row throughput, duplicate matching and concurrent imports |
| Retail POS and external POS imports | Simultaneous tills/branches, transaction writes, upload frequency, preview/reconciliation cost, idempotency and final release latency |
| Central Warehouse and User Warehouse Management | Stock-ledger read/write rate, location scope, reservations, stock movement, transfer concurrency and physical-count reconciliation |
| Receiving/New Arrival, procurement and wholesale | Purchase-order lifecycle, supplier documents, receipts, stock posting, costing and approval concurrency |
| Accounting, AP/AR, GL and reports | Ledger write serialization, period close, report query cost, export generation, reconciliation and audit retention |
| HR and payroll | Employee/document counts, payroll calculation batches, effective-dated rule processing, private-vault storage and strict authorization/audit |
| Management Intelligence | Concurrent aggregate reports, dashboard query cost, date-range scans and cached non-authoritative summaries |
| Agent and automation runtime | Queue depth, task classes, model/connector latency, tool rounds, worker memory, per-domain concurrency and retry/recovery pressure |
| Documents and media | Uploaded file volume, MIME/size distribution, image processing, private-vault storage, backup growth and retention/deletion load |
| Security, audit and recovery | Audit write throughput, authentication abuse, log volume, database backup size, restore time and disaster-recovery objectives |

A capability is not omitted or silently downgraded because a particular host cannot run it. If an installation has inadequate resources, the installation report identifies the measured shortfall and the required environment change; it does not switch the ERP to a reduced business edition.

## 3. Canonical environment components

A production environment is composed from these product requirements. Components may be colocated or separated as workload measurements justify.

1. **Application/web layer:** supported WordPress and PHP runtime, web server/reverse proxy, TLS, PHP-FPM or equivalent request workers, secure session handling and static asset delivery.
2. **Authoritative database layer:** the supported MySQL/MariaDB engine and version matrix. This remains the single source of truth for users, roles, stock, sales, business transactions, ledgers, settings, audit and durable job state. No external database becomes a competing ERP ledger.
3. **First-party background execution:** the ERP's own PHP CLI worker and queue processor, running the same installed product code and using the ERP's permission-aware domain services. It is supervised by the operating system/process manager in the customer's environment. A worker may share the application/database machine initially and move to additional customer-owned compute when measured workload requires it. No browser tab, external scheduler SaaS or vendor-specific worker is required.
4. **File and document storage:** local durable storage or a compatible object/file adapter selected by the installation. Private HR vault data remains access-controlled and separate from public branding/media. Storage adapters must be replaceable without changing business services.
5. **Backup and recovery:** automated database and file backups to a separate failure domain, encrypted in transit and at rest, with immutable/offline retention as required by the owner's recovery policy. Backups are not a second live database.
6. **Operations and security:** structured logs, metrics, tracing, health checks, resource alerts, TLS certificates, secrets management, patching, access control and incident/recovery runbooks. These are capabilities of the ERP environment, not dependencies on a named monitoring company.

The first-party worker is an ERP runtime component, not another ERP and not a business-system replacement. It cannot connect around Stockland authorization or update tables as an ungoverned generic SQL client.

## 3.1 Private document encryption and storage

The private Agent document library requires a dedicated stable server-side key named `STOCKLAND_AGENT_DOCUMENT_KEY`. Configure it as an environment variable or a constant in the installation's protected `wp-config.php`. It must contain at least 32 bytes of high-entropy random material. Generate a value on the server with:

```bash
php -r 'echo bin2hex(random_bytes(32)), PHP_EOL;'
```

The key is independent of WordPress authentication salts. Login-salt rotation must not make existing documents unreadable. Keep the key out of the repository, installer ZIP, browser, ERP database and logs; store a protected recovery backup separately. Do not rotate or replace it while documents exist unless a reviewed migration decrypts and re-encrypts every original and indexed chunk. CI uses a newly generated synthetic key per disposable test run and never uses a production secret.

Original documents are AES-256-GCM encrypted and stored outside both the WordPress installation and web document root. Extracted keyword-search chunks are independently AES-256-GCM encrypted before they are persisted in MySQL. The PHP runtime requires write access to the private storage directory; the directory can be configured through the server-side `STOCKLAND_AGENT_DOCUMENT_DIR` environment variable or constant and must resolve outside both roots. The library fails closed if the storage directory or encryption key is unsafe or unavailable.

PDF text extraction may use local Poppler tools; image-only PDF and image OCR additionally require local Tesseract. These are optional host capabilities: without them, affected documents must remain visibly marked `NEEDS_OCR` or failed rather than being reported as indexed. Keyword retrieval does not imply vector search, embeddings or RAG.

## 4. Capacity is calculated from measured work

Do not publish guessed CPU, RAM, database, storage, import or concurrency limits as if they were product requirements. Numeric capacity is set by a reproducible benchmark of the exact package, supported PHP/database versions and an agreed workload envelope.

### 4.1 Application compute

Measure PHP-FPM or equivalent worker RSS at p50/p95/p99 for each major workflow class. The concurrently provisioned request-worker count is sized from the expected simultaneous requests and measured request duration, with explicit operating-system, web-server, database-client and safety headroom.

### 4.2 Database compute and storage

Measure the hot working set, buffer/cache hit rate, query plans, lock waits, transaction duration, index growth, redo/binlog volume and write amplification under POS/stock/finance/payroll concurrency. Allocate database RAM for that working set plus engine overhead; do not base it on a host-provider preset.

Provision database storage from the measured current database and growth rate, then include indexes, temporary space, transaction logs, maintenance headroom and backup/restore copies. A business-data database remains MySQL/MariaDB; moving to a second database product is not a capacity optimization.

### 4.3 Worker compute

For each job class, measure peak and p95 CPU, RSS, I/O, execution time and retry behavior. Determine safe parallelism from the worker host's remaining CPU and memory after application/database reservations. Scale worker processes horizontally when the queue latency objective requires it. Heavy document processing and model calls are isolated from latency-sensitive POS and ERP requests.

An idle queue does not consume unlimited CPU. A busy queue scales within the environment budget and yields/retries safely where the business operation permits. The worker must expose queue depth, oldest-job age, active jobs, retries, dead-letter counts and resource consumption.

### 4.4 Storage, media and backups

Estimate live database growth, product/media storage, private documents, logs and audit retention independently. Backup capacity is calculated from data volume, change rate, retention and restore testing. Public brand logos are ordinary local media attachments; private HR/payroll records never become public media.

### 4.5 Capacity formula and benchmark evidence

For each service, use:
- measured p95/p99 resource consumption per request/job;
- expected concurrent workload at peak trading and period-close windows;
- explicit reserved capacity for OS, database, PHP and recovery operations;
- observed headroom during a sustained test;
- growth and failure-recovery margins.

The acceptance evidence must include a repeatable baseline, expected-peak test, burst test, soak test, database contention test, large Product Master import, POS preview/reconciliation test, stock-transfer/count workload, month-end financial reports, payroll calculation batch, agent queue recovery and backup/restore. Record exact application/source hashes and the test environment definition.

**Current evidence boundary:** this repository has not supplied a complete customer workload envelope or a measured end-to-end load benchmark for the production 16.2.18 system. Therefore no numeric server specification is claimed as a proven final capacity. The first-party PHP CLI worker and operational runbook are now implemented in the reviewed workbench branch. Exact-head CI must verify the worker lifecycle and integrated package before it is described as production-ready. A repeatable capacity benchmark harness and measured production workload envelope are still required before publishing a numeric reference deployment.

## 5. Operational safety is not a hosting profile

Keep business and security invariants:
- the assigned Branch Manager is the final and sole Daily POS release authority;
- Daily POS, Product Master and Receiving/New Arrival remain separate workflows;
- all writes use existing Stockland services, transactions, validation, idempotency, locks and audit;
- agents cannot authorize themselves or bypass maker/checker;
- private HR/payroll and financial data remain protected by current identity and role/location rules;
- uploads are validated by type/content and current platform capabilities;
- queue retries and worker concurrency cannot duplicate stock or ledger effects.

These protections must remain in force at every capacity level. A performance benchmark may tune execution budgets but must never relax business authority, security or data integrity.

## 6. Provider and vendor independence

The deployable ERP core contains no provider-specific hosting setup, cloud resource identifiers, queue/database services, scheduler subscriptions, workflow products, API credentials or external infrastructure names.

An external connector or model provider may be configured as an optional adapter for a specific feature. The adapter is replaceable, revocable and not a prerequisite for core sales, stock, warehouse, finance, payroll or reporting. The ERP continues to work when the network or a selected adapter is unavailable.

Deployment automation describes the capabilities and versions required by the product. A customer may run it on infrastructure of their choice. Provider-specific provisioning belongs in a separate customer-owned infrastructure repository, never in the ERP business plugin.

## 7. White-label identity is installation-scoped

Each ERP installation has editable presentation identity:
- ERP display name (default: **Stockland ERP**);
- company/organization display name (default: **Stockland Ethiopia**);
- optional company tagline;
- uploaded local logo stored in the WordPress media library, with attachment identity recorded in audited ERP settings.

The initial Stockland names are examples/default values, not immutable product labels. The settings are local to that installation. Changing its logo or company name does not rename internal PHP classes, REST namespaces, database table prefixes, installer provenance, audit keys or product version.

This is per-installation white-labelling. It does not create multiple isolated companies inside one database. True multi-tenant SaaS data isolation would require a separate architecture and cannot be implied by a logo/name setting.

## 8. Release and verification requirements

Every integrated upgrade must:
- start from the exact immutable canonical 16.2.18 source artifact and record its full SHA-256 and source commit;
- apply a deterministic additive overlay;
- include the branding settings, media-upload permission and audit tests;
- include the first-party worker and queue lifecycle tests;
- pass PHP 8.3/8.4 and MySQL/MariaDB install/upgrade tests;
- include a manifest, SBOM, checksums, build receipt and tested rollback instructions;
- prove that there are no provider-specific deployment dependencies in the plugin package;
- verify fresh installation and existing installation upgrade using synthetic data;
- retain the product version 16.2.18 unless the Owner authorizes a separate product-version decision.

No development branch or QA environment connects to or modifies live production data.

## 3.2 Wholesale variant identity schema migration

The immutable 16.2.18 installer schema predates the wholesale REST controller's `variant_id` insert field. The integrated upgrade therefore adds a non-destructive, idempotent migration for `stock_wholesale_sales`: add nullable `variant_id BIGINT UNSIGNED` after `sku`, add its index, and backfill historical sale rows by matching SKU to `stock_products`. No wholesale transactions or financial records are deleted or rewritten.

The migration is invoked at the beginning of `stockland_init_plugin()`, before the operational REST routes are registered. It records its schema marker only after all required changes succeed. If an ALTER or backfill fails, the failure is logged and operational route bootstrap stops; the system must not accept wholesale sales against a mismatched schema. The build verifies the migration code and bootstrap hook inside the generated installer, and the wholesale E2E verifies a real fractional-quantity sale, the stock-ledger movement and balanced PLEDGER/GL entries.

