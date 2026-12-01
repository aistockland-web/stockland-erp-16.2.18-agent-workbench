# Branch technology adoption register — 30 November 2026

## Purpose

This register records the branch-by-branch review for integrating the newest agent and technology work into the Stockland ERP 16.2.18 upgrade. It is a selection/provenance record, not a merge approval or production release record.

**Target repository:** aistockland-web/stockland-erp-16.2.18-agent-workbench  
**Target branch:** upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30  
**Protected product identity:** Stockland Ethiopia ERP 16.2.18  
**Immutable Owner installer:** Actions artifact 14764621822  
**Inner installer SHA-256:** 54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601  
**Outer artifact SHA-256:** 051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879

## Branches reviewed

| Source | Reviewed reference | Best use | Decision |
|---|---|---|---|
| work/agent-native-integration | 5f6fdbd386d28066dbbd3ee3f6529241d8cfa60c at initial integration review | Operational agent gateway/provider, specialist selector and conversation isolation, Owner Configuration Room, Admin Developer Agent, Codex engineering roles, device kit, schema/defaults and static contracts | Adopted as the ERP-native implementation foundation in the integrated upgrade. The original branch remains unchanged. |
| infra/stockland-intelligent-technology-layer-2026-11-29 in aistockland-web/Erp-version-16.1.89 | Source PR #164 head 0b9303493db1e83b112de88cbfd9fc408515c99d | Signed WordPress bridge, HMAC/replay/idempotency design, document-intake contract, branch-scoped aggregate reporting and Worker security tests | Preserved as reference intake only. Its Cloudflare Worker, D1 and signed external read bridge are not included in the InfinityFree installer. |
| reconcile/server-side-agent-runtime-2026-11-30 | Provider-neutral design blob ac4509ff908b2edf16881a2b31e4fa9b3d3e5832; branch head bf748d80990e0304db3757445b44a1ff0a136104 at review | Provider-neutral scheduler/event/task/worker/agent/memory/security/recovery architecture and incoming-PR reconciliation | Architecture adopted into docs/architecture. The older reconcile branch's separate runtime/core transport follow-up is not represented as code in this upgrade. PR #3 remains a separate draft documentation PR. |
| feat/server-side-agent-workbench-2026-11-30 | Head 906859b346bcdf0238d281c965a9031cf5e37608 at review | Earlier docs, Codex/devcontainer and Oracle/n8n reference material | Reviewed for useful policy context. Not selected as canonical installer source because its earlier ZIP/package lineage included a different 7164/de7 artifact identity and provider-specific deployment assumptions. |
| upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30 | Head 1257f757d0a9b7526ef1d0a5bc8921d70454b201 at intake review | Exact Owner-source builder, in-product bridge and admin agent, companion Worker source, SBOM/manifest/rollback/owner configuration, disposable install/upgrade test harness | This remains the integration and verification branch. The branch was extended with branch intake records and Developer Agent/CI alignment in the current work session. |

The references above are immutable review points. A moving branch may since have advanced; current artifact and CI claims must use the exact commit under review.

## Adopted product components

### ERP operational agents

The existing integration foundation provides an ERP-native PHP gateway/provider, specialist discovery/authorization, specialist-specific conversation history, a role-filtered chat panel and an Owner/Management configuration surface. Five currently registered operational profiles are present:

- General assistant
- Product Catalog assistant
- Inventory and Warehouse assistant
- Retail and Daily POS assistant
- Management Intelligence assistant

These profiles are restricted to current A0/A1 read, explanation, preview or non-posting draft capabilities. They do not grant access by themselves; the gateway re-checks the live Stockland user role and current capability/route permissions. The configuration room is not evidence of full specialist orchestration or active model execution.

The integration also includes the Admin Developer Agent UI, isolated Actions runner, provider schema, Codex engineering-role files and camera/barcode/QR device assets. Hardware and live model acceptance remain separate from source/package checks.

### External Cloudflare bridge/runtime — reference only

The previous signed bridge and Cloudflare Worker source remain preserved under `intake/reference/cloudflare-worker/`. They are not copied into the plugin, are not provisioned and are not deployed. The current InfinityFree target has no D1, Workflow, external HMAC service identity or external report-read runtime dependency.

### Native PHP server scheduler and event triggers — selected runtime

The installer builder copies `class-stockland-server-automation.php` into the existing WordPress plugin and registers it in the existing bootstrap. The component:

- evaluates a 15-minute due interval inside a real WordPress/ERP PHP request only;
- uses a conditional MySQL upsert against the existing WordPress options table for the short scheduler lock, and releases only its matching token;
- records current PHP memory measurements and skips housekeeping when peak usage reaches 82% of a finite PHP `memory_limit`;
- maintains a small event metadata ring (maximum 25 entries) and code-registered internal PHP hooks;
- emits Daily POS staged, Daily POS released (only on verified `POSTED`), Product Master staged and Product Master imported (only on `POSTED`) events after the existing import controller's transaction;
- preserves 50-row Daily POS and 100-row Product Master per-request chunks; and
- grants no approval, release, receiving, stock-movement, journal, payroll-finalization or payment authority.

This is request-driven server-side PHP, not a resident cron daemon. It cannot run while the host receives no requests. There is no browser timer, WP-Cron loopback, self-HTTP request, shell loop, WP-CLI requirement, Oracle VM, Docker, n8n, Cloudflare Worker/D1 or external scheduler dependency in the installer.
## Provider-neutral technology adopted as design

The provider-neutral architecture is copied to docs/architecture/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md. It establishes that:

- WordPress/PHP/MySQL remains the only ERP system of record, identity/permission authority, ledger and audit history.
- The current InfinityFree 16.2.18 deployment intentionally keeps schedules and triggers inside bounded server-side PHP requests. The provider-neutral external execution-plane pattern remains a future hosting option, not a product dependency or installed service for this upgrade.
- The execution plane is provider-neutral. Cloudflare, Oracle, n8n, a named VM, a particular queue or an LLM is not a required ERP dependency.
- Four engineering-agent profiles (Explorer, Implementer, QA, Reviewer) are logically distinct from the five in-ERP operational specialist profiles.
- Tasks/events require durable state, signed minimal envelopes, idempotent at-least-once handling, claim/lease/recovery, current permission checks and auditable receipts.
- Memory must remain separate from transaction truth; sensitive HR/payroll/customer/supplier data and credentials must not be placed in unrestricted model memory or vector indexes.
- The architecture does not claim these future runtime services are implemented, provisioned or deployed.

The approximately 510 MB available ERP-host memory figure is treated as an Owner-provided design constraint, not as a benchmark measured by this branch.

## Deferred / not yet accepted

The following are deliberately not represented as operational in this integrated slice:

1. External Worker inventory-summary dispatch. The source technology branch's route/contract and migration are retained under `intake/reference/cloudflare-worker/`; they are not installed or enabled in the InfinityFree ERP. Existing in-product inventory reads continue to use the ERP's own permissions and domain services.
2. Document intake execution. Gmail/Drive connectors, OAuth, destination UI, encrypted private storage, key management, recovery, audit identity/hash persistence and end-to-end parsing are not configured.
3. Provider-neutral durable task/outbox/lease/worker supervisor, scheduler adapters, event sources, task reconciliation and dead-letter/recovery.
4. Four engineering agents running as supervised backend services. Codex role definitions and the architecture are not four production workers.
5. Persistent compact memory, curated knowledge connectors, ACL-aware retrieval and deletion/retention.
6. Full MCP tool lifecycle, live evaluation centre, model-provider credential provisioning and production observability.
7. External Worker/bridge provisioning, Cloudflare resources/secrets, and deployment; all remain out of the current shared-host installer scope.
8. Interactive provider, camera/barcode hardware, browser, performance/load, independent security, host backup/restore and production acceptance.

An architecture, configuration entry, source file or static test is not treated as proof that a deferred capability works.

## Rejected as canonical source inputs

- The older 16.2.18-looking ZIP copies with de7b... and 7164ff... digests are not substitutes for artifact 14764621822.
- The 16.2.13 local intake/QC receipt is not evidence for product 16.2.18.
- Oracle Compose, n8n/Gmail starter workflows and mutable latest-tag containers are not required deployment dependencies.
- Provider-specific Worker inventory/document-intake routes are not packaged as runtime components.
- No wholesale merge of source ERP PRs #164, #165, #167, #153, #152, #150, #149 or #145 is implied. The HR/payroll PRs #165/#167 are overlapping and divergent candidates; POS/requisition PR #153 remains a separate regression-test source. They need their own exact diff/CI review before adoption.

## Developer Agent build alignment

The Admin Developer Agent dispatch target and runner are being aligned with this integrated branch:

- Owner task PR base: upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30
- Source artifact retrieval: aistockland-web/Erp-version-16.1.89 / Actions artifact 14764621822
- Required outer/inner digest checks: the values recorded at the top of this document
- Builder: scripts/build/build-integrated-agent-upgrade.py
- Distinct output: STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip
- Build output includes an embedded component manifest, lockfile-derived SBOM, Owner configuration guide, rollback note, checksum sidecar and build receipt.

The read-only artifact token is a repository secret used only by the workflow source-retrieval step. It is not passed to the model or browser. The model API key remains a separately billed provider requirement. Workflow dispatch is not active until the workflow exists on the repository default branch and the Owner-configured secrets/permissions are present.

## Integrity and boundary

- The certified 16.2.18 source installer bytes remain read-only input. The integrated ZIP has a new identity and checksum.
- No source repository branch, main branch, Owner artifact or protected baseline is modified by this adoption record.
- No live ERP database/site, production secret, Gmail mailbox, Drive folder, Cloudflare resource, DNS entry or model provider was accessed or provisioned.
- No PR is merged, no formal release is created and no production installation/deployment is performed by branch intake.

## Verification state — latest native-PHP exact-head evidence

This register records source-contract CI only, not installer acceptance.

- Latest exact branch head: `f77125bc7c04577e8cd121bc4d54b1698ece4e29`.
- [GitHub Actions run #46429582842](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46429582842) completed SUCCESS on that exact head; both PHP 8.3 and PHP 8.4 jobs completed successfully.
- Root npm install/audit and device bundle: PASS.
- PHP lint/Python syntax, operational-agent and Developer-Agent contracts, integrated installer source contracts, native PHP scheduler/event source contracts and the executable PHP scheduler harness: PASS. The exact logs contain `INTEGRATED AGENT UPGRADE CONTRACT PASS` and `NATIVE SERVER AUTOMATION RUNTIME HARNESS PASS`.
- The run's Owner artifact retrieval set `ready=false` because `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` is absent from repository Actions secrets. The workflow deliberately refuses the old `de7b...` and `7164...` packages.
- Integrated installer build, packaged-plugin PHP lint, MariaDB 10.11/MySQL 8.0 install-upgrade tests, final ZIP CRC/inventory verification and artifact upload: **SKIPPED / NOT RUN**. No integrated upgrade ZIP was produced.
- The source harness verifies request-driven scheduler interval/lock ownership, event allow-listing, bounded metadata retention and settings-only status access. It is not a full WordPress database-concurrency test or live-host schedule test.
- Operational conversation context remains user-scoped and bounded (up to 20 messages, nominal 24-hour expiry); it is not shared persistent business memory. Curated shared knowledge memory and durable operational task/outbox processing remain unimplemented/deferred.
- No live ERP, production database, Owner secret, Cloudflare resource, Oracle VM or n8n service was provisioned. No PR merged and no live deployment performed.

Configure the Owner-controlled read-only Actions secret for artifact `14764621822`, then rerun CI to complete the source-dependent build and disposable database gates. The outer and inner hashes must match `config/source-package.json`; never substitute `de7b...` or `7164...`.