# Stockland store-centred ERP technology and agent model

Date: 1 December 2026  
Product baseline: Stockland Ethiopia ERP 16.2.18  
Status: target operating architecture and release acceptance definition  
Implementation boundary: additive Workbench changes only; the certified 16.2.18 source installer remains immutable.

## 1. Architecture decision

Stockland is a multi-branch branded-apparel retail and wholesale business. The technology must be designed around the daily work of that business, not around an AI model, a worker framework or a cloud provider.

The ERP is the product and the system of record. Its WordPress/PHP application, MySQL/MariaDB data, domain services, permissions, transactions, approval rules, inventory records, financial ledgers and audit trail remain authoritative.

The live model provider is an intelligence adapter used by the in-ERP agent experience. It can interpret requests, retrieve approved knowledge, explain results, prepare work and invoke registered ERP capabilities. It is not the source of stock, sales, money, employee records or authority. The model never receives a database credential and does not decide whether a user is allowed to perform an operation.

A separate provider-neutral worker plane may be used in a future hosting arrangement for heavy asynchronous work. It is not the centre of this product, is not required for the shared-host installation, and must not become a second ERP or ledger.

The engineering Developer Agent is also distinct from the store's operational agents. It changes source code in an isolated development runner; operational agents help store employees use the live ERP through approved capabilities.

## 2. The business the software must support

The target company structure is one Stockland business with central management, a Central Warehouse and the four current branches:

- Central Warehouse
- Goro Branch
- Gerji Branch
- Mexico Branch
- Megenagna Branch

The ERP must be able to answer both local and company-wide questions without mixing authority. A branch user acts only within assigned branch permissions. Warehouse users act within assigned warehouse/location permissions. Central Management can see permitted consolidated views. A report may consolidate branches, but that does not silently grant an operator permission to move stock, release a sale or edit another branch's records.

The application should support the actual apparel assortment: brand, product/style, SKU, size, colour, category, gender/age group, barcode and other controlled attributes. Stock is held and counted by physical location and variant, not as one unqualified company-wide number.

## 3. Business modules and the work each owns

### 3.1 Company, identity and control foundation

This is shared by all modules: company and branch master data, warehouses and locations, user identity, Stockland roles, permission checks, role/location scope, settings, audit events, approval policy and business calendars/shifts. Each business operation must re-check authorization at the server and, where relevant, inside the transaction. A screen being hidden is not an authorization control.

### 3.2 Product Master and apparel catalogue

Product Master owns the sellable item definition: brand, style/product, SKU, variant, size, colour, category and barcode. It validates catalog imports, required fields, duplicate SKU/variant rules and mapping versions. Catalog creation or correction must not create on-hand physical stock.

The Product Master import is a separate workflow from Daily POS sales imports and Receiving/New Arrival imports.

### 3.3 Central Warehouse and branch inventory / WMS

Inventory is location-specific. The domain model must preserve stock movements and their source references, with balances derived or updated through controlled transactions. The business workflows include receiving into a location, put-away where supported, reservations, picking/dispatch where supported, replenishment, transfer requests, source dispatch, destination receipt, returns, damage, adjustments, cycle counts and physical counts.

A transfer is not merely an edit to two quantity fields: it needs a source location, destination location, item/variant, quantity, reason, initiating actor, dispatch/receipt state and audit trail. Central Warehouse visibility must not erase branch ownership. The system must make shortages, reserved quantities, in-transit stock and available stock distinguishable.

### 3.4 Retail / third-party Daily POS import

Daily POS imports sales exports from the branch's third-party POS/ERP. The required flow is:

**Upload → validate → stage → reconcile → assigned Branch Manager review → Branch Manager release → final ERP posting.**

The importer must preserve source-file identity/hash, branch and business date, mapping version, import job ID, row-level validation results, duplicate detection, tender/payment totals, sales/return totals and reconciliation differences. Preview and staging are not posting. Upload by a Branch Manager is not itself approval.

The assigned Branch Manager is the final and sole business release approver. There is no additional Owner or Management approval after that release. The ERP verifies the genuine release record, then performs the final posting through its existing transactional and audit services. Repeated requests or retries must not duplicate a sale, stock effect or ledger posting.

### 3.5 Receiving and New Arrivals

Receiving owns physical arrivals and stock acceptance. The flow must preserve the supplier/PO or other approved source, packing/document references, expected versus received quantities, item/variant validation, discrepancies, damaged/rejected quantities, receiving actor and destination warehouse. Accepted quantity creates the appropriate inventory transaction only after the existing receiving authority and acceptance conditions are met.

Receiving is not Product Master catalog import and is not Daily POS sales import.

### 3.6 Wholesale and reseller operations

Wholesale supports bulk customer/reseller enquiries, quotations, availability, reservations/allocations, order status, dispatch and receivables. Availability must read authorized location stock and reservations. A wholesale allocation must not consume stock twice or bypass the warehouse movement and finance controls.

### 3.7 Procurement and suppliers

Procurement supports supplier records, purchase planning/orders, expected arrivals, purchase status, discrepancy follow-up and supplier performance. Procurement intent and a purchase order are not the same as physically received stock.

### 3.8 Finance and accounting

Finance owns source-linked receivables, payables, cash/payment records, journals, reconciliation and general-ledger balances. Posted ERP transactions are the source of financial truth. An agent may explain or prepare a reconciliation, but it must not fabricate balances or bypass the existing posting, maker/checker, payout or audit authority.

### 3.9 HR and payroll

HR and payroll remain separately permissioned and protected. Employee and payroll data must not be placed in unrestricted model prompts, conversation memory or vector indexes. Existing statutory rule activation, payroll approval/ratification, private-vault and maker/checker requirements remain product controls. No HR schema or payroll authority is activated merely because an agent profile is configured.

### 3.10 Central Management and Management Intelligence

Management Intelligence consolidates permitted information from the authoritative ERP modules: sales, inventory, branch performance, wholesale, finance and operational exceptions. It must show source period, branch scope, data freshness and the ability to drill back to authorized source records. It is a decision workspace, not a second POS posting screen or a replacement ledger.

## 4. Product technology architecture

The intended in-product path is:

1. **Store user interface:** responsive Stockland ERP pages for Central Management, branch staff, warehouse staff and specialist workspaces.
2. **Existing ERP domain modules:** the PHP business logic for Product Master, POS, WMS, Receiving, Wholesale, Procurement, Finance, HR/Payroll and Management.
3. **Shared capability gateway:** typed, versioned, allow-listed actions that call existing domain services. The gateway validates input/output, checks the live Stockland actor and permissions, applies branch/location scope, enforces action tier and records correlation/audit information.
4. **Data and transaction layer:** the existing WordPress/MySQL or MariaDB system of record, including business records, stock movements, journals, approvals, audit and configuration.
5. **Integration adapters:** third-party POS file/API adapters and supported physical-device interfaces. They translate external formats into the ERP's controlled contracts; they do not own ERP business truth.
6. **AI/model-provider adapter:** an owner-configured, replaceable server-side API adapter used by in-ERP operational agents. Credentials are stored as server-side secrets/configuration, never in browser JavaScript, source control, task prompts or business data.
7. **Optional asynchronous execution adapter:** only for work that cannot fit into bounded PHP requests. It must call authenticated ERP APIs and cannot connect directly to the ERP database. It is not required for the shared-host target.

The platform remains WordPress/PHP and MySQL/MariaDB. Do not replace it with a new framework or database as part of this work. Keep the certified 16.2.18 installer immutable and produce reviewed additive upgrades.

## 5. Operational agents inside the store

Operational agents are role-aware ERP assistants for store work. They are not administrators and are not the software development team. They use the same approved capability gateway and business services as the user interface.

The current integration has five registered role-filtered A0/A1 profiles:

1. General assistant
2. Product Catalog assistant
3. Inventory and Warehouse assistant
4. Retail and Daily POS assistant
5. Management Intelligence assistant

Their present source/configuration does not prove full operational completion or a live model connection. Current registered capability coverage is partial and bounded to existing read, explanation, preview or non-posting draft operations. Do not present profile presence or a configuration screen as proof of an operational agent.

The complete business-agent coverage to build and validate should map to these real work areas: product/catalog, warehouse/inventory, retail/POS import and reconciliation, receiving, wholesale/reseller operations, procurement, finance/reconciliation, HR/payroll under its existing restrictions, and central management. These are target capability areas, not a claim that nine fully functioning production agents already exist. They may be implemented as separately scoped agents or specialist modes where that gives clearer permissions and maintenance.

Every agent profile must have:
- a stable ID and versioned configuration;
- an explicit purpose, allowed capabilities and action tier;
- live role, company and branch/warehouse scope checks;
- typed input and output schemas;
- server-side model-provider selection and credential handling;
- bounded context, timeout, retry and token/cost limits;
- a traceable task/request ID and audit correlation;
- a clear denied, needs-human-action, success and failure state;
- a kill switch and provider-outage behaviour.

An agent can search, validate, compare, explain, prepare a draft or preview, and guide the employee through an authorized workflow. It must not grant itself permissions, impersonate an approver, approve its own work, alter the audit chain, perform generic SQL/CRUD, or bypass the existing business release and posting services. Daily POS remains Branch Manager released. Agents cannot turn a preview into a posting.

## 6. The ERP Developer Agent and the real software team

The Developer Agent supports the software engineering group; it is not one of the store's business agents. It receives an approved feature request or specification, inspects the existing ERP source, works on an isolated branch/workspace, changes bounded source files, writes tests, runs the fixed QA pipeline, and opens a pull request. It has no production database, store login, live payroll data or direct posting authority. It cannot merge or deploy its own changes.

A real ERP product team would include these responsibilities, even when one person performs more than one role:

| Team responsibility | Stockland work owned |
|---|---|
| Product owner / retail operations lead | Business priorities, workflow ownership, branch and warehouse acceptance |
| ERP business analyst | Maps current procedures, roles, exceptions, reports and third-party POS formats |
| Solution/domain architect | Module boundaries, master data, transaction ownership, integrations and shared capability contracts |
| PHP/WordPress backend engineers | Domain services, server-side validation, permission checks, transactions, migrations and APIs |
| Frontend/PWA engineer | Store, branch, warehouse and management interfaces; responsive and accessible user experience |
| Data/integration engineer | POS import mappings, file/API intake, reconciliation, idempotency, data quality and migration |
| Inventory/warehouse process specialist | Location model, movement controls, reservations, receiving, transfers and physical count workflows |
| Finance/HR domain specialists | Accounting traceability and protected payroll/HR lifecycle correctness |
| AI/agent engineer | Provider adapter, agent orchestration, capability schemas, prompt/data boundaries, monitoring and fallback |
| QA automation engineer | Business scenario tests, branch isolation, concurrency, import/release tests, PHP/database matrix and regression |
| Security/privacy engineer | Authentication, least privilege, secret handling, personal-data controls, audit, threat modelling and testing |
| Device/integration QA | Real barcode/QR, camera, printer, cash-drawer and other approved POS device acceptance |
| Release/operations engineer | Reproducible package, manifest, SBOM, checksums, upgrade/rollback, backup/restore and support runbooks |

The roles should work from one backlog, one module architecture, shared interface contracts and repeatable test fixtures. Agent definitions do not replace engineering ownership, peer review or business acceptance.

## 7. Third-party and physical device integration

A supported device must have a documented interface and a test result against the actual device, not only a bundled JavaScript library or a mocked browser event.

The device acceptance matrix should identify the actual make/model, firmware, connection method, browser/OS, branch location, test date and result for every approved device type. Depending on Stockland's selected equipment this may include barcode scanners, QR/camera input, label/receipt printers, cash drawers and POS payment peripherals. Do not claim support for a device class that has not been tested on the actual equipment.

For each accepted device, test pairing/connection, normal operation, malformed or repeated input, disconnect/reconnect, permission denial, browser/device compatibility and the relevant store workflow. A barcode scan must select the correct SKU/variant; a printed receipt/label must match the ERP record; a peripheral failure must not create duplicate sales or inventory movements.

Third-party POS integration also needs a real sample export or approved API contract, mapping review, sandbox/device test and a full branch import-to-release scenario. Synthetic fixtures remain useful but do not prove real-device or external-system acceptance.

## 8. Shared-host and provider boundaries

The deployable ERP must remain usable on the intended shared-host PHP/MySQL environment. The existing native PHP automation is bounded and request-driven; it does not run a resident agent, autonomous cron daemon or long-running model request on the ERP host. A quiet site may delay request-triggered housekeeping, so it must not be described as a guaranteed clock-time scheduler.

The model API call is made server-side through the configured provider adapter with strict timeout, payload minimisation, permission filtering and failure handling. Normal ERP accounting, stock and approval controls must continue to work when the model provider is unavailable.

Oracle, Cloudflare Workers/D1, n8n, Docker, a dedicated VM, an external queue and a separate worker supervisor are optional future adapters or reference examples. None is a mandatory runtime dependency for the store or a second system of record.

## 9. Final release acceptance — three separate proofs

A deterministic package, green source tests or a populated agent configuration is not the final operational release. The release evidence must separately establish all three end-state conditions below; one must not be substituted for another.

### R1 — Live model-provider activation

Required proof:
- an approved provider is selected and configured through the server-side provider adapter;
- credentials are stored outside source control and browser code;
- the deployed ERP successfully performs a real authenticated model request;
- structured response validation, timeout, rate/cost limits, error handling and provider-outage behaviour are tested;
- the provider call uses synthetic or approved non-sensitive test context and respects the signed-in ERP actor's permissions;
- the activation result, provider/model/version (without secrets), configuration version and exact test evidence are recorded.

Current status: **NOT ACCEPTED**. The source contains provider/configuration contracts, but no live provider activation is established by the integrated build.

### R2 — Complete operational-agent functionality

Required proof:
- every in-scope business specialist has a defined job, role/location scope, capability allow-list and action tier;
- complete end-to-end scenarios work through the live ERP domain services, not just mock responses or read-only profiles;
- inputs, outputs, audit correlation, failure/retry behaviour and human hand-off are tested;
- each permission boundary is tested for allow and deny across Central Management, Central Warehouse and all four branches;
- Daily POS cannot be released or posted by an agent; only the assigned Branch Manager's verified release unlocks final posting;
- Product Master and Receiving remain distinct; stock, finance and payroll controls remain intact.

Current status: **PARTIAL / NOT ACCEPTED**. Five role-filtered profiles and seven typed capability contracts are present, but the full operational specialist workflows and live-provider execution are not yet evidenced.

### R3 — Successful real-device acceptance

Required proof:
- the actual approved physical devices and third-party POS environment are identified by model/version;
- tests are run on the actual branch device/browser/network combination;
- scanning, camera/QR, printing, payment-peripheral or other supported operations complete the intended ERP workflow;
- disconnection, retries, duplicate inputs and recovery do not create duplicate business transactions;
- signed/dated acceptance results and supporting logs are linked to the release evidence.

Current status: **NOT ACCEPTED**. Bundled device assets and CI build checks are not real-device acceptance.

The overall release must be labelled according to the weakest applicable gate. Until R1, R2 and R3 have their actual evidence, the accurate description is **integrated upgrade build verified; final operational release not accepted**. Production installation or activation remains a separate controlled operation.

## 10. Current integrated build evidence pointer

The integrated package evidence is recorded in `docs/engineering/PR_RECONCILIATION_LEDGER_2026-12-01.md`. That ledger identifies both the GitHub Actions artifact wrapper (artifact ID and archive digest) and the installable inner upgrade ZIP (its own SHA-256). The immutable source installer identity is recorded separately. These are different artifacts and their hashes must not be interchanged.

This document describes the store-centred target and acceptance tests. It does not claim that live provider activation, full operational-agent functionality, successful real-device acceptance or production deployment has occurred.
