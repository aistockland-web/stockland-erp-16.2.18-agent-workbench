# Developer Agent sandbox and change policy — Stockland ERP 16.2.18

**Applies to:** the Admin Developer Agent runner in this repository.  
**Task branch base:** upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30.  
**Execution:** one ephemeral CI job per task; synthetic source/build QA only.

## Boundaries

- The Developer Agent runs in a disposable CI job. It is not a resident process on the ERP web/database host and is not a service required for ordinary ERP operation.
- The runner has no production WordPress login, production database credentials, WP-CLI connection to live systems, HR/payroll vault key, live backup or business-file access. It must not connect to a production ERP.
- The model receives the task request and optional specification supplied by the authorized administrator. It must not receive secrets, live ERP exports, customer or employee records, payroll content or production transaction payloads.
- Repository source retrieval for the immutable base uses a separate read-only artifact credential in a dedicated workflow step. The credential is not passed to the model or browser.
- Repository write credentials are used only by the fixed runner to push an isolated task branch and open a PR. The runner must not merge PRs, change branch protection, write to the protected source branch or publish a production release.
- Model/API credentials are distinct from repository credentials. They are never passed to the model prompt or saved in source code.

## Fixed tool and file boundaries

The task agent may use only the runner's registered functions: list approved files, search approved text, read a bounded file, write/delete a bounded approved file, inspect the change summary and invoke the fixed QA command set.

Current engineering task budgets are:
- maximum file read/write size: 160 KB;
- maximum model tool rounds per task: 32;
- maximum file writes per task: 40;
- allowed checks: PHP lint, static/contract suite, device bundle + integrated build and the full fixed sequence;
- writable paths: integration/, config/, docs/, tests/ and scripts/qa/ subject to protected-file checks;
- protected paths include governing instructions, immutable source-package identity, CI workflow definitions, runner source, integrated builder, static-test entrypoint and mandatory contract tests;
- runtime/, build/, .git/, environment files, credential-bearing paths, ZIP installers and checksum artifacts are not model-editable paths.

The agent must not execute arbitrary shell, arbitrary HTTP, generic SQL, direct MySQL, unrestricted filesystem calls, role impersonation, permission changes or business-posting operations. Runner check commands are fixed in source; task text cannot supply command lines.

## Change flow

1. Stockland Admin submits a bounded request to the Developer Agent workflow.
2. The workflow validates the repository and integrated-upgrade branch, retrieves the Owner reference in a dedicated step and verifies both outer and inner SHA-256 values.
3. It creates an isolated agent/<task-id> branch from the integrated upgrade branch.
4. The agent inspects the current workbench, implements only approved source changes and adds tests/documentation as applicable.
5. The runner commits only approved source paths. Generated dependency lockfiles, device bundles and integrated build output are build inputs, not task source changes.
6. It runs the fixed static/build checks and builds STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip from the verified immutable source.
7. It verifies output checksum/receipt and opens a PR back to the integrated upgrade branch. CI then runs on that PR. A task that fails build or required tests must not publish a passing result or reviewed upgrade artifact.
8. Merge, installer release, live installation, activation, deployment, DNS changes and production data migration remain separate authorized actions.

## Business and security invariants

- WordPress/PHP/MySQL remains the only Stockland business system of record and role/location authority.
- Operational agents never receive Developer Agent source-editing tools.
- Neither the Developer Agent nor an operational specialist may create, approve or post Daily POS, Product Master, Receiving, stock movement, requisition, transfer, journal, payroll, payment or payout transactions.
- The assigned Branch Manager remains final and sole Daily POS release authority.
- Existing maker/checker, Warehouse Manager, Owner/Management, payroll ratification, audit and branch/location controls are not weakened.
- Generated patches remain untrusted until tests and PR review accept them. A failed check must be repaired or accurately reported, never suppressed to make a build green.

## Runtime and environment boundary

The hosted CI job is ephemeral engineering compute, not the ERP runtime, durable business queue or provider activation. Its CPU/RAM/time allocation is measured separately from production sizing and must not be copied into product capacity rules. The live ERP's environment is provisioned from measured Stockland workloads and the environment requirements document. No external runtime/provider is required for normal ERP operation.
