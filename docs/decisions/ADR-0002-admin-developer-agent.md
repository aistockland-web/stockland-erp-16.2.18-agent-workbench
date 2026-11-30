# ADR-0002 — Put the ERP Developer Agent in Stockland Admin

**Status:** Accepted project direction for the 16.2.18 agent workbench.

## Context
The current workbench separates operational ERP agents from Codex/developer agents that live in an external developer workspace. That separation was interpreted too strictly: it removes the product capability the owner requires. Stockland needs both an ERP-native software Developer Agent and operational business agents. The developer agent must remain available in the Admin page and handle feature development and upgrades end to end.

## Decision
1. Add a dedicated **Stockland Admin → Developer Agent** as a permanent ERP capability.
2. Keep its code editing/build execution in an isolated, versioned runner behind the Admin UI. It may inspect, patch, test and package the existing ERP overlay; it does not receive production data, production secrets, unrestricted shell or live database access.
3. Add a separate **Agent Configuration Room** for operational specialist definitions.
4. Operational agents never receive source-editing or release tools. They perform business work through registered Stockland domain capabilities.
5. When a new capability or business line is requested, the Developer Agent creates a complete module in the same WordPress/PHP ERP, tests it, packages an upgrade and adds reusable capabilities to the registry.
6. The owner should not repeat developer work or approvals for each implementation step. Routine tasks proceed automatically through tests. Production release controls remain for sensitive or irreversible changes.

## Consequences
- The external Codex configuration files are optional engineering aids, not the product's Developer Agent.
- The Admin page is the sole user-facing control surface for development tasks, upgrade status, release and rollback.
- The original installer remains immutable; an integrated overlay upgrade is built for the same ERP.
- No current ERP process is deferred as a placeholder. The full current business scope is mandatory; future, not-yet-requested domains are added as complete modules when requested.
- The Developer Agent and operational agents share provider/observability infrastructure but retain separate credentials, tools, task scope and authority.

## Security and compatibility
All source edits occur in an isolated work branch. Build runners use synthetic data and short-lived credentials. Each package records exact source identity, diff, tests, checksum, dependency inventory/provenance and rollback target. Existing Stockland business authorization, POS release, payroll, inventory and financial controls remain authoritative.
