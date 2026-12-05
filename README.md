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

### Active immutable ERP source used by both the builder and Codespaces

- Repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Owning branch: `main`
- Commit containing the immutable installer: `d895285921900a25b4999da78c1d27ef80f4bd3b`
- Installer path: `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- Installer SHA-256: `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`
- Size: `2,334,839` bytes
- Embedded payload inventory: 128 files, verified against the committed source identity and original release manifest

The exact same committed ZIP is the immutable input for the integrated installer build and the disposable Codespaces preview. The machine-readable pin is `config/codespaces-source.json`; it must match `config/source-package.json` and the committed SHA-256 sidecar. Codespaces reads the ZIP from the workbench checkout; it does not download an installer from a historical repository or another branch.

The integrated Agent Workbench upgrade is a separate additive artifact produced from this immutable base. Its own output SHA-256, manifest, SBOM, build receipt and MariaDB/MySQL upgrade tests must be verified independently. A Codespaces base preview must not be described as a newly built integrated upgrade.

## Create the configured Codespace — two steps

### Step 1 — Open the workbench Codespace

[Create the Stockland Agent Workbench Codespace](https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=hardening%2F16.2.18-production-readiness-2026-12-06)

Choose a Codespaces machine with sufficient capacity for the expected concurrent engineering and QA workload. This development container does not impose a product-wide CPU, memory, storage or worker-capacity profile. Production sizing is established from measured ERP workload, peak concurrency, database contention, imports, automation and restore tests. Use one Codespace for this branch; the repository Dev Container builds the PHP 8.3, Node 22 and Python 3.12 engineering toolchain and starts isolated MariaDB/WordPress QA services.

The setup generates random QA-only database, WordPress-admin and agent-bridge secrets in `.devcontainer/.env`. The file is permission-restricted and gitignored. MariaDB and WordPress content live in Docker-managed named volumes, not in repository folders. Only the WordPress preview is forwarded, on **private port 8080**.

### Step 2 — Open the ready QA preview

The Dev Container runs `scripts/qa/bootstrap-codespace.sh`. It verifies and installs the immutable in-repository 16.2.18 source ZIP, completes the guarded 49-key Core/Finance/legacy-HR baseline, builds the deterministic integrated Agent Workbench upgrade from that same source, installs it over the existing `stockland-erp-app` plugin, and runs the installed-plugin, role, registry, queue-fencing, conversation, memory/MCP/observability, private-document and provider-connection integration suites. The final Codespaces receipt records both source and integrated-overlay hashes.

Open the **Ports** panel in Codespaces and open private port **8080**. The generated local QA login is stored at `build/verification/wp-qa-login.txt` (file mode 0600). It is a disposable Codespaces administrator, not a Stockland production user.

The setup receipt is `build/verification/codespaces-setup.json`. It explicitly records that this was a disposable preview and that no production database, credential or business data was accessed. The integrated build output and checksum are in `build/integrated-output/`; the WordPress preview runs the integrated package rather than the immutable baseline alone.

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


## Real-browser acceptance in Codespaces

The Dev Container runs the integrated Agent Workbench overlay and its automated integration suites before manual review. Use the [Codespaces browser acceptance checklist](docs/engineering/CODESPACES_BROWSER_ACCEPTANCE_CHECKLIST_2026-12-06.md) on private port 8080 for real browser rendering, responsive layouts, role-scoped workflows and device permissions. Use synthetic QA records only.
