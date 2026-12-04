# Stockland ERP 16.2.18 — Agent Workbench Codespaces setup

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Delivery branch:** `main` (after PR #15 is merged)  
**Application:** Stockland Ethiopia ERP 16.2.18  
**Scope:** disposable engineering and QA only; never production

## Gate before creating a Codespace

Do not create the Codespace while the integrated consolidation is still only a PR. First require:

1. PR #15 is merged into this repository's `main`.
2. Record the exact resulting `main` commit SHA.
3. The integrated build workflow on that exact `main` commit succeeds on PHP 8.3 and 8.4, with disposable MariaDB 10.11 and MySQL 8.0 install/upgrade lanes.
4. Download the integrated-upgrade artifact from that exact successful workflow run. Verify the artifact's SHA-256 sidecar, JSON receipt, embedded manifest, source commit, overlay commit, SBOM, ZIP CRC and per-file hashes.
5. Confirm the build receipt is not marked as production accepted. A CI build is a test artifact, not production authorization.

Open the Codespace only after the above checks are recorded. The Owner should create it interactively; this runbook does not create one.

## Create the disposable Codespace

Open the repository's `main` branch in Codespaces:

https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=main

Codespaces reads `.devcontainer/devcontainer.json`, builds the PHP 8.3 workspace and starts the private Docker Compose services. Use an available machine that can run the configured containers; this is an engineering environment, not an ERP production capacity specification.

Before Compose starts, `.devcontainer/initialize-host.sh` creates random local-only values in `.devcontainer/.env`:
- QA database password and database-root password;
- disposable WordPress QA administrator password;
- disposable agent bridge signing secret.

The file is chmod 0600 and ignored by Git. It never prints credential values. Do not copy values into commits, issues, screenshots or shared logs.

## Base preview bootstrap

The Dev Container runs:

```bash
bash scripts/qa/bootstrap-codespace.sh
```

The current bootstrap:
1. validates the Docker Compose definition and starts the isolated services;
2. downloads the exact canonical base Master Installer release if not already cached;
3. checks the published SHA-256, byte size, ZIP CRC, embedded application version, canonical source commit, 128-file manifest and every per-file SHA-256;
4. installs root device-kit dependencies and builds the existing camera/barcode/QR bundle;
5. runs the workbench static/security/contract suite and provider-neutral worker tests;
6. initializes the disposable WordPress site, installs the base Master Installer, and runs the guarded baseline checks;
7. writes a local QA login file and setup receipt under the gitignored `build/verification/` directory.

**Important:** this bootstrap is a base ERP preview. It does not currently download or install the integrated agent-upgrade artifact. Do not report it as integrated Codespaces verification.

## Integrated upgrade verification still required

After the successful `main` build artifact has been identified and its receipt and hashes have been checked, apply that exact integrated plugin-upgrade ZIP to the disposable WordPress site. Record:
- tested workbench `main` commit SHA;
- upstream canonical source commit SHA and generated base-installer SHA-256;
- integrated upgrade SHA-256 and artifact/run IDs;
- result of the upgrade application and plugin integrity checks;
- MariaDB 10.11 interactive run output;
- browser-driven UI smoke for sign-in, dashboard, Agent Configuration Room, specialist selector, chat, memory opt-in/off/delete, document upload/search, camera/barcode interfaces, and the relevant core ERP screens;
- screenshots at desktop, tablet and phone widths, browser console/network errors, and test receipts.

MySQL 8.0 is covered by CI because this Codespaces compose stack runs MariaDB. The CI and interactive results must both point to the exact tested commit; never infer MySQL success from a MariaDB Codespaces run.

The current PR workflow has disposable WordPress/domain E2E and PHP/JS contracts, but it does not run browser-driven UI smoke with screenshots. Until that separate browser evidence exists, mark browser UI smoke **NOT RUN**, not PASS.

## Environment

| Component | Configuration |
|---|---|
| Codespaces folder | `/workspaces/stockland-erp-16.2.18-agent-workbench` |
| PHP | 8.3 CLI with mysqli, PDO MySQL, cURL, DOM/XML, GD, intl, mbstring, ZIP and OPcache |
| Node | 22 |
| Python | 3.12 |
| Composer | Composer 2 |
| Containers | Docker Compose, Docker-outside-of-Docker |
| Local database | MariaDB 10.11, private Compose network |
| WordPress | PHP 8.3 Apache, private forwarded port 8080 |
| Persistent local QA state | Docker-managed named volumes, outside repository source paths |
| Codex | Optional local Codex CLI with project-local multi-agent configuration |

PHP 8.4 and MySQL 8.0 integration coverage remain in GitHub Actions.

## Pinned base preview installer

The base preview currently uses:
- Release: https://github.com/aistockland-web/Erp-version-16.1.89/releases/tag/stockland-erp-16.2.18-build-bc8074c224b3
- Source commit: `bc8074c224b3bd200b3dddaf63b5f491545f2289`
- Installer SHA-256: `cc534f7f5a02fc57432fabfac2fe264b7b27df60b10df55a75e4f64ffe98285d`
- Installer size: 2,316,009 bytes
- Embedded manifest: 128 payload file hashes

This is the base ERP installer only. It is not the integrated agent-upgrade ZIP. Never copy its hash into the integrated-upgrade receipt.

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
