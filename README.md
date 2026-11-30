# Stockland ERP 16.2.18: agent workbench

Home for isolated development, reconciliation and provider-neutral server-side execution work around Stockland ERP 16.2.18. The certified ERP baseline remains separate and unchanged by work in this repository.

## Canonical architecture and reconciliation

| Path | Purpose |
|---|---|
| docs/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md | Governing target for server-side scheduler, event intake, durable task execution, four logical agents and provider adapters |
| docs/RECONCILIATION_LEDGER_ERP_PULL_REQUESTS_2026-11-30.md | Incoming ERP PR inventory, conflict findings, provenance and adoption order |
| docs/SERVER_SIDE_AGENT_ARCHITECTURE_AND_UPGRADE_NOTE_2026-11-30.md | Existing scheduler, memory and event architecture inventory; now links to the provider-neutral target |
| docs/ACCEPTANCE_POLICY_EVIDENCE_AND_ENGINEERING_GATES_2026-11-30.md | Controlling evidence-based CAP status; this branch does not close any gate |
| agent/SELF_BUILDER_SANDBOX_POLICY.md | Boundaries and change flow for isolated engineering agents |

## Reference and artifact paths

| Path | What it contains |
|---|---|
| deploy/oracle-free/ | Optional Oracle-specific reference example only; not a required provider or deployment target |
| deploy/oracle-free/n8n/ | Starter external-trigger example; not a mandatory runtime dependency or production-ready POS integration |
| installer/ | Installer archive and checksum evidence retained for provenance review; do not assume it is the current canonical artifact without byte-level verification |
| root ZIP/SHA files | Earlier uploads retained as received; verify exact bytes and lineage before any build or release operation |

## Architecture invariants

- The ERP database and Stockland domain services remain the system of record.
- The ERP host has an owner-provided memory constraint of approximately 510 MB; do not host four resident agents or long-running workers there.
- Scheduler, event-trigger and agent execution run in a separate provider-neutral server-side plane. The ERP host handles short, authenticated API requests.
- Agents use registered capabilities through the ERP API. They do not connect directly to ERP MySQL/MariaDB, receive arbitrary shell access or bypass role/location authority.
- Daily POS release remains the assigned Branch Manager's final and sole business release. Agent or worker execution cannot release sales.
- The final delivery target remains one integrated installer/upgrade pack, not a separate agent installer. The 16.2.18 certified baseline remains unchanged until a separately tested additive upgrade is accepted.

## Repository change status

The reconciliation branch is isolated from main and from the ERP source repository. Documentation changes on this branch establish architecture and intake order; they do not constitute a deployment, installer rebuild, database migration, production activation or closure of the engineering CAP.
