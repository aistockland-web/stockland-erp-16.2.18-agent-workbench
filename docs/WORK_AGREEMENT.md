# Work Agreement — Stockland ERP Agent Workbench

**Repository:** aistockland-web/stockland-erp-16.2.18-agent-workbench  
**Product:** the existing Stockland Ethiopia ERP 16.2.18, evolved as one integrated WordPress/PHP application and one authoritative MySQL/MariaDB database.

## 1. Objective

Deliver the complete current ERP with two connected agent planes:
- **ERP Developer Agent:** a continuing capability inside Stockland Admin that inspects, implements, tests, packages and prepares authorized upgrades to this ERP.
- **Operational agents:** role/location-aware specialists inside the business ERP that call existing Stockland capabilities and domain services.

The code runner is an implementation detail behind the Admin experience. The Owner should not need to copy code or operate a developer terminal to request a normal ERP change.

## 2. Product-owned environment

The ERP defines the environment it requires from its own workloads. Do not inherit resource limits, import caps, scheduler intervals or feature restrictions from a hosting offer, VM catalogue, external ERP, workflow service or another provider's app.

The environment consists of the current application/runtime, the single authoritative database, the ERP's first-party PHP CLI worker, persistent file/document storage, backups, telemetry and recovery. These components may be colocated or scaled separately based on measurements. A process supervisor is an OS-level deployment mechanism for the ERP's own worker, not a second business system.

Publish numeric server sizing only after the exact package has been load-tested against concurrent sessions, POS peaks, large catalog imports, warehouse movements, financial close, payroll batches, documents, agent queue recovery and backup/restore.

## 3. Current ERP scope

The active implementation scope includes Product Master/SKU variants; retail and wholesale POS; separate Daily POS, Product Master and Receiving/New Arrival imports; Central and User Warehouse Management; requisitions, reservations, transfers, receipts, returns, damage, adjustments, physical counts and daily close; customers/suppliers/procurement; AP/AR, expenses, cash/bank, VAT, COGS, journals, GL/PLEDGER and reports; HR lifecycle, attendance/time, leave, compensation and Ethiopian payroll/remittance/final settlement; notifications, audit/history, documents, printing/export, SOP/knowledge and responsive PWA.

No current process may remain a placeholder or be called live before its exact workflow tests pass.

## 4. Branding and company identity

Each installation uses Stockland ERP and Stockland Ethiopia as initial defaults. Authorized settings administrators can replace the ERP display name, company/organization name, tagline and logo. Logos are verified raster files saved in that installation's Media Library; the attachment reference is stored through the existing audited settings service.

This is white-labelling of one installation, not multi-tenant isolation. Branding cannot change internal application namespaces, database prefixes, audit identifiers, package provenance or product version.

## 5. Developer Agent execution

- The Admin page is the user-facing control surface; an isolated, short-lived runner performs source editing and builds.
- Use repository-scoped/time-limited credentials; no live production database, business data or production secrets in the runner.
- The runner edits approved source paths, executes the fixed tests, builds one upgrade package and records source/overlay/package identity, checksum, SBOM, receipt and rollback.
- Routine repair/test/re-run work proceeds from the original request without repeated Owner sign-offs. Sensitive production changes retain the existing authorized release boundary and recovery controls.
- A model-generated patch is untrusted until independently tested; the agent cannot remove its own guardrails or approve its own work.

## 6. Operational agent policy

Every invocation resolves the current ERP user, role, branch/location and record scope on the server. Model inputs cannot set identity or approver. Mutations use typed capabilities and the existing Stockland domain services, validation, transactions, idempotency and audit.

| Tier | Meaning | Control |
|---|---|---|
| A0 | Read/explain | Current access only |
| A1 | Draft/recommend | Visible, non-posting draft |
| A2 | Reversible low impact | Existing scoped permission and audit |
| A3 | Material transaction | User confirmation plus existing ERP authorization/approval |
| A4 | High impact | Authorized Owner/Management/professional approval |

Agents cannot approve their own work. Developer Agent code tools are not exposed to ordinary operational roles.

## 7. Fixed business authority

- Daily POS: upload → validate → stage → reconcile → Branch Manager review → Branch Manager "RELEASE TO ERP" → exactly-once posting. Branch Manager remains the final and sole business release authority.
- Product Master catalog import and Receiving/New Arrival remain independent workflows.
- Preserve current inventory, finance, procurement and HR maker/checker and posting rules.
- Use Owner-supplied Ethiopian payroll/legal evidence as the authoritative source and do not invent statutory values or effective dates.
- ERP business operations continue when an AI model, optional connector, network or worker is unavailable; queued work resumes through the ERP's own worker when it is running.

## 8. Future expansion

New business domains, devices, APIs and agents extend this same plugin with complete screens, schemas, services, permissions, reporting, migrations, tests and rollback. Do not create future placeholder modules or claim that profile configuration alone implements a missing business capability.

## 9. Handover

Each completed change includes exact source and overlay commit, package hash/artifact, affected APIs/files, data/permission impact, positive/negative/duplicate/concurrency/outage tests, migration/rollback and accurate PASS/FAIL/NOT RUN/NOT APPLICABLE evidence. A design or partial test is not a completed workflow.
