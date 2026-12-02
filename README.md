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
| `.devcontainer/` | Historical/disposable QA support; not a required ERP runtime or active workspace |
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

## ERP independence and execution architecture — Owner decision, 2 Dec 2026

Stockland ERP 16.2.18 is a standalone, self-contained product. Do not design it around one hosting provider, shared-host memory ceiling, external scheduler, cloud Worker, D1 database, AI provider, Codespaces environment or other external runtime. External integrations are optional, replaceable adapters; core ERP workflows must remain operational when any adapter or network provider is unavailable.

There is no mandatory `full` / `standard` / `compact` capacity profile and no Owner-approved fixed import row, file-size, PHP-memory or scheduler interval ceiling in this decision. Do not carry historical `Stockland_Capacity` profile settings or the old 510 MB hosting assumption into new functionality. Derive bounded execution controls from the deployed system's actual limits, workload and test evidence. Do not raise host limits blindly or claim a task runs independently of requests unless a real execution service has been deployed and verified.

The native WordPress/PHP/MySQL ERP remains the authoritative business system. Optional provider adapters may support AI inference, background execution or external connectors, but the absence of those adapters must not disable POS, inventory, accounting, HR/payroll or other ERP business operations. Do not provision provider resources or secrets without Owner-controlled configuration.

## Agent and technology architecture
- `docs/architecture/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md` defines provider-neutral execution contracts; its four engineering-role concepts are distinct from the in-ERP operational specialist profiles.
- `docs/engineering/DEVELOPER_AGENT_SANDBOX_POLICY_2026-11-30.md` defines the isolated GitHub Actions Developer Agent runner. It does not imply a permanently resident process or a local Codespaces dependency.
- The operational agent gateway, configuration room, capability registry, device adapters and developer surface must be reviewed as source → authenticated request → authorization → dispatch → existing ERP/domain service → response/audit → recovery, not just as UI or model configuration.
- The installable upgrade must contain only tested ERP-integrated components. Optional Cloudflare or other external source is excluded unless separately selected and verified.

## Integrated upgrade source and provenance
Every integrated installer CI run checks out the exact current `delivery/stockland-full-erp-completion-2026-11-11` source branch from `aistockland-web/Erp-version-16.1.89`, records its full commit SHA and runs the canonical repository's deterministic `scripts/release/build_master_installer.py` to create a fresh 16.2.18 source ZIP. The overlay builder then verifies that exact ZIP SHA-256 and records source repository, branch, source commit, generated source installer SHA-256, workbench overlay SHA, output SHA-256, manifest and receipt.

The committed `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` with SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6` is a historical development snapshot. It is retained unchanged for traceability only and is not the active build input.

The separate Owner reference artifact remains immutable:
- Artifact `14764621822`, run `45048006970`
- Inner installer SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`
- Outer Actions ZIP SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`

A newly generated 16.2.18 source installer or additive agent upgrade is never described as byte-identical to that Owner reference. All packages remain ERP 16.2.18; each distinct set of bytes receives its own SHA-256 and Actions artifact identity.

## Build and verification requirements
- Build from the exact canonical ERP source commit and record the exact workbench overlay commit.
- Validate source ZIP SHA-256 and CRC before extraction; reject duplicate/unsafe paths and symlinks; preserve the source bytes; verify plugin version, REST namespace, inner manifest, output inventory and ZIP CRC.
- Run PHP 8.3/8.4, JavaScript and Python syntax; dependency and security checks; capability/role/location tests; disposable WordPress plus MariaDB/MySQL upgrade E2E; and applicable existing ERP regression gates against the exact integrated output.
- Publish a reviewable branch/PR and a verifiable artifact receipt with distinct source, overlay, output and artifact hashes. Keep the PR Draft until exact-head checks pass. Never merge, create a formal release, install or deploy automatically.
- No real business transactions, production credentials, private HR or customer data in tests, logs, provider APIs or package artifacts.

## Latest engineering verification

The canonical ERP repository's current recorded delivery head is `bc8074c224b3bd200b3dddaf63b5f491545f2289`. Its master-installer WordPress verification run [#46727526333](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46727526333), security/runtime run [#46727526133](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46727526133) and supply-chain run [#46727526154](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46727526154) completed successfully on that checkout. Every new workbench build still resolves the delivery branch again and records the exact current commit; these historical run IDs are not reused as proof for a later source commit.

The earlier workbench integration run [#46853937456](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46853937456) passed its PHP 8.3/8.4 matrix and produced artifact #15590590974. That package was built from historical development source ZIP SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`; it is retained as historical build evidence and is not the active canonical-source upgrade.

The current hardening branch `fix/agent-runtime-hardening-2026-12-02` adds specialist-tier enforcement, request-scoped provider tool authorization, fail-closed attachment budgets, saved-specialist restoration, atomic callback nonce use, a host-allowlisted provider endpoint, credential-free QA subprocesses and exact canonical source provenance. The branch must complete exact-head Actions and disposable WP/DB package tests before any new package is described as verified. No live provider secret is present and no Developer Agent inference session has been represented as executed.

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
