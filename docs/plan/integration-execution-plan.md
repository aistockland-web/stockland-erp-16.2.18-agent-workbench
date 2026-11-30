# Delivery Plan — Complete Stockland Agent-Native ERP Upgrade

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Integration base:** `work/agent-native-integration`  
**Output:** one integrated Stockland ERP 16.2.18 upgrade package.

This is a completion plan for the agreed full scope, not a four-hour demo or a proposal to defer business functions. Work may be delivered in verified slices, but the release target remains the complete current ERP and the two agent planes.

## 0. Verify and protect the source
Recompute the exact ZIP SHA-256 and verify the expected plugin entry, version, REST namespace, routes and source tree. Keep the uploaded production package immutable. Extract into a disposable build folder. Stop on any hash mismatch.

## 1. Establish the full ERP acceptance baseline
Map every current business workflow to its real source screen, route, domain service, permission, data table, audit/ledger effect and regression test. Include:
- Product Master, SKU/variant/barcode and catalog imports;
- retail POS, Daily POS upload/reconciliation/release/posting, refunds/returns;
- Central Warehouse and User Warehouse Management, receiving, requisitions, reservations, transfers, branch receipt/variance, returns, damage, adjustments, physical counts and daily close;
- wholesale, customer/supplier, procurement and purchase orders;
- AP/AR, expenses, cash/bank, VAT, COGS, journals, GL/PLEDGER, reconciliation and reports;
- employee/HR lifecycle, attendance/time, leave, compensation, Ethiopian payroll, remittance and final settlement;
- reports, notifications, audit/history, SOP/knowledge, document processing, printing/export and responsive PWA.

The supplied Ethiopian payroll/legal evidence is the project source. Map it into rules, effective dates and test fixtures; do not invent statutory values or ask again for evidence already supplied.

## 2. Build the Developer Agent in Stockland Admin
Implement the authorized Admin page and server routes. The page accepts natural-language requests plus API/OpenAPI/JSON/JSON Schema and sample documents. Add durable job state, request/source lineage, progress, logs and results. The agent must inspect the current ERP, create a versioned work branch, implement complete changes and run named tests in an isolated runner. It may not use production data or secrets.

## 3. Build one integrated development and upgrade pipeline
- repository branch/patch/diff operations use short-lived scoped credentials;
- run dependency/license, PHP 8.3/8.4, JavaScript, JSON Schema, CSS and security checks;
- run unit and domain integration tests;
- install the integrated overlay into disposable WordPress + MariaDB and MySQL;
- run role/location, transaction, duplicate/concurrency, rollback and full regression suites;
- generate one integrated ZIP, manifest, source/build identity, SHA-256, SBOM/dependency notices, provenance and rollback reference;
- stage and verify upgrades against an existing synthetic ERP database and fresh installation;
- expose the verified upgrade and release policy in Stockland Admin.

No successful syntax check substitutes for business-workflow acceptance. A failed gate blocks the release; the Developer Agent can repair and rerun without repeating the user's request.

## 4. Build the Agent Configuration Room
Deliver the form-based agent builder plus validated versioned JSON/JSON Schema import/export. It must configure specialist purpose, role/location scope, triggers, provider, capabilities, schemas, knowledge, handoffs, authority, limits, evaluations, publication and rollback. Capability discovery is dynamic and rechecks authorization at execution.

## 5. Complete the operational agents and workflows
Implement the reusable capabilities and role-aware specialists for Product Master, retail/POS, Warehouse/WMS, Receiving, wholesale, procurement, finance, HR/payroll and Management Intelligence. Use durable task state, live ERP events, document intake, source-linked retrieval, idempotency, retry/recovery, trace/cost/latency and provider fallback. All current workflows above remain in scope; no current feature may be left as a user-visible draft.

Daily POS must preserve Branch Manager as final and sole release authority. Product Master and Receiving imports stay independent. Finance, warehouse, procurement and HR/payroll use existing approval/ledger services.

## 6. Current technology baseline
Use structured tool calling and strict JSON Schemas, supervisor/specialist routing, task/event orchestration, durable state, retrieval, XLSX/CSV/PDF document extraction with source-row/page lineage, provider adapters, approved MCP/API connections, voice/image/camera/barcode/QR/device interfaces where they work in the actual target browser/hardware, evaluation, audit traces, outage behavior and rollback.

A technology integration is active only when its endpoint/auth/device contract works and its positive, negative and outage tests pass. Do not create fake connected-provider badges or hardware placeholders.

## 7. Future business modules
A request to add manufacturing or another business line goes through the same Admin Developer Agent. The module must be complete across schema, services, screens, permissions, inventory/finance, events, reports, imports, tests and upgrade/rollback. It is implemented in the same plugin and does not create a second ERP.

## 8. Release and handover
Package only after all required tests pass. Show the owner the exact artifact, hash, source commit, workflow run, module coverage, test results, migration/backup plan and rollback target. Apply within the configured policy. Verify health and the affected workflows after upgrade.

No PR, artifact, syntax check or architecture note is described as a fully operational ERP unless the complete acceptance evidence supports that statement.
