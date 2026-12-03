# Branch Technology Adoption Register — Stockland ERP 16.2.18

**Updated:** 3 December 2026  
**Repository:** stockland-erp-16.2.18-agent-workbench  
**Purpose:** record reusable code and architectural decisions without transferring provider-specific infrastructure assumptions into the ERP.

## 1. Governing selection rules

Adopt reusable engineering patterns that work inside the existing Stockland WordPress/PHP/MySQL ERP. Preserve one business system of record and existing permissions, stock identity, financial ledgers and audit. Runtime, queue, model, document, media and device integrations must use replaceable interfaces. Optional adapters may be disconnected without disabling ordinary ERP business functions.

Do not adopt a hosting company's available memory/CPU plan, preset import ceilings, external scheduler, secondary ERP, external business database or managed queue as product requirements.

## 2. Agent integration foundation

The workbench branch work/agent-native-integration supplies the original gateway, operational specialist UI, Admin Developer Agent surface, capability registry, structured contracts and device/camera/barcode/QR foundation. This remains an implementation ancestor, not the active integrated-upgrade build input.

Retain:
- typed/versioned capability definitions and strict input/output validation;
- server-side user, role, location and record-scope resolution;
- bounded orchestration and distinct engineering versus operational agent tools;
- local browser device adapters and explicit endpoint/auth contracts;
- auditable Admin settings and replaceable provider interfaces.

## 3. Developer Agent runtime hardening

The Claude-assisted branch fix/agent-runtime-hardening-2026-12-02 contains useful security and reliability changes. Retain only after exact-source CI confirms them:

- repository-relative path allowlists and denial of traversal, secret-bearing and immutable source paths;
- atomic callback nonce consumption and replay rejection;
- HTTPS endpoint validation against an Owner-configured allow-list;
- server-held short-lived repository/provider credentials, not browser or repository content;
- bounded model/tool rounds, per-task write and file-size budgets;
- isolated synthetic data and a reviewed output package;
- provider-neutral worker/runtime interfaces and queue recovery tests.

Do not weaken security to satisfy stale assertions. Tests must assert the implementation's real behavior. Provider replacement changes an adapter/configuration, not Stockland business logic.

## 4. Product-owned execution

The ERP uses its own durable MySQL queue and first-party PHP CLI worker. Jobs are claimed atomically, protected by leases/idempotency and executed through registered domain handlers. The request-driven tick remains a fallback. The CLI worker can be supervised by the customer's operating environment, but its code, job state and business authority remain part of this ERP.

The worker must be verified for empty queue, due work, retry/backoff, lease expiry, duplicate delivery, concurrent workers, interruption, graceful stop, restart, dead-letter handling and resource limits. The worker is not reported as operational in production solely because the CLI command exists in source.

## 5. Source/package adoption

The integrated workflow builds a fresh master installer from the canonical delivery branch and records exact source commit and generated SHA-256. The Owner-protected reference artifact remains separately immutable. The old workbench ZIP with SHA-256 22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6 is historical development material only.

An integrated package includes its own overlay commit, manifest, SBOM, checksum, receipt, install/upgrade results and rollback details. Never copy a checksum from one package identity to another.

## 6. White-label branding adoption

The product's initial reference values remain Stockland ERP / Stockland Ethiopia. Branding is installation-local and can be edited by an authorized settings administrator: ERP display name, organization name, tagline and local logo attachment. The logo is content-verified, raster-only, size/dimension bounded and stored in the installation's Media Library. The attachment reference is written using the audited settings service.

This is not multi-tenant isolation. It changes presentation, not product identity, internal code namespaces, database prefixes, source provenance or product version.

## 7. Capacity/environment decisions

Retire the old full/standard/compact profile concept and fixed hosting-derived limits. Environment components and numerical capacity are calculated from measured Stockland web/API, database, import, POS, warehouse, finance, payroll, documents, worker and recovery workloads. Until the exact-package workload benchmarks are executed, do not state a final numeric production server size.

The environment requirements and benchmark methodology are documented in docs/architecture/ERP_ENVIRONMENT_REQUIREMENTS_2026-12-03.md. The first-party worker operation is documented in docs/operations/first-party-worker-operations.md.

## 8. Verification and provenance

For every adopted change, record the exact branch/commit, source installer hash, overlay commit, test command, supported PHP/database runtime, CI run, resulting package digest and tested behavior. Do not call a source reference, disabled connector, design contract or stub harness a live integration or production service.
