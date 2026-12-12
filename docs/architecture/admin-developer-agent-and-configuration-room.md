# Admin Developer Agent and Agent Configuration Room

## Product definition
Stockland has one in-product software-development agent and a configurable family of operational business agents. Both are reached through the existing Stockland ERP; they are not separate ERP products.

### A. Developer Agent — stays in Stockland Admin
The Developer Agent is the persistent engineering capability inside **Stockland Admin → Developer Agent**. It is allowed to change the ERP's source overlay in its isolated work branch, create modules and adapters, run approved code tools, build upgrades and apply an authorized release to the same installed ERP.

The Administrator can say:
- "Add a manufacturing module to this ERP."
- "Change the inventory dashboard and mobile layout."
- "Connect this supplier API; here is its OpenAPI file and sample JSON."
- "Add a new business line and make its accounting, stock and reporting work with Stockland."
- "Update the document reader to support this file format."

The Developer Agent must inspect the current product before editing. It must reuse the existing Stockland identity, permissions, master data, ledgers and domain services. It must deliver the complete requested feature—not a mockup, proposal-only, disabled feature flag or empty menu item.

### B. Operational agents — take part in actual ERP work
Specialists operate in the normal ERP shell and are assigned to business roles, screens, processes and events. They use tested capabilities, not code-editing tools. The operational plane never receives the Developer Agent's repository token or build tools.

### C. Agent Configuration Room — configures specialists
The Configuration Room is an Admin feature separate from the Developer Agent. Normal provider setup uses guided visual forms. Advanced operational-agent definitions and specialist overrides can still be maintained through validated JSON/JSON Schema; manual JSON is not required to connect the five standard specialists.

## Developer Agent lifecycle

| Stage | Agent responsibility | Required evidence |
|---|---|---|
| Understand | Inspect source package, installed module manifest, current branch and exact business workflow | Source hash and request/task ID |
| Design | Map impacted UI, domain, schema, permissions, events, reports and integrations | Change plan and compatibility notes |
| Implement | Create branch; write PHP/JS/CSS/JSON/schema/migration/tests/docs | Branch/commit and changed-file inventory |
| Verify | Run static, unit, functional, security, role/scope, concurrency and regression suites | Machine-readable test report; failed tests remain failed |
| Package | Produce the single integrated update with manifest and dependencies | ZIP, SHA-256, SBOM/dependency notices and build provenance |
| Stage | Install into disposable WordPress + MariaDB/MySQL; verify fresh install and current-install upgrade | Smoke, migration and health report |
| Release | Apply under the configured Admin release policy | Authenticated release receipt and prior artifact ID |
| Recover | Check health; rollback if verification fails | Rollback receipt and restored health status |

Normal changes should proceed without repeated owner pauses. The Developer Agent can repair failing code and rerun the pipeline within a bounded task budget. A pre-authorized policy can auto-apply low-risk, reversible changes. Explicit Owner/business approval remains for changes that can affect money, statutory payroll, access-control, approval behavior, irreversible data or production availability.

## Agent tools — constrained but capable
The developer plane needs real source-development functions:
- repository inspection, code search and path-safe file reads;
- branch and commit creation, patch application and diff review;
- dependency/license checks and pinned dependency installation;
- named PHP, JavaScript, CSS, JSON Schema, SQL migration and package checks;
- isolated WordPress + MariaDB/MySQL install/update tests with synthetic data;
- full affected-module regression, security scans, browser/mobile smoke where supported;
- artifact build, checksum, manifest, SBOM and provenance generation;
- staged upgrade, authorized install, post-update health and rollback.

Do not give the model an unrestricted production shell or arbitrary SQL. A controlled runner may use a limited shell/apply-patch implementation only inside its disposable workspace. All paths, commands, dependencies, network destinations, runtime limits and credentials are allowlisted by the host. The runner has no production database or business secrets.

The initial execution adapter should use a short-lived isolated CI runner connected to this workbench repository. The Admin page dispatches and tracks the job; it does not expose runner credentials to browser code. A future runner may replace GitHub Actions without changing the ERP Developer Agent contract.

## Configuration Room agent definition
Every operational agent has:
- stable ID, name, business purpose and domain owner;
- permitted user roles and server-derived branch/location scope;
- model/provider selection and fallback behavior;
- instructions and strict input/output JSON Schemas;
- allowed capability IDs and versions;
- approved retrieval/knowledge collections and filters;
- scheduled, event-driven or user-invoked triggers;
- specialist handoffs and supervisor routing;
- action tier A0–A4 and confirmation/approval behavior;
- timeout, retry, idempotency, rate/cost limit and retention;
- evaluation cases, active version, status and rollback version.

Room actions: create, duplicate, validate, simulate, evaluate, publish, pause, retire and restore. Configuration alone may assemble existing capabilities. It must not make a new API, device driver, financial calculation, database entity or business process exist by inventing a JSON entry.

## Future business expansion example: manufacturing
When the owner requests manufacturing, the Developer Agent creates a coherent Stockland module—not a placeholder or separate ERP—including as applicable:
- production orders, BOMs, routings and work centers;
- material reservation/issue, labor/operation capture and WIP;
- finished-goods receipt, scrap/quality exceptions and batch/lot traceability;
- garment size/color/variant and product-master integration;
- costing, inventory valuation, COGS, finance/GL integration;
- production planning, dashboard, permissions, audit and reports;
- imports, supplier/material linkages, migration, tests, upgrade and rollback.

Exact workflows and data definitions are determined from the business request and source documents. Do not pre-create fake operational data or screens before those requirements exist. The new module becomes part of the same Stockland one-pack and is then available to operational agents.

## Security and release boundaries
- Separate the Admin Developer Agent permission from all operational-agent permissions.
- Browser UI receives no repository token, provider secret or deployment credential.
- Runner credentials are short-lived and limited to this repository/branch/required CI actions.
- Build runner network egress is restricted to declared model/API, source/package registries and Git endpoints.
- Prompt-injected source files, API specs, documents and model patches are untrusted.
- Agent cannot change its own authorization policy, disable mandatory checks, merge around protected branch rules, or conceal failed tests.
- Install only a verified package with matching manifest, checksum, source lineage and rollback artifact.
- ERP functions continue working if the developer runner or AI provider is unavailable.
