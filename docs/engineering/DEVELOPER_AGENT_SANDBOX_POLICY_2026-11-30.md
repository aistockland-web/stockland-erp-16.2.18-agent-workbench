# Developer Agent sandbox and change policy — Stockland ERP 16.2.18

**Applies to:** the Admin Developer Agent runner in this repository.  
**Task branch base:** upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30.  
**Execution:** one ephemeral GitHub Actions job per task; synthetic source/build QA only.

## Boundaries

- The Developer Agent runs in a disposable GitHub-hosted Actions job. It is not a resident process on the ERP web host and is not a service required for ordinary ERP operation.
- The runner has no production WordPress login, production database credentials, WP-CLI connection, HR/payroll vault key, live backup or business-file access. It must not connect to a production ERP.
- The model receives the task request and the optional specification supplied by the authorized administrator. It must not receive secrets, live ERP exports, customer or employee records, payroll content, or production transaction payloads.
- Repository source retrieval for the immutable base uses the separate read-only Actions artifact token in a dedicated workflow step. That token is not passed to the model or browser.
- GitHub write credentials are used only by the fixed runner to push an isolated task branch and open a PR. The runner must not merge PRs, change branch protection, write to the certified source branch or publish a production release.
- The OpenAI model API key is a separate provider credential. Model inference may incur provider charges; it is not included in GitHub Actions runner compute.

## Fixed tool and file boundaries

The task agent may use only the runner's registered functions: list approved files, search approved text, read a bounded file, write/delete a bounded approved file, inspect the change summary and invoke the fixed QA command set.

Current engineering limits are:
- Maximum file read/write size: 160 KB.
- Maximum model tool rounds per task: 32.
- Maximum file writes per task: 40.
- Allowed checks: PHP lint, static/contract suite, device bundle + integrated build, and the full fixed sequence.
- Writable paths: integration/, config/, docs/, tests/ and scripts/qa/ subject to protected-file checks.
- Protected paths include the governing instructions, immutable source-package identity, CI workflow definitions, runner source, integrated builder, static-test entrypoint and existing mandatory contract tests.
- runtime/, build/, .git/, environment files, credential-bearing paths, ZIP installers and checksum artifacts are not model-editable paths.

The agent must not execute arbitrary shell, arbitrary HTTP, generic SQL, direct MySQL, unrestricted filesystem calls, role impersonation, permission changes or business-posting operations. The runner's check commands are fixed in source; task text cannot supply a command line.

## Change flow

1. The Admin page submits a bounded request to the fixed Developer Agent workflow.
2. The workflow checks the exact repository and integrated 16.2.18 upgrade branch, retrieves Owner artifact 14764621822 and verifies both outer and inner SHA-256 values.
3. It creates an isolated agent/<task-id> branch from the integrated upgrade branch.
4. The agent inspects the current workbench, implements only approved source changes, and adds tests/documentation as applicable.
5. The runner commits only approved source paths. Generated npm lockfiles, device bundles and integrated build output are build inputs, not task source changes.
6. It runs the exact fixed static/build checks and builds STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip from the immutable Owner source.
7. It verifies the output checksum/receipt and opens a PR back to the integrated upgrade branch. CI then runs on that PR. A task that fails build or required tests must not publish a passing result or a reviewed upgrade artifact.
8. Merge, installer release, live installation, activation, deployment, DNS changes and production data migration remain separate human/Owner-controlled actions.

## Business and security invariants

- WordPress/PHP/MySQL remains the only Stockland business system of record and role/location authority.
- Operational agents never receive Developer Agent source-editing tools.
- Neither the Developer Agent nor an operational specialist may create, approve or post Daily POS, Product Master, Receiving, stock movement, requisition, transfer, journal, payroll, payment or payout transactions.
- The assigned Branch Manager remains final and sole Daily POS release authority.
- Existing maker/checker, Warehouse Manager, Owner/Management, payroll ratification, audit and branch/location controls are not weakened.
- A generated patch is untrusted until tests and the PR review process accept it. A failed check must be repaired or reported as FAIL/BLOCKED, never suppressed to make a build green.

## Runtime limitations

The hosted Actions job is ephemeral compute, not a persistent agent platform, durable queue, scheduler or memory service. This policy does not assert fixed CPU/RAM guarantees for GitHub-hosted runners, a production model connection, or free model inference. No external runtime/provider is required for normal ERP operation.
