# Stockland ERP 16.2.18 — Agent Workbench Codespaces setup

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Workspace branch:** `codespaces/agent-workbench-2026-12-03`  
**Application:** Stockland Ethiopia ERP 16.2.18  
**Scope:** disposable engineering and QA only

## Step 1 — create the Codespace

Open:

https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=codespaces%2Fagent-workbench-2026-12-03

Select the configured 2-core / 8-GB machine when available. Codespaces reads `.devcontainer/devcontainer.json`, builds the PHP 8.3 workspace and starts the private Docker Compose services.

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
2. downloads the exact master installer from the canonical 16.2.18 release if not already cached;
3. checks the published SHA-256, byte size, ZIP CRC, embedded application version, canonical source commit, 128-file manifest and every per-file SHA-256;
4. installs root device-kit dependencies and builds the existing camera/barcode/QR bundle;
5. runs the workbench static/security/contract suite and provider-neutral worker tests;
6. installs the optional local Codex CLI when available;
7. initializes the disposable WordPress site, installs the exact master installer, and runs the guarded 49-key baseline checks;
8. writes a local QA login file and setup receipt under the gitignored `build/verification/` directory.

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

## Pinned preview installer

The Codespaces preview is pinned to:

- Release: https://github.com/aistockland-web/Erp-version-16.1.89/releases/tag/stockland-erp-16.2.18-build-bc8074c224b3
- Source commit: `bc8074c224b3bd200b3dddaf63b5f491545f2289`
- Installer SHA-256: `cc534f7f5a02fc57432fabfac2fe264b7b27df60b10df55a75e4f64ffe98285d`
- Installer size: 2,316,009 bytes
- Embedded manifest: 128 payload file hashes

The installer file is downloaded to `build/source/`; its generated copy and all QA artifacts are gitignored. The source release ZIP is never modified.

**Important package distinction:** this is the canonical master installer for a disposable local preview. It is not an integrated agent upgrade package. The existing main-branch integrated builder still references the separate historical development snapshot in `config/source-package.json`; source adoption for integrated upgrades must be reconciled and tested as its own exact-source change. This Codespaces setup does not claim to build or publish a new integrated agent installer.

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
python3 scripts/qa/verify-codespaces-installer.py build/source/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip
```

Codex sign-in is performed interactively by the Owner. Do not put an API key or Codex session files in the repository.
