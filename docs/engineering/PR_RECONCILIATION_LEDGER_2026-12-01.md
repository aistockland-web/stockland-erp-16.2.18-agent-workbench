# Stockland ERP 16.2.18 Workbench — Pull Request Reconciliation

**Updated:** 3 December 2026  
**Purpose:** current workbench decision record. Historical PR numbers are retained for provenance; superseded architecture statements are not active deployment requirements.

## 1. Governing principles

One Stockland ERP 16.2.18 application; one authoritative WordPress/PHP and MySQL/MariaDB business system; two integrated agent planes; one deterministic additive upgrade pipeline. The product defines its own environment and capacity from measured business workload. Provider-specific infrastructure is not part of the ERP.

Daily POS remains Branch Manager upload/review/**RELEASE TO ERP**/exactly-once posting. Product Master and Receiving/New Arrival imports remain separate. Agents and workers cannot approve themselves or bypass existing domain services, role/location scope, audit, idempotency or maker/checker.

## 2. ERP source repository

The canonical ERP source is read by the workbench integrated-build workflow from delivery/stockland-full-erp-completion-2026-11-11. Each build resolves its exact branch commit and generates a fresh source installer. This source generation is distinct from the Owner-protected reference artifact and the final integrated agent upgrade.

The historical workbench ZIP SHA-256 22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6 is not the active integrated-build input.

## 3. Workbench PR history

| PR | Recorded outcome |
|---|---|
| #1 | Historical reference-kit and policy work; superseded architecture assets are not active deployment dependencies. |
| #2 | Older/conflicting integration work; superseded. |
| #3 | Optional external execution design. The current product direction retains provider-neutral interfaces and first-party execution instead of requiring a separate runtime. |
| #4 | Historical native PHP automation and integrated installer foundation. Its useful queue/domain patterns are carried forward in the current integrated branch. |
| #9 | Integrated runner/runtime predecessor; use the exact current branch and tests, not the PR number alone, as proof. |
| #11 | Claude-assisted Developer Agent runtime hardening. Retain path/egrss restrictions, atomic nonce replay protection, replaceable provider configuration and durable runtime improvements. This PR remains the active review branch for provider-neutral environment, first-party worker and white-label integration. |
| #12 | Mainline reconciliation of earlier runtime work. |
| #13 | Generated artifact from an earlier mainline commit; it did not by itself complete the Owner's environment or white-label requirements. |
| #14 | Separate optional Codespaces workspace PR. It is not the product runtime, deployment target or capacity definition. |

## 4. Current PR #11 adoption work

This branch is adding and testing:
- actual Developer Agent contract assertions for atomic callback nonce consumption, Owner-configured HTTPS provider egress and server-side secrets;
- the audited installation-local branding service and integrated builder overlay;
- editable ERP name, company name, tagline and logo in ERP Settings and the login/app/PWA shell;
- the ERP-owned PHP CLI queue worker and operations runbook;
- product-owned environment and capacity documentation;
- removal of obsolete provider-specific deployment/reference packages and fixed capacity-profile settings.

Exact-head CI and package build status must be read from the current PR and workflow run. A preceding commit's successful CI is not proof for a later head.

## 5. Package identity

Every integrated upgrade records:
- canonical source repository, branch, exact commit and newly generated source installer SHA-256;
- workbench overlay commit and builder version;
- source manifest and output per-file inventory;
- dependency inventory/SBOM and third-party notices;
- integrated ZIP SHA-256, build receipt and artifact identity;
- migration impact, fresh-install and existing-install upgrade results;
- tested rollback path.

The Owner-protected reference artifact is never rebuilt or overwritten. The product remains version 16.2.18 unless a separate Owner version decision is made.

## 6. Verification standard

Required exact-head checks include PHP 8.3/8.4 syntax and package verification, JS syntax/device bundle, dependency audit, Developer Agent security/contracts, operational agent contracts, worker lifecycle and retry/recovery, fresh-install/upgrade on disposable MySQL/MariaDB, branding permission/MIME/audit tests and source/output manifest integrity.

Report the exact run, commit and artifact. Do not infer completion from an open PR, an earlier commit's green run, a mocked service or the presence of tests in the repository. No merge, formal release or live production install occurs automatically.
