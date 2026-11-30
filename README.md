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
| `docs/architecture/` | Agent planes, Developer Agent, Configuration Room and technology design |
| `docs/plan/` | Full delivery and upgrade sequence |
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

## Completion standard
The target is the complete current ERP and both agent planes, not a read-only demo. No current business process may remain a user-visible draft or placeholder. Do not claim a workflow or device is operational until its exact tests pass. The project must retain actual PASS/FAIL/NOT RUN/BLOCKED evidence and a verified upgrade/rollback path.
