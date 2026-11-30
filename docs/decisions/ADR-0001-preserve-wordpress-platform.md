# ADR-0001 — Preserve the Existing Stockland WordPress Platform

**Status:** Accepted for this integration workbench.

## Context
Attached greenfield agent documents describe a Laravel/PostgreSQL/Angular garment manufacturing ERP. Stockland 16.2.18 is an existing WordPress/PHP plugin with MySQL/MariaDB, a standalone JS/PWA shell, versioned REST controllers, current domain services and production ledgers.

## Decision
Implement provider adapters, capability registry, agent gateway and device hooks as additive modules in the existing plugin architecture. Use a deterministic overlay build to produce a new one-pack installer from the unmodified 16.2.18 package plus the new module.

## Consequences
- Preserve current REST routes, capabilities, role/location scope, ledgers, workflow semantics and historical rows.
- Keep `stockland/v16` as the business API contract.
- No second transaction API, database, ledger or frontend framework.
- No edits to the original production repository/installer.
- Any required schema is add-only, migration-tested and separately owner-reviewed.
- Provider/device adapters remain decoupled from business logic.
- The output remains one integrated Stockland plugin/installer; standalone addon packaging is only a development/testing convenience.

Revisit only under a separate owner-approved platform migration plan with explicit data migration, security, rollback and acceptance.
