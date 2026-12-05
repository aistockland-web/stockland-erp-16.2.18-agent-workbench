# Stockland Ethiopia ERP 16.2.18 — Integrated Release Assurance

**Product:** Stockland Ethiopia ERP 16.2.18 — integrated Agent Workbench upgrade  
**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Reviewed main baseline:** `aa26ab663209852914d8e49eb6f35f31fef2e706`  
**Integration branch:** `fix/16.2.18-agent-security-and-workbench-2026-12-05`

## Existing build and installer evidence

The latest main-branch Agent Workbench workflow completed successfully for PHP 8.3 and PHP 8.4. The jobs run source/security contracts, package PHP lint, immutable source-installer provenance checks, and fresh-install/integrated-upgrade tests against disposable MariaDB 10.11 and MySQL 8.0 databases. The separate tested-installer publisher workflow also completed successfully.

The published integrated archive recorded SHA-256 `6c89c810aa4280e5c602c339a5333ae9f768d720517a861277986d932804b67a`. Its receipt verified the original 16.2.18 input installer hash `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`, archive CRC, embedded manifests and file hashes. The package is one additive Agent Workbench upgrade to the existing 16.2.18 ERP, not a second ERP product or a replacement base installer.

## Business workflow review

- **Orders and wholesale:** The canonical business regression scenarios and wholesale-precision E2E exercise purchase orders, receiving, quantity precision, Central Warehouse stock movements, sales flows and PLEDGER/general-ledger reconciliation using disposable synthetic records.
- **Inventory and stock ledger:** The ledger records movements with the source document and source-line identity inside a transaction/savepoint. It checks prior source-line use for idempotent replay, rejects conflicting replay data, and commits ledger entries and derived balances together.
- **Daily POS:** The regression suite exercises staging, validation, reconciliation and release/posting boundaries. The Branch Manager remains the final business release authority; the agent gateway does not grant approval power to a model.
- **Payroll:** The disposable payroll cycle checks frozen inputs, maker/checker separation, calculation, GL posting and payout/remittance workflow. The fixture uses explicitly synthetic rules, not Ethiopian statutory rates. Before live payroll, the Owner must configure an effective-dated Ethiopian rule bundle supported by official source evidence and independent review.
- **Audit chain:** Audit appends are serialized by a database advisory lock. Entries include the prior hash and canonical event data; verification checks sequence continuity and recomputed hashes. Existing legacy rows are read without rewriting their historical values.

## Agent Workbench and shared inbox

The integration brings five operational specialists into the same ERP product: Product Master, Warehouse & Inventory, Retail & POS, Procurement & Receiving, and Management Intelligence. Each has a separate role/capability assignment while using the same Stockland server-side gateway for role, branch/location, capability, action-tier, confirmation, rate-limit and audit enforcement.

The Owner-facing Agent Configuration Room manages the provider credential, model assignment per specialist, connection tests, registry revisions and theme choices. API credentials are encrypted server-side with AES-256-GCM and are not returned in public configuration responses. The optional OpenRouter free-tier adapter supports text and ERP tool calls; it does not claim image/document/audio/video/Realtime support. The existing multimodal primary provider path remains available for the shared floating inbox where the configured provider advertises the relevant modality.

The shared floating inbox is common across authorized ERP roles. Its existing intake and capture code covers file/document uploads, image capture, recorded audio/video, live camera frames and live voice sessions, with each modality gated by the selected provider's declared capabilities. This integration adds Escape-key closure, dialog semantics, attachment-name metadata, camera-stream release on close, and mobile dynamic-viewport/safe-area styling.

## Security and durable queue

Cloud-provider HTTP requests explicitly disable redirects and enable WordPress unsafe-destination rejection. Provider endpoints and credentials remain server-owned; model profiles do not expand the immutable capability catalog or user authority.

The durable MySQL queue retains conditional atomic job claims, unique idempotency keys, retry/backoff, registered PHP handlers and lease-token-fenced completion. The integration extends queue tick locks and running job leases and provides a lease-renewal callback to trusted handlers. Renewals are conditional on the current owner token, so a worker cannot extend a replacement worker's claim. The accompanying runtime harness tests active-owner renewal, foreign-token rejection, malformed IDs, non-running jobs and exact tick-lock ownership; the existing disposable-database queue integration remains part of the CI suite.

## Release execution and acceptance

CI validates the integrated archive, source provenance, static/security contracts, packaged PHP syntax, and disposable MariaDB/MySQL installation and upgrade paths. The live-site cutover remains an Owner-controlled release action performed after a site/database backup and target-host health checks. Target-browser and device acceptance should be completed in the intended authenticated ERP session using the generated installer. These acceptance activities are distinct from the automated build and database checks; this document does not claim that a live Stockland site has been modified or that a live provider credential was tested.

