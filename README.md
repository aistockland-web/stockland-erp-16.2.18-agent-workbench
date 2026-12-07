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

### Workbench integrated-upgrade source

The workbench also retains `config/source-package.json` and `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` as the earlier in-repository development snapshot (SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`). The current main-branch integrated build workflow still references that snapshot. It is **not** the same file as the December 1 canonical release above.

Do not describe a Codespaces preview as a newly built integrated agent upgrade. The integrated upgrade is a separate output from `scripts/build/build-integrated-agent-upgrade.py` and must have its own exact-source reconciliation, ZIP SHA-256, manifest, SBOM, receipt, MariaDB/MySQL install/upgrade tests and CI artifact. No new integrated agent upgrade is created by the Codespaces setup.

## Create the configured Codespace — two steps

### Step 1 — Open the workbench Codespace

[Create the Stockland Agent Workbench Codespace](https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=codespaces%2Fagent-workbench-2026-12-03)

Select the configured **2-core / 8-GB** machine when offered. Use one Codespace for this branch; the repository Dev Container builds the PHP 8.3, Node 22 and Python 3.12 engineering toolchain and starts the isolated MariaDB/WordPress QA services.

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
| Browser/device | Existing CSS/device bundling and source contracts | Repository browser and packaged-plugin checks where defined |

PHP 8.4 and MySQL 8.0 are exercised by CI rather than running a second database stack continuously inside the two-core Codespace.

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

See [GitHub quality, security and release evidence](docs/security/GITHUB_QUALITY_SECURITY_AND_RELEASE_EVIDENCE.md) for the scanner inventory, SPDX SBOM, signed installer attestations, verification commands and Owner-level GitHub security settings.
