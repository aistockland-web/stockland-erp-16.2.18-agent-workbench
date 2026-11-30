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
| `integration/stockland-agent-bridge/` | Additive PHP gateway/provider and ERP panel |
| `config/` | Source package, provider, capability and device contracts |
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

## Agent and technology architecture
- docs/architecture/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md defines the provider-neutral scheduler, event, worker, four-engineering-agent, ERP connector, memory and recovery contracts.
- docs/engineering/BRANCH_TECHNOLOGY_ADOPTION_REGISTER_2026-11-30.md records the selected source branches, exact code provenance, adoption decisions and intentionally deferred capabilities.
- docs/engineering/DEVELOPER_AGENT_SANDBOX_POLICY_2026-11-30.md defines the real GitHub Actions task-runner boundary; it does not claim a persistent container or a live production agent.
- The in-ERP operational agent set currently contains five role-filtered A0/A1 profiles. The Explorer/Implementer/QA/Reviewer concepts in the provider-neutral design are a separate engineering-agent model; neither set implies four deployed resident processes.
- The packaged optional Cloudflare companion is inactive and provider-specific. It permits only signed, aggregate ERP_REPORT_READ; it has no MySQL connection, no inventory-summary dispatch, no document bytes and no business-posting authority.

## Integrated upgrade source
The dedicated build branch is upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30. Every integrated installer build starts from Owner artifact 14764621822 and verifies the exact outer and inner SHA-256 values in config/source-package.json. The output remains ERP 16.2.18 and is a distinct additive upgrade ZIP; it never replaces or relabels the immutable source installer.
## Current verification status — 30 November 2026
The source-independent PHP 8.3/8.4, Worker, static and agent-contract checks passed on integrated branch head `79496d6f52457888c33c10cbe1107ec5f6a8be38` (Actions run #46426602061). The Owner source-artifact read is still **BLOCKED** because `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` is not configured. No integrated upgrade ZIP was built; packaged PHP lint, MariaDB/MySQL upgrade and artifact verification/upload were skipped. See the exact evidence in `docs/plan/integrated-installer-upgrade-target-2026-11-30.md`.

## Completion standard
The target is the complete current ERP and both agent planes, not a read-only demo. No current business process may remain a user-visible draft or placeholder. Do not claim a workflow or device is operational until its exact tests pass. The project must retain actual PASS/FAIL/NOT RUN/BLOCKED evidence and a verified upgrade/rollback path.
