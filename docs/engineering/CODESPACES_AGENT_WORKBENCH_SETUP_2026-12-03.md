# Stockland ERP 16.2.18 — Agent Workbench Codespaces setup

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Workspace branch:** `hardening/16.2.18-production-readiness-2026-12-06`  
**Application:** Stockland Ethiopia ERP 16.2.18  
**Scope:** disposable engineering and QA only

## Step 1 — create the Codespace

Open:

https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=hardening%2F16.2.18-production-readiness-2026-12-06

Choose a Codespaces machine appropriate for the expected engineering and QA workload. The repository does not impose a fixed CPU or memory profile; production ERP capacity is measured against real business workload and peak concurrency. Codespaces reads `.devcontainer/devcontainer.json`, builds the PHP 8.3 workspace and starts the private Docker Compose services.

Before Compose starts, `.devcontainer/initialize-host.sh` creates random local-only values in `.devcontainer/.env`:
- QA database password and database-root password;
- disposable WordPress QA administrator password;
- disposable agent bridge signing secret.

The file is chmod 0600 and ignored by Git. It never prints credential values. Do not copy values into commits, issues, screenshots or shared logs.

## Step 2 — open the configured ERP preview

The Dev Container runs:

```bash
bash scripts/qa/bootstrap-codespace.sh
```

The bootstrap:
1. validates the Docker Compose definition and starts the isolated services;
2. reads the immutable ERP installer directly from `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` in this active repository;
3. cross-checks `config/codespaces-source.json` against `config/source-package.json` and the committed SHA-256 sidecar, then checks ZIP CRC, embedded 16.2.18 application version, 128-file manifest and every per-file SHA-256;
4. installs root device-kit dependencies and builds the existing camera/barcode/QR bundle;
5. runs the workbench static/security/contract suite and provider-neutral worker tests;
6. installs the optional local Codex CLI when available;
7. installs the immutable master installer into the disposable WordPress site and completes its 49-key Core/Finance/legacy-HR baseline;
8. runs the deterministic integrated installer builder used in GitHub Actions, with the exact source ZIP SHA, source commit and `main` input branch;
9. applies the generated `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip` into the existing `stockland-erp-app` plugin directory and runs the installed-plugin, role, registry, queue-fencing, conversation, memory/MCP/observability, private-document and provider-settings integration suites;
10. writes a local QA login file plus source and integrated-overlay SHA/build-receipt evidence under the gitignored `build/verification/` directory.

Open the Codespaces **Ports** panel and open **8080**. Port visibility is configured as private. The local login is in `build/verification/wp-qa-login.txt`; the setup record is `build/verification/codespaces-setup.json`.

## Environment

| Component | Configuration |
|---|---|
| Codespaces folder | `/workspaces/stockland-erp-16.2.18-agent-workbench` |
| PHP | 8.3 CLI with mysqli, PDO MySQL, cURL, DOM/XML, GD, intl, mbstring, ZIP and OPcache |
| Node | 22 |
| Python | 3.12 |
| Composer | Composer 2 |
| GitHub | GitHub CLI and GitHub Pull Requests/Actions extensions |
| Containers | Docker Compose, Docker-outside-of-Docker |
| Local database | MariaDB 10.11, not exposed on a forwarded host port |
| WordPress | PHP 8.3 Apache, private forwarded port 8080 |
| Persistent local QA state | Docker-managed named volumes, outside repository source paths |
| Codex | Optional local Codex CLI with project-local multi-agent configuration |

PHP 8.4 and MySQL 8.0 integration coverage remain in GitHub Actions. This keeps the interactive Codespace within the selected two-core profile.

## Immutable installer input

The Codespaces preview and integrated Agent Workbench builder use exactly the same active-repository source file:

- Repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Owning branch: `main`
- Commit containing the immutable installer: `d895285921900a25b4999da78c1d27ef80f4bd3b`
- Repository path: `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- SHA-256: `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`
- Size: `2,334,839` bytes
- Payload manifest: 128 files, verified against the embedded original release manifest

The machine-readable pin is `config/codespaces-source.json`. The verifier compares this configuration with `config/source-package.json` and its committed SHA-256 sidecar. No historical project repository, release download URL or external source installer is used by Codespaces. The immutable ZIP and its embedded release lineage are never rewritten.

The integrated Agent Workbench package remains a separate additive output generated from this exact base. Its archive must have its own SHA-256, embedded manifest, SBOM, receipt and install/upgrade test evidence; the Codespaces preview alone is not that integrated package.

## Safety

- Never connect this Codespace to the live production database or production WordPress site.
- Never import production SQL, employee/payroll files, customer/supplier records, real stock ledgers, payments or backups.
- Never use production passwords, WordPress salts, provider API keys or repository credentials in QA.
- MariaDB and WordPress storage use Docker-managed QA volumes; do not mount `runtime/` or a production backup into them.
- The baseline QA scripts accept only the original CI database identity (`wordpress` at loopback) or the explicit Codespaces identity (`stockland_qa` at `db:3306`) with both disposable markers set. Other database names/hosts are refused.
- Codespaces is not the ERP runtime, a production deployment, a provider activation or a business approval.

## Useful commands

```bash
git status --short --branch
git rev-parse HEAD
php -v
node -v
python3 --version
composer --version
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core
python3 scripts/qa/verify-codespaces-installer.py installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip
```

Codex sign-in is performed interactively by the Owner. Do not put an API key or Codex session files in the repository.


## Integrated preview artifact

The disposable browser preview is the **integrated Agent Workbench upgrade**, not only the immutable baseline. The builder writes:

- `build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip`
- Matching `.sha256` sidecar and `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json`
- Final combined setup receipt at `build/verification/codespaces-setup.json`

The receipt records the immutable source ZIP SHA-256, integrated overlay SHA-256/size and successful installation/integration checks. It contains no passwords, API keys or business data. The installed plugin folder remains `stockland-erp-app` within the same disposable WordPress site.


## Manual browser acceptance

After the automated Codespaces setup receipt reports the integrated overlay installed, open private forwarded port 8080 and follow [CODESPACES_BROWSER_ACCEPTANCE_CHECKLIST_2026-12-06.md](CODESPACES_BROWSER_ACCEPTANCE_CHECKLIST_2026-12-06.md). Automated server-side integration tests do not replace real desktop/mobile browser rendering or device permission checks. Use synthetic records only.
