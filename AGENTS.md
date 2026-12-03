# Stockland ERP 16.2.18 — Governing Engineering Instructions

**Product version:** 16.2.18  
**Repository:** aistockland-web/stockland-erp-16.2.18-agent-workbench  
**Integration target:** upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30  
**Decision:** 3 December 2026 — product-owned environment, provider neutrality and installation-local branding

## 1. Mission

Deliver one complete, fully operational Stockland ERP 16.2.18 with two integrated agent planes:

1. **ERP Developer Agent — Stockland Admin:** receives natural-language change requests and optional API/OpenAPI/JSON/JSON Schema/sample files; inspects the exact installed/source package and current capabilities; implements complete changes in an isolated versioned branch; runs targeted and regression tests; builds one deterministic integrated upgrade with manifest, SBOM, source/overlay identities, SHA-256, receipt and rollback instructions.
2. **Operational agents — inside the ERP:** perform authorized real business work through typed, registered Stockland capabilities and the same domain services used by the application.

This is an evolution of the existing WordPress/PHP/MySQL ERP, not a replacement ERP, another application, a second ledger, or a separate business-data store. Do not claim a feature is operational unless its exact workflow and regression tests pass.

## 2. Source and release identity

- The active product remains Stockland Ethiopia ERP **16.2.18**.
- The canonical source repository is aistockland-web/Erp-version-16.1.89, branch delivery/stockland-full-erp-completion-2026-11-11. The integrated build workflow checks out that branch, resolves its exact commit, generates a fresh master installer from that checkout, verifies the produced archive and records the exact source commit and generated ZIP SHA-256.
- The Owner-protected reference artifact is a separate immutable rollback/reference identity: Actions artifact 14764621822 from run 45048006970; inner installer SHA-256 54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601; outer artifact SHA-256 051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879. Never overwrite, regenerate, rename or substitute its bytes.
- The committed workbench ZIP with SHA-256 22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6 is a historical development snapshot only. It is not the active build input and is not the Owner-protected reference.
- Each integrated package records the canonical source branch and commit, generated source installer SHA-256, workbench overlay commit, plugin inventory, manifest, SBOM, integrated ZIP SHA-256, CI artifact identity, migration impact, compatibility and rollback instructions.
- Do not change the product version line or immutable source bytes without an explicit Owner decision. Additive agent, environment and branding work remains 16.2.18.
- Keep all work on reviewable branches and PRs. Do not merge, create a formal release, install or deploy to live production automatically.

## 3. Product-owned environment and capacity

The ERP defines the environment it requires. A hosting company's free/paid plan, VM catalogue, preset PHP limits, scheduler, storage offer or unrelated application must never define the ERP's functionality or capacity.

- No application-wide full/standard/compact mode, provider profile, inherited host memory ceiling, fixed import row cap, or scheduler tier.
- Calculate application, database, worker, storage, backup and recovery resources from actual Stockland workload and measured p95/p99 resource consumption.
- The canonical environment uses the existing WordPress/PHP application and one authoritative MySQL/MariaDB business database. The ERP's own PHP CLI worker uses the same installed plugin, authenticated domain services and durable queue. It is not another ERP or external service.
- Interactive requests remain usable if the worker or optional AI/model/device adapter is stopped. Background processing runs through the included first-party worker supervised by the customer's operating environment; the request-driven queue tick remains a safe fallback.
- Publish numeric CPU/RAM/storage/concurrency sizing only after repeatable baseline, expected-peak, burst, soak, DB contention, import/POS/warehouse/finance/payroll, queue recovery and backup/restore tests. Do not invent a "maximum server" number without a measured workload envelope.
- Provider-specific infrastructure provisioning belongs outside ERP business code. Optional integration/model adapters are replaceable and revocable; business services do not call a named vendor directly.
- Never introduce another ERP, database, ledger, queue SaaS or host runtime as a mandatory dependency.

See docs/architecture/ERP_ENVIRONMENT_REQUIREMENTS_2026-12-03.md and docs/operations/first-party-worker-operations.md.

## 4. Branding and installation identity

Stockland is the reference/default identity, not immutable product branding. Each ERP installation can change the following in authorized ERP Settings:

- ERP display name (default: Stockland ERP);
- company/organization display name (default: Stockland Ethiopia);
- optional tagline;
- uploaded logo (local WordPress Media Library attachment).

The logo upload must verify actual file content and MIME, enforce documented file/dimension limits, reject active content such as SVG, and be available only to the existing settings-management capability. Its attachment ID is stored through the audited ERP settings service. The same identity drives the application shell, login, app/PWA metadata and logo display.

This is **installation-local white-labelling**, not multi-tenant SaaS. It does not rename internal PHP classes, REST namespaces, database prefixes, audit identifiers, product provenance or version. Do not imply that one database safely isolates multiple companies unless a separate multi-tenant architecture is designed and tested.

## 5. Developer Agent

The Developer Agent lives in the access-controlled Stockland Admin experience. It is not a terminal or a provider-specific coding add-on. The Admin page remains the user's control surface; a bounded isolated runner performs code work.

It must:
1. inspect the exact canonical source and installed capability registry;
2. map a request to existing modules, data, routes, authority and UI;
3. identify implementation and migration impact;
4. create complete frontend/backend/domain/API/device/configuration changes in a versioned work branch;
5. run approved code tools in a disposable workspace with synthetic fixtures;
6. run targeted positive/negative, role/location, duplicate/concurrency, outage/recovery, privacy/security and regression checks as applicable;
7. build one integrated upgrade with exact source identity, manifest, SBOM, checksum, receipt and rollback;
8. return test evidence and the upgrade result in Stockland Admin.

The runner must not have live production database access, production secrets, unrestricted shell, arbitrary SQL, unrestricted filesystem/network access or authority to approve/post business transactions. It must not edit its own sandbox policy or bypass test/policy results. Operational agents never receive Developer Agent source-editing tools.

## 6. Agent Configuration Room

The separate Owner-facing Agent Configuration Room configures operational profiles through validated, versioned definitions: domain, identity, role audience, branch/location scope, instructions, triggers, model/provider adapter, registered capabilities, connectors, input/output schemas, action tiers, retention and evaluations.

Configuration composes capabilities that already exist. When a required function, endpoint, driver, service, screen or schema is missing, the Developer Agent implements and tests that reusable ERP capability first. JSON Schema is a configuration contract, not a substitute for business implementation.

## 7. Operational agents and business authority

Operational agents use existing permission-aware Stockland domain services for Product Master, retail/POS, Central and User Warehouse Management, Receiving/New Arrival, requisitions, reservations, transfers, returns, damage, adjustments, physical counts, wholesale, procurement, supplier/customer, accounting/AP/AR/GL/PLEDGER, HR/payroll, reporting, documents and notifications.

- Identity, role, branch/location, record scope and approver are derived server-side from the authenticated ERP session, never from model arguments.
- All mutations use existing validations, transactions, idempotency, locks and audit.
- Keep A0 read/explain, A1 draft/recommend, A2 scoped reversible action, A3 material action with existing ERP confirmation/authorization, and A4 high-impact action under the configured authorized approval.
- An agent cannot approve itself, post autonomously, or bypass maker/checker, privacy, stock, finance, employment or statutory controls.
- Daily POS remains upload → validation → staging → reconciliation → Branch Manager review → Branch Manager **RELEASE TO ERP** → exactly-once posting. The assigned Branch Manager remains the final and sole business release authority.
- Daily POS, Product Master catalog import and Receiving/New Arrival remain three separate workflows.
- Use Owner-supplied Ethiopian payroll/legal analysis and effective-dated evidence. Do not invent statutory values or reopen evidence questions already resolved by the supplied source.

## 8. First-party background execution

The PHP CLI command wp stockland-automation-worker runs the same ERP-owned durable MySQL queue as the request-driven fallback. It supports configurable idle sleep, bounded maintenance runs, worker status, and graceful SIGTERM/SIGINT handling where supported. The one-shot wp stockland-automation-run command remains available.

The worker claims jobs using the existing atomic lock/lease, bounded per-tick resource budget, retry/backoff and idempotency logic. It invokes registered handlers through the existing ERP services. It does not receive a generic SQL or direct table-mutation interface. Expired leases permit safe recovery after a process interruption.

Use deploy/systemd/stockland-erp-worker.service.example only as a generic optional OS supervision example; it is not part of the plugin package or a vendor dependency. The deployment owner adapts process identity and filesystem access to the actual installation.

The worker is a source implementation until exact CI, queue lifecycle and disposable install/upgrade tests pass. A checked-in worker file or architecture document alone is not proof of a live production process.

## 9. Verification and delivery discipline

- Verify the exact canonical source generation, archive CRC and SHA-256 before applying an overlay.
- Build deterministically and verify every packaged file, PHP lint, JavaScript syntax, security/static contracts, dependency audit, provider-neutral runtime tests, fresh install and existing-install upgrade.
- Test both supported PHP and MySQL/MariaDB matrix combinations.
- Test branding permission allow/deny, MIME/content rejection, size/dimension limits, audited save/reset and rendering after a clean install and upgrade.
- Test the worker's empty queue, due job, multiple workers, lock contention, lease expiry, retry/dead-letter, stop/restart, duplicate event and failure recovery.
- Test the immutable source digest is unchanged and provider-specific deployment artefacts are not embedded in the integrated plugin.
- Retain accurate PASS/FAIL/NOT RUN/NOT APPLICABLE evidence. A source-contract test, build, local test or CI artifact is not a live deployment or business acceptance.
- Do not commit secrets, tokens, salts, production backups, employee/payroll, customer/supplier, POS or ledger data.
