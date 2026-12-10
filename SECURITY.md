# Security policy

## Supported product and repository scope

Security reports are accepted for the current Stockland Ethiopia ERP 16.2.18 integrated product and the Agent Workbench code on the default `main` branch.

The workbench repository is an engineering and packaging repository. The ERP remains one integrated product; reports should identify whether an issue affects the installed ERP plugin, the in-product operational agents, the Developer Agent, a reference adapter, or engineering-only tooling.

## Reporting a vulnerability privately

Please do not publish an unpatched vulnerability, exploit details, credentials, personal data, or production records in a public issue or pull request.

Use the repository's [GitHub private vulnerability report form](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/security/advisories/new) when private vulnerability reporting is enabled by the Owner under **Settings → Code security and analysis**. Include:

- The affected version, commit, file or endpoint.
- A concise impact statement and the trust boundary involved.
- Minimal reproduction steps using synthetic data only.
- Any known preconditions and a proposed mitigation, if available.

If GitHub private vulnerability reporting is not enabled for the repository, contact the repository Owner through the established private project channel and request a private security-reporting route. Do not place sensitive proof-of-concept material in public comments.

## Credential and data handling

- Never submit API keys, provider tokens, webhook secrets, passwords, WordPress salts, session cookies, private SSH keys or production data.
- Replace credentials in examples with explicit nonfunctional placeholders.
- Rotate any real credential that may have been exposed; deleting a commit does not make an exposed credential safe again.
- Use disposable WordPress and database environments for verification. Do not use employee, payroll, customer, supplier, stock, payment or other production records in public reports.

## Scope and response

This policy covers vulnerabilities in the repository's code, build workflows, integrated installer generation, dependency supply chain and documented deployment artifacts. Third-party services and infrastructure should be reported to their respective maintainers.

Reports are triaged by the repository Owner. Acknowledgement, remediation, disclosure dates and release decisions are coordinated privately with the reporter. No fixed response-time or service-level commitment is implied by this policy.
