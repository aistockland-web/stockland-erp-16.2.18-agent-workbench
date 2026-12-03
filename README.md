# Stockland ERP 16.2.18 — Agent-Native Workbench

This repository is the engineering workbench for the existing Stockland ERP 16.2.18. It evolves one integrated WordPress/PHP/MySQL ERP, including the ERP Developer Agent and operational agents. It is not a replacement ERP, second business application, separate business database, or provider-specific deployment.

## Product direction

The ERP defines the environment it needs. It is not restricted by any hosting company's free plan, paid plan, VM catalogue, scheduler, storage product or cloud application. Server capacity is calculated from Stockland workflows and measured workload: application/API concurrency, catalog and import volume, POS transaction peaks, warehouse movements, accounting/payroll batches, reports, documents, queues, backups and recovery.

There are no `full`, `standard` or `compact` product modes. There are no inherited provider-specific ceilings on CPU, memory, import rows, file size, job concurrency or scheduler intervals. Safe resource budgets are measured for the operation and current runtime, with tests and headroom. They do not silently reduce the ERP's business feature set.

The deployment may colocate or separate application, database, worker and storage roles as measured demand requires. MySQL/MariaDB remains the single authoritative business-data engine. The ERP's first-party PHP worker is part of this product; it uses the same installed ERP code, authorization and domain services. It is not another ERP or an external managed service.

See [ERP environment and capacity requirements](docs/architecture/ERP_ENVIRONMENT_REQUIREMENTS_2026-12-03.md) and the [first-party worker operations runbook](docs/operations/first-party-worker-operations.md).

## Agent planes

1. **ERP Developer Agent — Stockland Admin:** accepts an authorized natural-language change request and optional API/OpenAPI/JSON/JSON Schema/sample files, inspects the exact product source and extension registry, implements changes in an isolated versioned branch, runs tests, and builds one integrated 16.2.18 upgrade with its manifest, SBOM, SHA-256, receipt and rollback instructions.
2. **Operational agents — inside the ERP:** perform role- and location-scoped business work through typed, permission-aware Stockland capabilities. Their intended domains include Product Master, Retail/POS, Central and User Warehouse Management, Receiving/New Arrival, wholesale, procurement, suppliers/customers, accounting/AP/AR/GL, HR/payroll, Management Intelligence, documents and reports.

The **Agent Configuration Room** configures operational profiles using validated, versioned definitions. It cannot invent a missing business capability; the Developer Agent builds and tests that capability once as a reusable ERP function.

## Branding and installation identity

Stockland is the initial reference company, not a fixed product identity. From the ERP settings, an authorized settings administrator can change the **ERP display name**, **company/organization name**, tagline and uploaded logo. The uploaded logo is kept in the installation's WordPress media library and its attachment reference is saved through the existing audited settings pathway.

These settings white-label one ERP installation. They do not create multi-tenant data isolation or change internal application namespaces, database structure, installer provenance or version identity. A customer using the same ERP software in its own installation can use its own company name and logo.

Default values:
- ERP display name: `Stockland ERP`
- Company name: `Stockland Ethiopia`
- Initial tagline: `Global Brands. Local Access.`

## Workbench map

| Path | Purpose |
|---|---|
| `integration/stockland-agent-bridge/` | PHP agent gateway, provider adapter interfaces, specialist panel, Developer Agent admin surface and runtime integration |
| `config/` | Canonical source package, capability contracts, agent profiles, providers and device definitions |
| `runtime/core/` | Provider-neutral worker contracts and runtime tests |
| `.agents/` and `.codex/` | Engineering-agent instructions and specialist configuration |
| `docs/architecture/` | Product architecture, environment requirements and capacity methodology |
| `docs/acceptance/` | Functional and business-workflow acceptance matrix |
| `docs/plan/` | Integrated upgrade delivery sequence |
| `scripts/build/` | Deterministic additive upgrade builder |
| `scripts/qa/` | Static, security, contract, worker and disposable ERP verification |
| `.github/workflows/` | Source build, package and integration verification |

## Canonical product and source identity

- Product: Stockland Ethiopia ERP
- Product version: **16.2.18**
- Canonical delivery repository: `aistockland-web/Erp-version-16.1.89`
- Canonical source branch: `delivery/stockland-full-erp-completion-2026-11-11`
- Canonical source commit for the current release: `bc8074c224b3bd200b3dddaf63b5f491545f2289`
- Canonical master installer SHA-256: `cc534f7f5a02fc57432fabfac2fe264b7b27df60b10df55a75e4f64ffe98285d`
- Installer size: 2,316,009 bytes
- Embedded release manifest: 128 payload file entries

The installed product source is immutable. The workbench creates additive upgrades from the exact canonical source checkout; source identity and archive hashes are verified by CI before the package is built. A source package, a disposable preview installer and an integrated agent upgrade are distinct artifacts and must keep their own identities and checksums.

## Platform and business invariants

- WordPress/PHP is the application platform; MySQL/MariaDB is the sole business system of record.
- The integrated upgrade preserves existing REST/domain services, roles, location scope, stock identity, financial ledgers and audit history.
- Operational agent writes use existing Stockland validations, locks, transactions, idempotency and audit.
- Daily POS remains upload → validate → stage → reconcile → Branch Manager review → Branch Manager **RELEASE TO ERP** → exactly-once ERP posting. The assigned Branch Manager remains the final and sole business release authority.
- Daily POS, Product Master catalog import and Receiving/New Arrival remain separate workflows.
- Payroll/legal implementation uses the Owner-supplied Ethiopian legal analysis and effective-dated evidence. Do not invent statutory values or effective dates.
- Business operations must continue when an optional AI model, device, connector or remote adapter is unavailable.

## Security and deployment boundaries

- Never commit credentials, tokens, WordPress salts, live backups, actual employee/payroll files, customer/supplier records or real transaction exports.
- The Developer Agent uses a bounded isolated runner and synthetic test data. It never receives the production database, production business credentials, unrestricted shell or unrestricted network access.
- The operational agents never receive Developer Agent source-editing tools.
- Optional external integrations are replaceable adapters, not product dependencies. Provider-specific infrastructure provisioning is separate from this ERP repository.
- A green source-contract test or local preview is not a production deployment or business acceptance.

## Verification and release

The exact integrated package must pass source/security contracts, PHP lint, frontend/device build, provider-neutral worker tests, fresh-install and upgrade checks on supported MySQL/MariaDB versions, archive integrity and full per-file manifest verification. The build receipt, SBOM, SHA-256 and rollback instructions remain part of the same integrated artifact.

The ERP version remains 16.2.18 for additive agent/environment/branding upgrades. No product-version bump or live production deployment is implied by a workbench PR.
