# Stockland ERP — Technology Advancement and Full-Operation Baseline

## 1. Principle
Make the existing Stockland ERP capable of adopting current technology and future capabilities without replacing its core. The current ERP scope is delivered as working, end-to-end processes now. Future unknown business lines and connectors are added by the in-product Developer Agent as complete modules, not left as placeholder menus.

The workbench adapts useful architecture patterns from the supplied blueprint but preserves Stockland's PHP/WordPress/MySQL platform and real retail/wholesale business.

## 2. Two live agent planes
### Admin Developer Agent
A persistent software-development agent within Stockland Admin. It receives natural-language requests, APIs, OpenAPI, JSON/JSON Schema and sample documents; inspects the current source; develops full frontend/backend/domain changes; tests in an isolated runner; builds one integrated upgrade; and applies it under the Admin release policy. It is not a separate user-managed Codex workspace.

### Operational specialist agents
Agents in the normal ERP experience handle current business operations: Product Master, retail/POS, WMS, Receiving, wholesale, procurement, accounting, HR/payroll, Management Intelligence and future configured roles. They coordinate through typed capabilities and events. They do not receive repository editing tools.

The Agent Configuration Room lets Admin configure these operational agents with forms and versioned, validated JSON. If a capability is missing, the Developer Agent implements it once and registers it for reuse.

## 3. Current technology that belongs in the product
- Provider-neutral model gateway with server-held provider credentials, structured tool/function calling, strict JSON Schema validation and normalized errors.
- Supervisor/specialist routing, bounded handoffs, task continuity and role-aware context.
- In the current InfinityFree deployment, bounded schedules and business triggers run in server-side PHP during legitimate ERP/WordPress requests. The 15-minute due check is not an autonomous daemon: it runs late on quiet sites until another real request arrives. The PHP runtime uses internal events after committed ERP actions; no browser timer or external scheduler is required.
- Retrieval over approved SOPs, manuals, product/business knowledge and historical exceptions, with user/branch scope filters and source references.
- Document intelligence for the distinct Product Master, Daily POS, Receiving/New Arrival, supplier/accounting and SOP purposes remains separately gated. Gmail/n8n, file download, OCR and external document intake are not enabled by the InfinityFree installer.
- Multimodal inputs for actual ERP work: image/file understanding, camera capture, QR/barcode scan/generation, print/export and voice where target devices and HTTPS support it.
- Observability: trace/task IDs, model/provider/version, capability/tool calls, specialist handoffs, authorization decisions, approval references, outcome, latency, token/cost and error class.
- Evaluation suites for accuracy, extraction, security, tool routing, task recovery and business-specific golden cases.
- Connector registry for reviewed REST/OpenAPI, MCP-compatible endpoints, approved storage/messaging/supplier/POS services and device adapters.
- Versioned extension manifests, dependency/license checks, signed build provenance, checksums, safe migrations, backup, health checks and rollback.

## 4. Full current Stockland business scope
All existing current processes are part of the present delivery target and must be operational end to end: Product Master and SKU variants; sales and retail POS; third-party Daily POS import/reconciliation; Central and User Warehouse Management; receiving/new arrivals; requisitions/reservations/transfers/receipts/returns/damage/adjustments/counts/daily close; wholesale; customers/suppliers/procurement; AP/AR/expenses/cash/bank/VAT/COGS/journals/GL/PLEDGER; complete HR lifecycle, attendance/time, leave, compensation and Ethiopian payroll/remittance/final settlement; reporting, notifications, audit/history, SOP/knowledge, imports, printing/export and responsive PWA.

A current business function cannot be downgraded to a mock, draft or future adapter. Missing implementation is work to complete. A workflow is not called active until its real tests pass.

## 5. Devices and channels
The present device kit includes camera access, barcode detection/fallback, manual/keyboard scanner entry, exact Product Master identity lookup, Code 128/QR label generation and browser print. Interactive mobile/browser/device acceptance is still required before claiming hardware operation.

Voice, RFID, payment terminals, cash drawers, scales, attendance devices, industrial readers and other peripheral protocols must be exposed through the common adapter system. Activate them when their actual supported hardware/API contract and tests exist; do not display disconnected devices as active. This does not defer any current ERP business process.

## 6. Future business expansion
When requested, the Developer Agent extends the existing ERP to support manufacturing or another business line with complete domain screens, schemas, services, permissions, master data, integrations, reporting, migrations, tests, upgrade and rollback. Manufacturing is not silently assumed to be a current Stockland operation, but the platform must be capable of implementing it without a replacement ERP.

## 7. Platform baseline
- Existing WordPress/PHP 8.3/8.4 plugin and Stockland REST/domain services.
- Existing MySQL 8/MariaDB database and current stock/financial ledgers.
- Existing standalone JavaScript/PWA shell; no Angular migration.
- Strict JSON Schemas and provider/device/connector adapters.
- Isolated remote build/test runner; user-facing Developer Agent stays inside Stockland Admin.
- Keep normal ERP operation available when model, provider, device, runner or internet is unavailable.

## 8. InfinityFree server-automation boundary

The current installable target uses `Stockland_Server_Automation` inside the existing plugin. It runs only on a real PHP request, performs a due check every 15 minutes, takes a short atomic option lock, measures PHP memory and skips housekeeping when peak usage is at or above 82% of a finite `memory_limit`. The PHP importer emits internal server-side events after commit for Daily POS staging/release and Product Master staging/commit. The events carry metadata only and do not approve or post a transaction. Daily POS/Product Master chunk limits remain 50/100 rows. There is no WP-Cron loopback, external cron, Oracle VM, Docker, n8n, Cloudflare Worker/D1 or browser scheduler in the installed product.

The 510 MB host-memory figure remains an Owner-provided design constraint, not a benchmark measured by this branch. No host memory or execution-time limits are increased. A real idle-time cron daemon, unattended backup loop and Gmail polling are not available in the chosen free hosting model; do not claim those behaviors.

## 9. Evidence and status
The branch contains an initial gateway/provider/panel/device implementation. The handover marks interactive provider, role, mobile/device and workflow tests as NOT RUN or pending. Those items must be executed and repaired; source presence and a CI syntax check do not constitute full operation. Do not mark a capability active without exact evidence.
