# ADR-0003 — Owner lifts the engineering freeze for directed sessions

Date: 7 Dec 2026. Decision by: the Owner.

## Decision
The Owner has trusted Claude with full repository read and write access and asks that no repository rule prohibit it from reading, writing, fixing, building or improving any part of the ERP. The freeze on `Erp-version-16.1.89` and on the base installer bytes is lifted for Owner-directed engineering sessions.

## What changes
- ERP source, the stock ledger, accounting, payroll and audit-chain code may be edited directly, on any branch, by PR.
- The base installer may be rebuilt from edited ERP source in CI; the new SHA-256 is recorded in `config/source-package.json` in the same PR.

## What does not change, and why
- CI gates, audit-chain verification, secret scanning and disposable-database tests still run. They detect defects in the product; every change to the audit chain or ledger touches records the Owner relies on for legal and tax reporting.
- The production Developer Agent guardrails (no production shell, arbitrary SQL or secrets) stay. They protect the Owner's live data from a model running unattended inside a customer's ERP, a different situation from a directed engineering session.
- Repository secrets, tokens and keys are never committed or printed. Access already granted is used where the session is permitted to use it; credentials are not copied into files.
- Limits imposed by the Claude session or platform itself (for example the GitHub Release 403) are outside the repository and cannot be lifted by a repository rule.
