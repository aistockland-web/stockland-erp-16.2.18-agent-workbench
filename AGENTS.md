# CURRENT OWNER ALIGNMENT — STOCKLAND ERP 16.2.18 — 2 DECEMBER 2026

This dated alignment governs this workbench and supersedes conflicting historical installer-source, hosting/capacity-profile, Codespaces, and provider-dependency statements below. Preserve historical records for audit; do not use them as active implementation settings.

- Product identity remains the existing Stockland Ethiopia ERP **16.2.18**. No new product-version line, replacement ERP, or alternate business-data store.
- The Owner-protected reference is artifact `14764621822` from run `45048006970`: inner installer SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`, outer Actions artifact SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`. It is immutable and is never superseded, rewritten, rebuilt, or substituted.
- Current integrated upgrades are built from a fresh checkout of `aistockland-web/Erp-version-16.1.89` branch `delivery/stockland-full-erp-completion-2026-11-11`. Each build records that exact commit, the separately generated source installer SHA-256, the workbench overlay commit, the integrated ZIP SHA-256, receipt and CI artifact identity. The Owner reference and a newly generated maintenance source ZIP are distinct files and identities.
- The workbench's committed installer with SHA `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6` is a historical development snapshot only. It must not be described as the Owner reference or used as the active build input.
- ERP is standalone and provider/host independent. Do not impose the historical `full`/`standard`/`compact` capacity profiles, specific host products, fixed import row or memory ceilings, external scheduler, model vendor, or Cloudflare resources as ERP requirements. Capacity and operational limits must be derived from actual system requirements and validated host capabilities, not invented defaults.
- No Codespaces use. Use source control, GitHub Actions, and disposable CI environments. Do not use or provision live production resources, credentials, databases or secrets.
- The ERP's WordPress/PHP/MySQL services remain authoritative; no generic SQL/CRUD to agents, no agent approval/posting, no Worker database access. Daily POS, Product Master and Receiving remain separate and the assigned Branch Manager remains sole Daily POS release approver.
- Keep all changes on reviewable branches and PRs. No automatic merge, formal release, install or production deployment.

---

# Stockland Agent Workbench — Governing Engineering Instructions

## Mission
Deliver one complete, fully operational Stockland ERP 16.2.18 application with two integrated agent planes:
1. An **ERP Developer Agent embedded in the Stockland Admin page** that can design, implement, test, package and upgrade the existing ERP.
2. **Operational business agents** embedded in the normal ERP experience that participate in real Stockland workflows.

This is an evolution of the existing ERP, not a replacement ERP, a second application, or a collection of unrelated add-ons. The uploaded 16.2.18 installer is the immutable source base; the integrated upgrade is built from that base plus the reviewed workbench overlay.

## Source and repository rules
- Repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`.
- Agent integration foundation: `work/agent-native-integration` at the reviewed source baseline. It remains the implementation ancestor, not the task branch for integrated 16.2.18 installer work.
- Integrated 16.2.18 upgrade/task base: `upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30`. New Developer Agent task branches and review PRs target this branch so each build uses the Owner-verified 16.2.18 source artifact.
- The older `aistockland-web/Erp-version-16.1.89` technology branch is read-only source/provenance for selected compatible features; do not develop there or merge its source PRs as a shortcut. Do not make the frozen reference installer or original source bytes writable.
- Verify the exact source package against `config/source-package.json` before every integrated build. Stop on a mismatch.
- Preserve one WordPress/PHP plugin, one Stockland ERP, one MySQL/MariaDB business-data source, existing REST/domain services, existing permissions, inventory identity, audit history and financial ledgers.
- Do not import Laravel, PostgreSQL, Angular, a second ledger, a competing ERP or a factory system from another project.
- Never commit secrets, provider keys, GitHub tokens, WordPress salts, database credentials, live backups, employee/payroll data, customer records or real transaction exports.
- Use disposable CI/test WordPress and MariaDB/MySQL services. Codespaces may be an optional human workspace; the Admin-page Developer Agent must not depend on the user opening a Codespace or operating a terminal.

## The ERP Developer Agent — mandatory product feature
The Developer Agent lives in a dedicated, access-controlled **Stockland Admin → Developer Agent** page. It is a continuing capability of the ERP, not a separate Codex workspace and not an operational business agent.

The authorized administrator can describe a requested change in natural language and provide an API specification, OpenAPI document, JSON/JSON Schema, configuration, sample file or connector details. The agent must:
1. inspect the exact installed/source package and current extension registry;
2. map the request to existing Stockland modules, data, routes, approval rules and UI;
3. produce an implementation plan and identify affected modules and migration impact;
4. edit application code, screens, services, schemas, tests, provider/device/API adapters and documentation in a versioned work branch;
5. run bounded code tools in an isolated, disposable build/test environment;
6. run targeted tests plus the full affected-module and regression suite;
7. build one integrated Stockland upgrade package with source hash, overlay/build identity, manifest, migration plan, checksum, dependency notices/SBOM and rollback instructions;
8. return the test evidence and a clear upgrade action in the Admin page;
9. apply an authorized upgrade to the same ERP installation and verify health; support rollback to the previous known-good package.

The agent must do the engineering work end to end. Do not require the owner to copy code, run a terminal, create per-agent code, or perform repeated developer sign-offs. The normal path is one request → agent implementation → automated verification → one upgrade result. A pre-authorized policy may automatically apply low-risk, reversible upgrades. A production release affecting security, permissions, accounting, payroll, statutory rules, approval chains, destructive data changes or external payments must use the configured Owner/business approval and recovery controls.

The agent may write code only in its isolated versioned workspace/branch and may run approved test/build jobs. It must not have unrestricted production shell, arbitrary SQL, unrestricted filesystem/network access, live production database access or secrets for business systems. Use short-lived repository credentials, a bounded runner, path allowlists, egress controls, isolated synthetic test data, signed build provenance and independent tests. A model-generated patch is untrusted until the full test and policy pipeline accepts it. It may not grant itself permissions, remove its own guardrails or bypass a failing test.

## Agent Configuration Room — mandatory product feature
A separate **Stockland Admin → Agent Configuration Room** configures operational agents through forms and validated, versioned JSON/JSON Schema. It supports create, duplicate, test, publish, pause, retire and rollback; agent identity, domain, role audience, branch/location scope, triggers, instructions, models/providers, typed capabilities, tools/connectors, approved knowledge, input/output schemas, handoffs, action tiers, limits, retention and evaluation suites.

Configuration assembles capabilities that already exist. When a requested future agent needs a new business capability, API protocol, device driver, ERP screen, domain service or schema, the Developer Agent implements and tests that reusable capability once. It then appears in the registry for the Configuration Room. This is how new agents and new business lines are added without rebuilding or replacing the ERP.

## Operational agents — live business work
Operational agents are part of the ERP and must support real-time tasks and events, not merely read dashboards or create generic notes. They use existing domain services and typed, permission-aware capabilities for Product Master/catalog, retail/POS, Central and User Warehouse Management, receiving/new arrivals, requisitions, reservations, transfers, returns, damage, adjustments, physical counts, wholesale, procurement/suppliers, customers, accounting/AP/AR/GL/PLEDGER, HR/payroll, management intelligence, documents, reporting and notifications.

All current Stockland business processes are in the present delivery scope. Do not leave a current ERP module as a user-visible draft, placeholder or "future" feature. A missing required function is an implementation gap to complete and test, not a reason to narrow the scope. A feature is called operational only after the exact workflow and regression tests pass. Future, not-yet-requested business domains (for example manufacturing) are not fake placeholder screens: when requested, the Developer Agent adds a complete working domain module to the same ERP, including UI, data model, services, permissions, accounting/inventory integration, tests, migrations and upgrade/rollback.

## Technology and extension rules
- Use provider-neutral adapters and strict structured inputs/outputs; JSON Schema is a configuration contract, not a substitute for implementing a capability.
- Use bounded orchestration/specialist handoffs, durable task state, event triggers, idempotency, retries, recovery, source-linked retrieval, document extraction, multimodal/device adapters, evaluation and trace/usage observability where they serve a current business process.
- Support reviewed REST/OpenAPI and MCP-compatible connectors with explicit scopes, secrets, timeouts, rate limits, tests and revocation. Never treat an API URL or imported JSON as permission to call arbitrary endpoints.
- Prefer mature, supported technologies that work with the existing PHP/WordPress/MySQL environment and current hosting constraints. A new worker/runner may execute remotely, but the Admin page remains the user's control surface and the ERP remains the system of record.
- Do not label an API, provider, device or connector active until its real endpoint, authentication, permissions, failure handling and end-to-end tests work.

## ERP authority and business invariants
- User identity, role, branch/location, record scope and approver are derived server-side from the authenticated ERP session; never from model arguments.
- All operational writes pass through existing Stockland domain services, validations, idempotency and audit.
- Keep A0 read/explain, A1 draft/recommend, A2 scoped reversible action, A3 material action with the configured user confirmation and existing ERP authorization, and A4 high-impact action under authorized human/professional approval.
- No agent may approve its own proposal or bypass maker-checker, statutory, privacy, stock, accounting, employment or quality controls.
- Daily POS remains: upload → validate → stage → reconcile → Branch Manager review → Branch Manager **RELEASE TO ERP** → exactly-once posting. Branch Manager is the final and sole business release authority; do not add an extra Owner approval after that release.
- Daily POS, Product Master import and Receiving/New Arrival remain separate import workflows.
- Use the owner's supplied Ethiopian payroll/legal localization evidence as the authoritative project source. Do not restart a redundant evidence/sign-off loop when the relevant source evidence is already present. Implement and test the mapped payroll rules; never invent statutory values or effective dates.
- ERP business screens and transactions continue to work when an AI provider, internet connection, device or remote runner is unavailable.

## Integrated installer branch discipline
- The integrated 16.2.18 upgrade branch is the only target for Agent Developer task PRs and integrated installer CI. The work/agent-native-integration branch supplies the initial gateway/device/developer-agent foundation only.
- Every build starts from the in-repo base installer `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` and verifies SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6` from config/source-package.json. Never substitute another copy.
- The optional Cloudflare companion is source-only and inactive. Only its signed aggregate report-read operation is included in this package; document intake, inventory-summary dispatch, and business-write operations remain disabled until independently implemented and accepted.
- Provider-neutral scheduler, durable-task, event, four-agent execution and memory contracts are architecture targets. Do not report them as implemented or deployed merely because the design or provider source is packaged.
## Delivery discipline
- Complete the agreed current ERP scope in the active workbench branch; do not stop at a demo or read-only vertical slice.
- Routine inspect/edit/commit/test/branch/PR work proceeds without asking the owner to re-approve the same instruction.
- Ask for owner input only when a genuinely missing business decision, credential, permission, statutory source, destructive production action or production-release authorization is required.
- Every change includes positive/negative, role/location, duplicate/concurrency, outage/recovery, privacy/security, migration, existing-install upgrade and fresh-install tests as applicable.
- Report PASS, FAIL, NOT RUN, BLOCKED and NOT APPLICABLE accurately. Never describe a design document, mock UI, JSON stub, syntax check or unexecuted suite as an operational feature.
