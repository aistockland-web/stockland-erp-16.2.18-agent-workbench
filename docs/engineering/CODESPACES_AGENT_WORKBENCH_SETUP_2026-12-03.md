# Stockland ERP 16.2.18 — Agent Workbench Codespaces setup

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Branch:** `main`  
**Application:** Stockland Ethiopia ERP 16.2.18  
**Purpose:** disposable engineering and integrated-agent QA preview

## Create the browser-based Codespace

Open the Stockland ERP 16.2.18 Codespace on the canonical `main` branch:

https://github.com/codespaces/new?repo=aistockland-web%2Fstockland-erp-16.2.18-agent-workbench&ref=main

Create it in GitHub and choose **Open in browser**. Use the browser-based VS Code workspace. Do not prepare a local terminal, install local Docker, configure a local WordPress site or manually enter a forwarded address. GitHub Codespaces and the repository Dev Container handle the environment setup.

The initialization command automatically creates random QA-only credentials in `.devcontainer/.env`, permission-restricts the file and keeps it out of Git. Never copy those credentials into commits, issues, screenshots or shared logs.

## What the automatic bootstrap installs

When the browser Codespace is created, the Dev Container automatically runs `scripts/qa/bootstrap-codespace.sh` through its configured `postCreateCommand`. No user-entered terminal command is required.

The bootstrap performs the following work in the isolated Compose environment:

1. Starts or reuses the dedicated MariaDB, WordPress, WP-CLI and workspace services.
2. Verifies the immutable `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` from this repository against `config/source-package.json`, its committed SHA-256 sidecar, ZIP CRC and all 128 embedded manifest file hashes. No external legacy repository or release asset is downloaded.
3. Installs that exact master ERP into the disposable WordPress site and runs the baseline database checks.
4. Builds the integrated Agent Workbench overlay from the same immutable installer with `scripts/build/build-integrated-agent-upgrade.py`. It does not use a different branch or replace the source ZIP.
5. Verifies the fresh overlay's SHA-256 sidecar, build receipt, exact-anchor validation and packaged MCP protocol validation; installs it over the same ERP plugin; then runs `scripts/qa/verify-agent-plugin-install.php` to check the installed operational/developer agent planes, required REST routes and default provider-safe permissions.
6. Builds the device asset bundle and runs the workbench source, security-contract, sandbox and provider-neutral worker tests.
7. Writes a non-secret setup receipt to `build/verification/codespaces-setup.json` and a permission-restricted QA login file to `build/verification/wp-qa-login.txt`.

The receipt records the in-repository master installer identity, integrated package checksum, source commit, exact-anchor/MCP validations and successful disposable installation smoke test. It does not claim that production was installed or deployed.

## Open the ERP preview in the browser

The web preview is configured to open automatically when the WordPress service is ready. It runs inside the Codespace's private, isolated container environment; it is not a local installation and is not the live Stockland site.

The generated QA username and password are available as a file in the browser workspace explorer at `build/verification/wp-qa-login.txt`. The non-secret setup receipt is at `build/verification/codespaces-setup.json`. No manual port configuration or local terminal is needed.

The preview contains synthetic/disposable QA data only. It does not connect to production or contain live company records.

## Technology in the workspace

| Component | Configuration |
|---|---|
| PHP | 8.3 with MySQL, cURL, XML/DOM, GD, intl, mbstring and ZIP extensions |
| Node.js | 22 |
| Python | 3.12 |
| Database | MariaDB 10.11 in a private Docker-managed volume |
| Web application | WordPress PHP 8.3 Apache |
| WordPress preview | Automatically opened in the Codespaces browser |
| Containers | Docker Compose and Docker-outside-of-Docker |
| Engineering tools | GitHub CLI and configured editor extensions |
| Codex CLI | Optional; sign-in remains an explicit local action |

PHP 8.4 and MySQL 8.0 coverage are performed separately in GitHub Actions. The Codespaces environment is for interactive engineering and owner/operator preview checks, not for limiting the ERP's production runtime capacity.

## Audio, camera and external provider checks

The integrated floating assistant can expose only the modalities supported by the Owner-configured provider and model. CI tests use local/mock provider fixtures; they do not contain a real provider credential. For a live provider check in Codespaces, configure an authorized test provider in the ERP's Agent Configuration Room using a test credential stored server-side, not in source files.

Browser microphone and camera testing requires a secure browser context and explicit browser permission. Test with synthetic/non-production data only. A successful Codespaces startup does not, by itself, prove a real external provider account or a physical device has been commissioned.

## Safety boundaries

- Do not connect this Codespace to the live production database or WordPress site.
- Do not import production SQL, payroll/employee files, customers, suppliers, stock ledgers, payments or backups.
- Do not use production passwords, WordPress salts, provider secrets or customer data.
- Keep generated credentials and all build/QA receipts out of Git.
- The Codespaces preview is not a production deployment or a business approval.

## Useful commands

```bash
git status --short --branch
git rev-parse HEAD
php -v
node -v
python3 --version
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core
sha256sum -c dist/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip.sha256
unzip -tq dist/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip
```
