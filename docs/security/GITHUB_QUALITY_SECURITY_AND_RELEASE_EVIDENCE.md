# GitHub quality, security and release evidence

**Product:** Stockland Ethiopia ERP 16.2.18  
**Repository:** aistockland-web/stockland-erp-16.2.18-agent-workbench  
**Purpose:** repeatable engineering evidence for the one integrated ERP and Agent Workbench installer.

## What this repository checks

| Control | Where it runs | Evidence and scope |
|---|---|---|
| CodeQL security analysis | Pull requests, pushes to main, weekly schedule | JavaScript/TypeScript, Python and GitHub Actions security queries. CodeQL is not the PHP scanner for this repository. |
| Semgrep SAST and secret rules | Pull requests, pushes to main, weekly schedule | First-party PHP, JavaScript, Python and workflow source; SARIF plus JSON report. Blocking Semgrep errors fail the job. |
| Dependency Review | Pull requests | New dependency changes are rejected when GitHub reports high-severity or critical vulnerabilities. |
| npm audit | Integrated installer build and Developer Agent workflow | The locked Node device-tool dependency graph; high-severity findings fail the build. |
| OSV Scanner | Pull requests, pushes to main, weekly schedule | Known open-source dependency vulnerabilities from repository manifests and lockfiles; SARIF is uploaded to Code Scanning. |
| Trivy CLI | Pull requests, pushes to main, weekly schedule | Filesystem, dependency, secret and configuration scans; HIGH/CRITICAL findings fail the job unless the vulnerability is unfixed and the scanner is configured to ignore unfixed issues. |
| Gitleaks CLI | Pull requests, pushes to main, weekly schedule | Reachable Git history for accidentally committed secrets; report output redacts detected secret values. |
| zizmor | Pull requests, pushes to main, weekly schedule | GitHub Actions workflow security patterns, emitted as SARIF for Code Scanning. Findings require review; SARIF-format reporting does not itself make all findings a blocking gate. |
| actionlint | Pull requests, pushes to main, weekly schedule | Workflow syntax, action inputs/outputs and workflow expression checks. |
| ShellCheck | Pull requests, pushes to main, weekly schedule | Shell scripts at error severity. |
| OpenSSF Scorecard | Pull requests, pushes to main, weekly schedule | Repository supply-chain posture checks and a SARIF report. This is a posture assessment, not a certificate. |
| PHP and JavaScript syntax | Integrated installer build | Every PHP file in the packaged plugin is linted; packaged JavaScript files are checked by Node. |
| ERP integration and upgrade QA | Integrated installer build | Disposable WordPress ERP upgrade tests on MariaDB 10.11 and MySQL 8.0, with PHP 8.3 and 8.4 coverage and the repository's agent/business E2E suites. |
| SPDX SBOM | Integrated installer build | Syft generates an SPDX 2.3 JSON inventory from the exact integrated installer ZIP. The SBOM and its SHA-256 are attached to the tested candidate and published with the package. |
| Signed provenance and SBOM attestations | Successful push build on main | A dedicated job in the same integrated-installer workflow signs installer provenance and the SPDX SBOM attestation using Sigstore, then verifies both with GitHub CLI. |
| Artifact publication verification | Same-run main build workflow | A dependent least-privilege job checks installer/SBOM checksums and both attestations from the same workflow run before publishing the tested kit to dist/. No workflow_run cross-workflow trigger is used. |
| Published-package Codespaces check | Pushes that change dist/** on main | Runs the disposable WordPress/ERP bootstrap against the actual published integrated ZIP; it does not connect to production. |

### PHP analysis coverage

GitHub CodeQL does not currently provide a PHP query pack. PHP is covered here through Semgrep's PHP rules, PHP syntax linting, the package's runtime/contract tests and the disposable database integration runs. The CodeQL workflow is explicitly limited to the languages it supports in this repository; do not describe its result as a PHP CodeQL scan.

## Installer provenance and attestations

The tested candidate artifact contains:

- STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip
- The ZIP's SHA-256 sidecar.
- STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.SBOM.spdx.json
- The SBOM's SHA-256 sidecar.
- The exact-source build README and release test receipt.

The main-branch signing job creates two attestations for the installer ZIP: SLSA build provenance and an SPDX SBOM predicate. The attestation includes the artifact digest and links it to its source repository, commit and GitHub Actions workflow identity. GitHub stores the signed attestation and makes it discoverable under **Actions → Attestations**.

From a downloaded installer, verify the provenance with:

```bash
gh attestation verify STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip --repo aistockland-web/stockland-erp-16.2.18-agent-workbench
```

Verify the SPDX SBOM attestation with:

```bash
gh attestation verify STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip --repo aistockland-web/stockland-erp-16.2.18-agent-workbench --predicate-type https://spdx.dev/Document/v2.3
```

Verify the SBOM file against its sidecar with:

```bash
sha256sum -c STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.SBOM.spdx.json.sha256
```

An attestation is a cryptographically signed provenance/inventory claim, not a guarantee that software is vulnerability-free and not a general-purpose product or regulatory certification. Consumers should verify the signature and assess the scan results and their own acceptance policy.

## Dependabot update monitoring

The Dependabot configuration schedules weekly update checks for:

- npm dependencies in the repository root.
- GitHub Actions used by workflows.
- Docker dependencies in the Dev Container directory.

Dependabot update PRs are proposals. They must pass the same build, security and integration checks before they are merged. The configuration does not silently update the production ERP or live database.

## GitHub repository settings that still require an Owner action

Workflow files cannot switch all repository security features on by themselves. Review **Settings → Code security and analysis** and enable the available repository features:

1. **Secret scanning and push protection** — enable both where GitHub makes them available for this public repository. Gitleaks is the CI history scan; GitHub secret scanning/push protection is a separate repository-level control.
2. **Dependabot alerts and security updates** — enable alerts and security update PRs. The YAML configuration above controls scheduled version-update PRs; it does not prove alert settings are enabled.
3. **Branch ruleset for main** — require pull requests and the quality gates before merging. Suggested required checks are:
   - CodeQL · JavaScript · Python · GitHub Actions
   - Semgrep SAST · PHP · JavaScript · Python · secrets
   - Dependency review · new pull-request dependencies
   - CLI lint · GitHub Actions · shell
   - CLI secret scan · full Git history
   - Trivy CLI · dependencies · secrets · misconfiguration
   - OSV Scanner CLI · lockfile and dependency vulnerabilities
   - OpenSSF Scorecard · repository supply-chain posture
   - PHP 8.3 · immutable base · MariaDB/MySQL
   - PHP 8.4 · immutable base · MariaDB/MySQL
   - Dev Container · Compose · canonical installer · source contracts

The GitHub connection used for this code change can read repository content and Actions evidence but does not expose repository-settings/ruleset mutation. Therefore this document does not claim that the above Owner-level switches or main branch protection have already been enabled.

## Evidence retention and interpretation

Scanner workflows retain machine-readable SARIF reports as Actions artifacts for 30 days. The build candidate and SBOM are retained as workflow artifacts and the published package includes its checksum and receipt. GitHub's Code Scanning page is the consolidated place to review SARIF findings; the Actions run logs and artifacts preserve the underlying run evidence.

A green job means that particular configured check completed under its stated rules. It does not certify every business function, every hardware device, a live AI provider account, production deployment, legal compliance or the ERP's entire operating environment. The Owner's live-site and role-based browser acceptance remains a distinct release activity.
