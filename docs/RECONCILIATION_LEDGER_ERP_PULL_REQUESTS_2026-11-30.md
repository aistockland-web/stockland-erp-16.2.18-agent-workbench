# ERP Branch and Pull-Request Reconciliation Ledger

**Updated:** 3 December 2026  
**Repository:** aistockland-web/stockland-erp-16.2.18-agent-workbench  
**Purpose:** provenance and adoption decisions; this ledger is not a merge or production-release authorization.

## Product boundary

All accepted work must evolve the existing Stockland Ethiopia ERP 16.2.18 as one WordPress/PHP application and one authoritative MySQL/MariaDB business database. Workbench source is additive. The ERP owns its durable queue and worker. Optional integrations are replaceable adapters, not business-system dependencies.

## Source repository and installer identity

The integrated CI checks out the exact canonical delivery branch from the ERP source repository, records its commit, builds a fresh 16.2.18 master installer and applies the workbench overlay. The Owner-protected reference artifact remains immutable and separately identified; generated source ZIPs and integrated-upgrade ZIPs have independent hashes.

## Historical workbench PR outcomes

| PR | Recorded outcome |
|---|---|
| #1 | Historical reference and policy documentation. Reconcile only useful provider-neutral contracts; obsolete deployment templates are not active product requirements. |
| #2 | Older integration approach, superseded by the reviewed integrated-upgrade work. |
| #3 | Optional external execution design. Preserve replaceable interfaces and security insights; the ERP's own worker is the standard background execution component. |
| #4 | Native PHP automation and integrated-upgrade foundation. Preserve useful durable queue, event, idempotency and packaging behavior after current CI verification. |
| #9 | Earlier integrated-runtime precursor; use current exact source and test results for claims, not PR presence alone. |
| #11 | Claude-assisted Developer Agent runtime hardening. This remains the active review branch for provider-neutral runtime, first-party worker, environment and white-label changes. |
| #12 | Earlier mainline integration/reconciliation work. |
| #13 | Generated archive from an earlier mainline commit; it did not implement the present Owner environment/branding requirements. |
| #14 | Optional developer Codespaces workspace; not the product runtime, deployment target or capacity definition. |

## Current PR #11 reconciliation

Retain and verify:
- sandbox path allowlists, secret-path denial and immutable source protection;
- atomic callback nonce consumption and replay rejection;
- Owner-configured HTTPS egress allow-lists and server-held credentials;
- bounded agent execution, tool rounds, file size and write counts;
- typed/versioned capabilities and provider-neutral adapter registry;
- durable task queue, lease recovery, event idempotency and audit;
- first-party PHP worker command and its lifecycle;
- audited per-installation ERP/company identity and logo upload.

Correct test expectations to test these actual behaviors. Do not weaken runtime security to make stale assertions pass. Provider selection must not be hard-coded in ERP business services.

## Capacity and branding decisions

- Retire full/standard/compact profiles, fixed shared-host ceilings and provider-plan-derived import/memory limits.
- Calculate numeric capacity from the measured workload and exact package, including database, queue, PHP worker, file storage and restore tests.
- White-label one installation through ERP Settings: display name, company name, tagline and verified local logo attachment.
- Do not imply multi-tenant isolation or change product version/internal namespaces through branding.
- No external provider-specific deployment assets are required in the plugin package.

## Release evidence

Exact-head CI must show PHP 8.3/8.4, source build, dependency audit, PHP/JS syntax, security/agent/worker/branding contracts, disposable MySQL/MariaDB fresh-install and upgrade, manifest/SBOM/checksum and rollback evidence. A prior green commit does not prove the current head. No PR merge, formal release or live install is automatic.
