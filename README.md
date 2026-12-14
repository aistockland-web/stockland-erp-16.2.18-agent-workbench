# Stockland ERP 16.2.18 — Agent Workbench

This repository is the engineering workbench for the existing Stockland Ethiopia ERP 16.2.18. It evolves one WordPress/PHP/MySQL ERP; it is not a replacement ERP, a second business-data store, or a provider-specific application.

The production installation is a separate live environment. The optional Codespaces workspace described here is disposable engineering and QA only.

## The two integrated agent planes

1. **ERP Developer Agent — Stockland Admin:** receives an authorized change request and optional API/OpenAPI, JSON Schema, configuration or sample files; inspects the selected source; implements real frontend/backend/domain changes in an isolated versioned task branch; runs the fixed QA/build pipeline; and prepares one integrated 16.2.18 upgrade package with its own manifest, SBOM, SHA-256, receipt and rollback instructions.
2. **Operational agents — inside the ERP:** assist the authorized user in current Stockland business processes through typed, permission-aware ERP capabilities. The intended domains include Product Master, Retail/POS, Central and User Warehouse Management, Receiving/New Arrival, wholesale, procurement, customers, accounting/AP/AR/GL/PLEDGER, HR/payroll, management intelligence, documents and reporting. When no external provider route is configured, a built-in rule-based text engine can answer selected read-only product, stock, POS-status, supplier, purchase-order, dashboard and document queries through the same permission-filtered ERP gateway. It makes no external network call and never creates or changes records. It is not a language model; attachments, images, camera, recorded audio and live voice need an optional provider that supports those modalities.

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
| `app/` | Clean generated Stockland ERP plugin tree from the verified integrated build; Git-ignored and provenance-marked |\n| `.devcontainer/` | Optional Codespaces engineering workspace |
| `.github/workflows/` | GitHub Actions build and verification workflows |
\n## Codespaces application folder\n\nThe browser Codespaces bootstrap materializes a clean root-level `app/` from `build/integrated-output/stockland-erp-agent/` after validating the immutable main-branch ERP 16.2.18 installer, integrated ZIP checksum and build receipts. The folder contains only the generated plugin tree and a `.stockland-generated-app.json` provenance manifest. Any previous `app/` directory is preserved as a backup under the ignored `build/verification/app-folder-backups/` path before replacement; it is not mixed into the new app. Interactive Codespaces bootstrap requires the workbench branch `main`. See [the clean app-folder guide](docs/engineering/CODESPACES_CLEAN_APP_FOLDER.md).\n
## Product, source and package identities

The Stockland application version remains **16.2.18**. A source package, a Codespaces preview installer and an integrated agent upgrade are different package identities; never copy one package hash onto another.

### Canonical ERP 16.2.18 installer used by the Codespaces preview

- Repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Branch: `main`
- Path: `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- Installer size: `2,334,839` bytes
- Installer SHA-256: `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`
- Machine-readable pin: `config/source-package.json`

The Codespaces bootstrap reads this exact immutable file from the checked-out repository, verifies the committed sidecar, ZIP CRC and all 128 manifest-listed source files, and installs it into the disposable WordPress volume. It does not download any installer from a different repository, branch, or release tag. The same immutable installer is then used as the only input to the additive integrated Agent Workbench builder.

### Integrated Agent Workbench upgrade

The integrated overlay is built from `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` using `config/source-package.json` and `scripts/build/build-integrated-agent-upgrade.py`. Its output is written to `build/integrated-output/` with a SHA-256 sidecar and a build receipt containing exact-anchor and packaged MCP protocol validation. Codespaces installs that newly built overlay over the same immutable base in the disposable WordPress site. The integrated overlay and the immutable source ZIP are distinct artifacts and each keeps its own checksum and provenance.

The setup does not copy or install a different `dist/` candidate in place of the freshly built output. GitHub Actions separately verifies the packaged installer across PHP 8.3/8.4 and MariaDB/MySQL test environments.

## Create and use the browser-based Codespace

[Open the Stockland ERP 16.2.18 Codespace on main](https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=main)

Create the Codespace in GitHub and choose **Open in browser**. Use the browser-based VS Code workspace. No local computer terminal, local Docker installation, manual port entry or local WordPress setup is required.

The repository Dev Container automatically builds the PHP 8.3, Node 22 and Python 3.12 toolchain and starts the isolated MariaDB/WordPress QA services. Its `postCreateCommand` automatically runs `scripts/qa/bootstrap-codespace.sh`. That bootstrap verifies the immutable in-repository ERP installer and all 128 manifest-listed files; installs the exact 16.2.18 base into disposable WordPress; runs the baseline checks; builds the integrated Agent Workbench upgrade from the same immutable source; validates the exact-anchor and packaged MCP receipts plus SHA-256; installs the fresh integrated upgrade; and verifies the installed ERP and agent runtime.

The web preview is configured to open automatically in the browser when it is ready. The database and WordPress services run inside the Codespace's isolated containers; the preview is not a local installation and does not connect to production.

The setup generates random QA-only database, WordPress-admin and agent-bridge secrets in `.devcontainer/.env`. The file is permission-restricted and gitignored. MariaDB and WordPress content live in Docker-managed named volumes. The execution sandbox is non-root, read-only except for ephemeral tmpfs, capped, and has no network, repository mount, database or credentials.

The disposable QA login is available as a file in the browser workspace explorer at `build/verification/wp-qa-login.txt` (file mode 0600). The setup receipt is `build/verification/codespaces-setup.json`. It records that the preview is disposable and that no production database, credential or business data was accessed.

The browser workspace includes all five operational specialists, the ERP Developer Agent, Agent Configuration Room, provider-neutral technology layer, capability registry, worker/queue, conversation memory, MCP integration, document library and observability. Model providers are optional. The ERP's ordinary business operations remain independent of external model providers.

### Included local toolchain and CI coverage

| Area | Codespaces workspace | GitHub Actions |
|---|---|---|
| PHP | 8.3 CLI with WordPress/database/XML/ZIP extensions | PHP 8.3 and 8.4 matrix |
| Node | Node.js 22 and npm | Node.js 22 |
| Python | Python 3.12 | Python 3.12 where required |
| Build | Composer, Git, GitHub CLI, Docker/Compose, shell and package tools | Exact source build, manifest, package and SBOM checks |
| Database | MariaDB 10.11 in a private Compose network | MariaDB 10.11 and MySQL 8.0 disposable services |
| WordPress | PHP 8.3 Apache preview, automatically opened in the browser | Fresh install/upgrade E2E |
| Browser/device | Existing CSS/device bundling and source contracts | Repository browser and packaged-plugin checks where defined |

PHP 8.4 and MySQL 8.0 are exercised by CI rather than running a second database stack continuously inside the two-core Codespace.

## Browser-first operation

The Codespace starts the disposable WordPress site, database, integrated ERP upgrade and QA checks automatically. For normal Owner/operator preview, work in the browser-based VS Code window and the ERP browser tab. No local terminal, local Docker, local PHP installation or manual port configuration is required.

The VS Code source editor, GitHub integration, repository files, test receipts and generated disposable QA login are available inside the browser workspace. The optional Codex CLI and integrated terminal are developer tools only; neither is required to start or use the browser preview. Never add API keys, provider secrets or session files to the repository.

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
