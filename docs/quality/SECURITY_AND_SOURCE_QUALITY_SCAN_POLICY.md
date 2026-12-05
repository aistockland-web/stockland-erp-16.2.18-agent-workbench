# Stockland ERP 16.2.18 — security and source-quality scan policy

This policy applies to the single Stockland ERP 16.2.18 product in this repository.

## Automated scanners

- **Semgrep 1.188.0** runs the public `p/security-audit` and `p/secrets` rulesets against first-party PHP, JavaScript, Python and supported text/configuration source. It uploads SARIF to GitHub code scanning. ERROR-severity findings fail the gate; lower severities are retained in the scan evidence for review and triage.
- **CodeQL Action v4** runs the `security-extended` query suite for JavaScript/TypeScript, Python and GitHub Actions workflow code.
- **PHP coverage:** GitHub CodeQL does not currently support PHP. PHP application security scanning is therefore performed by Semgrep, alongside the existing PHP syntax, runtime-contract, role/capability and disposable-install tests. Do not report the CodeQL job as PHP coverage.
- **Dependency checks:** the integrated installer workflow runs `npm audit --audit-level=high`; the pull-request dependency-review job rejects newly introduced high-severity dependency advisories. The repository currently has no Composer manifest/lockfile, so Composer SCA is not claimed.
- **Existing tests:** the existing static suite validates PHP and JavaScript syntax, shell/Python syntax, JSON schemas/contracts, capability registry, specialist profiles, Developer Agent sandbox boundaries, first-party worker, queue/lease rules, installer composition/provenance, and multimodal/provider contracts. The database matrix separately tests MariaDB 10.11 and MySQL 8.0 on PHP 8.3 and 8.4.

## Scan operation

Scans run on pull requests to `main`, pushes to `main`, weekly, and on manual dispatch. Semgrep is pinned to an explicit CLI version. CodeQL and dependency-review use maintained major/minor action references.

Generated build output, distribution archives, vendor directories and minified bundles are excluded from the source scan; first-party source, test harnesses and workflow definitions remain in scope.

## Acceptance boundaries

A green automated scan is evidence for the exact commit and scanner rules that ran. It is not an independent penetration test, a human code review, a provider live-session test, device/hardware acceptance, target-site browser acceptance or a production restore rehearsal. Those are recorded separately and must not be inferred from a green CI badge.

No credentials or production data may be placed in repository files, fixtures, scan artifacts or test logs.
