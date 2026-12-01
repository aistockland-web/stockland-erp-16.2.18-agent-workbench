# Stockland ERP 16.2.18 — Agent-Native Workbench

This repository evolves the existing Stockland Ethiopia ERP 16.2.18 as one integrated WordPress/PHP ERP. It is not a greenfield or replacement ERP. The uploaded installer is the immutable source base; reviewed overlay changes produce one integrated upgrade package for the same application.

## Two agent planes
1. **ERP Developer Agent (inside Stockland Admin):** receives natural-language feature requests, APIs/OpenAPI, JSON/JSON Schema or sample files; inspects and edits the existing ERP in a versioned isolated workspace; implements frontend/backend/business modules; runs tests; builds and applies a verified upgrade under the Admin release policy.
2. **Operational agents (inside the ERP):** Product Master, Retail/POS, Warehouse/WMS, Receiving, Wholesale, Procurement, Finance, HR/Payroll, Management and future specialists perform real business tasks through registered Stockland capabilities.

## Admin workspaces
- **Developer Agent:** end-to-end source development, testing, upgrade packaging, health verification and rollback.
- **Agent Configuration Room:** form-based and validated JSON/JSON Schema configuration of operational specialist agents, tools, knowledge, triggers, providers, scopes and policies.

When a requested business capability does not exist, the Developer Agent builds and tests it once as a reusable module. The Configuration Room can then use it without agent-specific coding. A future manufacturing or other business module is built inside the same ERP, not as a second system or a placeholder screen.

## Workbench map
| Path | Purpose |
|---|---|
| `installer/` and source ZIP | Immutable 16.2.18 input and its recorded digest |
| `integration/stockland-agent-bridge/` | Additive PHP gateway/provider, role-scoped specialist panel and native PHP server-automation component |
| `config/` | Source package, provider, capability and device contracts |
| `intake/` | Verbatim technology specification, exact 16.2.18 baseline/build order, and Oracle/Cloudflare examples preserved as non-deployed references |
| `docs/architecture/` | Agent planes, Developer Agent, Configuration Room and provider-neutral technology design |
| `docs/plan/` | Full delivery and integrated installer upgrade sequence |
| `docs/acceptance/` | Operational, development-agent and business workflow acceptance matrix |
| `scripts/build/` | Deterministic integrated overlay builder |
| `.devcontainer/` | Optional disposable human QA workspace |
| `.github/workflows/` | Automated build and test pipeline |

## Rules that remain fixed
- WordPress/PHP and MySQL/MariaDB remain the ERP platform and system of record.
- The original 16.2.18 source installer is immutable; upgrades are deterministic overlays.
- Operational agents cannot access Developer Agent code tools.
- The Developer Agent uses isolated build/test runners and never receives live business data or production secrets.
- Existing Stockland role/location scope, audit, inventory and financial ledgers remain authoritative.
- Branch Manager remains final and sole Daily POS release authority; Product Master and Receiving imports stay separate.
- The supplied Ethiopian payroll/legal evidence is used as the authoritative source for payroll implementation and tests.
- No secrets or real customer/employee/transaction data are committed.

## 16.2.18 server-side automation target

> Updated 2 Dec 2026: the shared-host framing in this section is superseded by *Independence and capacity* below. The `compact` profile reproduces it.

The deployable target is the existing InfinityFree-compatible WordPress/PHP/MySQL ERP—not an Oracle VM, Docker stack, n8n instance, Cloudflare Worker/D1 service or second always-on runtime. The plugin's PHP scheduler checks a 15-minute due interval only during a real ERP/WordPress request and uses bounded work, a short lock and a PHP memory guard. Import triggers are internal PHP events emitted after the existing database transaction commits. Daily POS remains Branch Manager released; Product Master and Receiving remain separate. Daily POS/Product Master chunks stay at 50/100 rows per request.

InfinityFree free hosting cannot run an autonomous cron daemon or guarantee a clock-time task when the site receives no requests. The PHP tick is server-side, but delayed until the next legitimate request during quiet periods. No browser timer, external cron, WP-Cron loopback, WP-CLI or shell loop is used. Oracle and n8n files are retained in `intake/reference/oracle-free/` for provenance only; Cloudflare source is retained under `intake/reference/cloudflare-worker/` and is not included in the installer.

## Agent and technology architecture
- docs/architecture/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md defines the provider-neutral scheduler, event, worker, four-engineering-agent, ERP connector, memory and recovery contracts.
- docs/engineering/BRANCH_TECHNOLOGY_ADOPTION_REGISTER_2026-11-30.md records the selected source branches, exact code provenance, adoption decisions and intentionally deferred capabilities.
- docs/engineering/DEVELOPER_AGENT_SANDBOX_POLICY_2026-11-30.md defines the real GitHub Actions task-runner boundary; it does not claim a persistent container or a live production agent.
- The in-ERP operational agent set currently contains five role-filtered A0/A1 profiles. The Explorer/Implementer/QA/Reviewer concepts in the provider-neutral design are a separate engineering-agent model; neither set implies four deployed resident processes.
- The installable package contains the native PHP server-automation component; provider-specific Cloudflare source is reference-only and excluded from the plugin ZIP.

## Integrated upgrade source
The dedicated build branch is `upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30`. Every integrated build starts from the base installer committed at `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` (SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`, built from ERP delivery HEAD 471bfc5), pinned in `config/source-package.json`. CI needs no cross-repository token. The output remains ERP 16.2.18 and is a distinct additive upgrade ZIP.

## Independence and capacity (Owner decision, 2 Dec 2026)
The ERP is a standalone, self-contained system, comparable in intent to a SaaS or Odoo deployment. It depends on no external host, server, app, scheduler or AI service. The earlier 510 MB shared-host limits belonged to a hosting environment that is not part of this ERP and no longer shape it.

- **Capacity profile** (`Stockland_Capacity`, setting `stockland_capacity_profile`): `full` is the default (60-second internal scheduler on the ERP's own WordPress cron, Daily POS chunks of 1000, Product Master chunks of 2000, up to 100,000 rows and 64 MB per import, PHP memory raised to the host's administrative limit where permitted). `standard` suits a VPS. `compact` keeps the old small-host limits and is chosen only by an administrator. The ERP's own limits are floors that a profile can raise and never lower.
- **Automation** runs inside the ERP (internal scheduler plus the request-driven tick as a fallback). Nothing needs Oracle, n8n, Docker, Cloudflare or an outside cron.
- **Safety kept on purpose:** Branch Manager release of Daily POS, locks, audit chain, role scope and maker/checker. These are business controls, not capacity limits.
- The Oracle/n8n/Cloudflare files under `deploy/` and `intake/reference/` are examples only. The ERP never connects to them.
- Reconciliation of every related PR: `docs/engineering/PR_RECONCILIATION_LEDGER_2026-12-01.md`.

## Latest engineering verification

Earlier run: [Actions run 46428654406](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46428654406) passes PHP 8.3/8.4, root dependency audit/device bundling, PHP/Python syntax and native server-automation/agent/installer contracts. The exact Owner-source artifact retrieval is **BLOCKED** because the read-only repository secret `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` is not configured. Therefore installer build, packaged-plugin lint, MariaDB/MySQL upgrade tests and artifact upload were skipped. There is no newly built installable upgrade from that run.

## Completion standard
The target is the complete current ERP and both agent planes, not a read-only demo. No current business process may remain a user-visible draft or placeholder. Do not claim a workflow or device is operational until its exact tests pass. The project must retain actual PASS/FAIL/NOT RUN/BLOCKED evidence and a verified upgrade/rollback path.

## Optional external execution plane (PR #3, reference and example only)
The ERP never depends on this plane. It is a provider-neutral, optional design for heavy scheduled work and the four engineering agents, run outside the ERP host. Workers call the ERP only through authenticated APIs, never the database, and cannot release Daily POS or bypass role/location authority. Oracle and n8n files under `deploy/oracle-free/` are examples, not a required deployment target, and the ERP does not connect to them.

| Path | Purpose |
|---|---|
| `docs/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md` | Scheduler, event intake, durable tasks, four logical agents, provider adapters |
| `docs/RECONCILIATION_LEDGER_ERP_PULL_REQUESTS_2026-11-30.md` | Incoming ERP PR inventory and adoption order |
| `docs/engineering/PR_RECONCILIATION_LEDGER_2026-12-01.md` | Current outcome of every related PR |
| `agent/SELF_BUILDER_SANDBOX_POLICY.md` | Boundaries for isolated engineering agents |
