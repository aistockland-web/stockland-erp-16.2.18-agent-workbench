# Stockland ERP 16.2.18 — Agent Workbench

This repository is the engineering workbench for the existing Stockland Ethiopia ERP 16.2.18. It evolves one WordPress/PHP/MySQL ERP; it is not a replacement ERP, a second business-data store, or a provider-specific application.

The production installation is a separate live environment. The optional Codespaces workspace described here is disposable engineering and QA only.

## The two integrated agent planes

1. **ERP Developer Agent — Stockland Admin:** receives an authorized change request and optional API/OpenAPI, JSON Schema, configuration or sample files; inspects the selected source; implements real frontend/backend/domain changes in an isolated versioned task branch; runs the fixed QA/build pipeline; and prepares one integrated 16.2.18 upgrade package with its own manifest, SBOM, SHA-256, receipt and rollback instructions.
2. **Operational agents — inside the ERP:** assist the authorized user in current Stockland business processes through typed, permission-aware ERP capabilities. The intended domains include Product Master, Retail/POS, Central and User Warehouse Management, Receiving/New Arrival, wholesale, procurement, customers, accounting/AP/AR/GL/PLEDGER, HR/payroll, management intelligence, documents and reporting.

The **Agent Configuration Room** is the Owner-facing place to configure operational profiles, instructions, role audience, location scope, typed capabilities, knowledge, provider settings and policies. Creating a profile does not invent a missing business function: the Developer Agent builds and tests the reusable ERP capability first.

## Workbench map

| Path | Purpose |
|---|---|
| `integration/stockland-agent-bridge/` | PHP gateway, provider adapters, specialist panel, Developer Agent admin integration and native ERP automation |
| `config/` | Source identities, capability contracts, providers, device and Codespaces configuration |
| `runtime/core/` | Provider-neutral worker contracts and tests |
| `.agents/` and `.codex/` | Engineering-agent skills, local Codex configuration and role-specific agent definitions |
| `docs/architecture/` and `docs/plan/` | Architecture decisions and integrated delivery plan |
| `docs/acceptance/` | Developer-agent and business workflow acceptance requirements |
| `scripts/build/` | Deterministic additive plugin-upgrade builder |
| `scripts/qa/` | Static, contract, disposable WordPress and integration QA |
| `.devcontainer/` | Optional Codespaces engineering workspace |
| `.github/workflows/` | GitHub Actions build and verification workflows |

## Product, source and package identities

The Stockland application version remains **16.2.18**. A source package, a Codespaces preview installer and an integrated agent upgrade are different package identities; never copy one package hash onto another.

### Canonical 16.2.18 release used by the new Codespaces preview

- Repository: `aistockland-web/Erp-version-16.1.89`
- Release: [stockland-erp-16.2.18-build-bc8074c224b3](https://github.com/aistockland-web/Erp-version-16.1.89/releases/tag/stockland-erp-16.2.18-build-bc8074c224b3)
- Canonical source commit: `bc8074c224b3bd200b3dddaf63b5f491545f2289`
- Installer: `STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- Installer size: `2,316,009` bytes
- Installer SHA-256: `cc534f7f5a02fc57432fabfac2fe264b7b27df60b10df55a75e4f64ffe98285d`
- Embedded manifest: 128 file entries; ZIP CRC and per-file hashes are verified before the Codespaces preview installs it.
- Machine-readable pin: `config/codespaces-source.json`

This is the released **master installer** used for an isolated local preview. The Codespaces bootstrap downloads the published release asset and verifies the exact bytes and embedded source manifest before installing it into its disposable WordPress volume. It does not connect to or reinstall the live production site.

### Integrated agent/technology upgrade — sole delivery target

- Delivery repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Cumulative delivery branch: `main`
- Current consolidation review: [PR #15](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/15). Until it is merged and the resulting `main` head passes CI, the integrated delivery is a candidate, not a published release.
- Upstream business-source input: `aistockland-web/Erp-version-16.1.89`, branch `delivery/stockland-full-erp-completion-2026-11-11`. This is read as the canonical source checkout for exact-version builds; workbench development and delivery remain in this repository only.
- The build generates a fresh Master Installer from the exact upstream branch head at workflow start and records its exact commit, generated installer SHA-256, workbench overlay commit, package SHA-256, manifest, SBOM and receipt. The receipt is the authority for each artifact's provenance.
- The old in-repository `22b63464...` installer remains an unchanged historical development snapshot and is not the active integrated-build input.
- The Owner-protected reference remains separate and immutable: artifact `14764621822`, inner SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`, outer SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`. It is a reference/rollback identity, never a build output or overwrite target.

### Separate Codespaces base preview

The release pinned in `config/codespaces-source.json` (source commit `bc8074c224b3bd200b3dddaf63b5f491545f2289`) is the canonical **base ERP preview installer** only. It is not the integrated agent/technology upgrade. The Codespaces bootstrap currently installs this base preview and runs its baseline checks; it does not install the integrated-upgrade artifact. Do not use its SHA-256 as the upgrade's SHA-256.

The integrated CI workflow `.github/workflows/agent-workbench.yml` performs the integrated upgrade tests on disposable MariaDB 10.11 and MySQL 8.0 services under PHP 8.3/8.4. A future interactive Codespaces session must use the exact integrated artifact produced from the successful `main` workflow run, verify its receipt and hashes, install it only in the disposable WordPress environment, and record the tested `main` commit. Browser-driven UI smoke tests and screenshots are not currently provided by that workflow and must be completed separately before release acceptance.

## Create the configured Codespace — two steps

### Step 1 — Open the workbench Codespace

[Open the Stockland Agent Workbench on main in Codespaces](https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=main)

Do not create the Codespace until PR #15 is merged and the exact resulting `main` head has a successful integrated build. Then use one disposable Codespace on `main`; the repository Dev Container builds the PHP 8.3, Node 22 and Python 3.12 toolchain and starts isolated MariaDB/WordPress QA services. Select an available machine that can run the configured containers; the ERP does not impose a fixed production capacity profile.

The setup generates random QA-only database, WordPress-admin and agent-bridge secrets in `.devcontainer/.env`. The file is permission-restricted and gitignored. MariaDB and WordPress content live in Docker-managed named volumes, not in repository folders. Only the WordPress preview is forwarded, on **private port 8080**.

### Step 2 — Open the ready QA preview

The Dev Container runs `scripts/qa/bootstrap-codespace.sh`. It verifies the pinned release URL, installer SHA-256, ZIP integrity, embedded 16.2.18 source commit and every manifest-listed file, then installs that exact master ZIP in the disposable WordPress QA site and runs the guarded 49-key Core/Finance/legacy-HR baseline checks.

Open the **Ports** panel in Codespaces and open private port **8080**. The generated local QA login is stored at `build/verification/wp-qa-login.txt` (file mode 0600). It is a disposable Codespaces administrator, not a Stockland production user.

The setup receipt is `build/verification/codespaces-setup.json`. It explicitly records that this was a disposable preview and that no production database, credential or business data was accessed.

### Included local toolchain and CI coverage

| Area | Codespaces workspace | GitHub Actions |
|---|---|---|
| PHP | 8.3 CLI with WordPress/database/XML/ZIP extensions | PHP 8.3 and 8.4 matrix |
| Node | Node.js 22 and npm | Node.js 22 |
| Python | Python 3.12 | Python 3.12 where required |
| Build | Composer, Git, GitHub CLI, Docker/Compose, shell and package tools | Exact source build, manifest, package and SBOM checks |
| Database | MariaDB 10.11 in a private Compose network | MariaDB 10.11 and MySQL 8.0 disposable services |
| WordPress | PHP 8.3 Apache preview, private port 8080 | Fresh install/upgrade E2E |
| Browser/device | Existing CSS/device bundling and source contracts | No full browser-driven UI smoke or screenshot capture is currently in the integrated PR workflow; this remains a separate acceptance gate |

PHP 8.4 and MySQL 8.0 are exercised by CI rather than requiring a second database stack in Codespaces. The Codespaces bootstrap currently installs the base master installer only; the integrated agent-upgrade artifact must be fetched from the exact successful `main` build and installed/tested separately before claiming integrated interactive verification.

Useful commands from the workbench root:

```bash
git status --short --branch
git rev-parse HEAD
php -v
node -v
python3 --version
composer --version
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core
```

The local Codex CLI is installed as an optional engineering tool. The project-local `.codex/config.toml` defines the architect, PHP engineer, agent integration engineer, frontend/device engineer, security reviewer, QA/concurrency reviewer and documentation/governance reviewer. Complete Codex account sign-in yourself inside the Codespace; do not add API keys or session files to the repository.

## Production and business authority boundaries

- WordPress/PHP and the existing MySQL/MariaDB ERP remain the only Stockland system of record.
- The Codespaces WordPress database is synthetic and isolated. Never import a production database, backup, employee/payroll file, customer/supplier record, actual stock ledger or payment information.
- Never add production credentials, provider secrets, WordPress salts or real business data to the repository or Codespaces `.env`.
- Operational writes must use the existing Stockland domain services, current authenticated identity, role and branch/location checks, audit and idempotency controls.
- Agents cannot self-approve, bypass maker/checker or post business transactions on their own authority.
- Daily POS remains upload → validation → staging → reconciliation → Branch Manager review → Branch Manager **RELEASE TO ERP** → exactly-once posting. The assigned Branch Manager is the final and sole business release authority.
- Daily POS, Product Master catalog import and Receiving/New Arrival remain separate workflows.
- Payroll/legal implementation uses the Owner-supplied Ethiopian legal analysis and effective-dated evidence already in the project. Do not invent statutory values or reopen settled evidence requests.

## Capacity and provider independence

The ERP is a standalone system. Do not reintroduce the historical `full` / `standard` / `compact` capacity-profile decision, shared-host ceilings, fixed import limits or an assumed external scheduler/provider as universal ERP requirements. Capacity and safe execution budgets must be derived from actual system requirements and validated host/runtime capabilities. Optional model, device, connector and execution adapters must be replaceable; ordinary ERP business operations must remain available when they are unavailable.

The Oracle, n8n and Cloudflare examples under `deploy/` and `intake/reference/` remain reference material. They are not required ERP dependencies and the Codespaces workspace does not configure or connect them.

## Verification and release discipline

- Run the static and domain contract suite on every source change.
- Run fresh-install and upgrade verification on disposable MariaDB and MySQL environments for an integrated package.
- Verify the exact ZIP CRC, per-file manifest hashes, package SHA-256, source commit, SBOM, build receipt and rollback instructions.
- A green static test or local Codespaces preview is not evidence of live production deployment or full business acceptance.
- Do not overwrite the immutable release ZIP, rewrite its checksum or claim a new integrated upgrade until its exact-source pipeline and acceptance evidence exist.

See [the Codespaces setup and verification runbook](docs/engineering/CODESPACES_AGENT_WORKBENCH_SETUP_2026-12-03.md) for the complete setup path.
