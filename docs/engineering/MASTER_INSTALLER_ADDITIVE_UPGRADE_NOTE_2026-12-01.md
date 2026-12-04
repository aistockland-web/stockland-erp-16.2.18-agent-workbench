# Stockland ERP 16.2.18 — Master Installer and additive upgrade note

**Updated:** 4 December 2026  
**Scope:** Workbench engineering, exact-source build provenance and additive installer governance  
**Status:** Engineering record; not a production installation, formal release or Owner acceptance

## Product and delivery identity

There is one product: Stockland Ethiopia ERP 16.2.18. The sole development and cumulative delivery target is:

- Repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Delivery branch: `main`
- Current consolidation PR: [#15](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/15)

All workbench code, agent runtime, technology layer, installer overlay, QA and final package changes belong in that repository. Do not use `Erp-version-16.1.89` as a workbench or product delivery target.

## Canonical ERP source and generated package provenance

The canonical business source checkout is read from:

- Source repository: `aistockland-web/Erp-version-16.1.89`
- Source branch: `delivery/stockland-full-erp-completion-2026-11-11`

For each integrated build, the workflow resolves the exact branch head and generates a fresh Stockland ERP 16.2.18 Master Installer from that exact checkout. The integrated builder then verifies the generated source ZIP's SHA-256, applies the additive workbench overlay in a disposable build directory, and records:
- exact canonical source commit and branch;
- generated source Master Installer SHA-256 and byte size;
- exact workbench branch and commit;
- integrated upgrade ZIP SHA-256 and byte size;
- embedded file manifest, SBOM and build receipt.

The receipt and embedded manifest are the authoritative provenance for each build. Do not reuse a prior run's source commit or ZIP checksum in a later package's README or installer label.

## Historical and Owner-protected installer identities

Two reference files are retained without being used as active build input:

1. The repository's historical in-workbench development snapshot at `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` (SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`). It remains byte-for-byte unchanged and is explicitly marked historical in `config/source-package.json`.
2. The separately protected Owner reference artifact `14764621822`, with inner installer SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601` and outer artifact SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`. This is an immutable reference/rollback identity only; it is not rebuilt, overwritten or substituted as the per-run source package.

The old engineering note's fixed `75ef94...` installer hash and `471bfc...` source commit do not identify the current dynamic build input and must not be reused as current provenance.

## Included additive technology and agent work

The integrated package adds to the existing 16.2.18 ERP:
- Developer Agent engineering workflow and five baseline role/capability-scoped operational specialist profiles;
- v2 typed capability registry intersected with the PHP executable allow-list and existing ERP role/location permissions;
- first-party PHP worker and durable ERP-owned MySQL queue with leases, retry/backoff and idempotency;
- request-driven due-work fallback and installation-local branding;
- authenticated multimodal request intake, persistent conversation archive and explicitly opt-in encrypted personal memory;
- privacy-minimized Owner observability and authenticated read-only MCP tools;
- server-configured optional model-provider adapters, disabled until Owner configuration;
- private encrypted document library with bounded supported-format extraction and permission-scoped keyword search; optional OCR requires local Poppler/Tesseract and reports `NEEDS_OCR` when those tools are unavailable;
- the Management Intelligence presentation correction and an embedded SBOM/rollback/operator guide.

Vector/semantic document retrieval, embeddings/RAG, additional cloud-provider adapters and OAuth lifecycle, shared curated knowledge memory, full distributed tracing/host metrics/external alerting, per-capability timeout enforcement, and measured numerical production-capacity certification are not claimed as complete in this package.

## Verification and acceptance

PR #15's candidate CI run verifies PHP 8.3/8.4, disposable MariaDB 10.11 and MySQL 8.0 install/upgrade, packaged PHP lint, static/security/contract suites, worker/registry/memory/MCP/document-library E2E, canonical ERP business regression and package integrity. Its artifact was built from the exact PR head and source commit recorded in its receipt.

The current integrated workflow does **not** perform interactive Codespaces verification or browser-driven UI smoke with screenshots. These remain explicit acceptance gates for the exact merged `main` commit. A Codespaces base preview is not the integrated-upgrade test.

No live production database or WordPress installation has been accessed by this engineering verification. No production installation, formal GitHub release, database migration approval or Owner business acceptance has been performed. A successful CI run and artifact upload are not themselves production release authorization.


## Wholesale variant identity and decimal safety repair

The canonical ERP 16.2.18 activator creates `stock_wholesale_sales` without `variant_id`, while its wholesale REST insert requires the immutable Product Master variant identity. The integrated installer therefore adds an idempotent migration in the generated plugin:
- adds nullable `variant_id` and its index when absent;
- backfills existing rows by SKU from `stock_products`;
- verifies the resulting column/index before marking the migration complete;
- runs after core schema readiness but before operational REST route registration, preserving Admin/Setup pages while failing closed for operational routes if repair fails.

The wholesale payload accepts only string/integer/float values, validates a positive DECIMAL(12,2) quantity, preserves the validated decimal string through monetary calculations/audit/ledger/storage, and keeps the `variant_id` column in each sale row. Disposable MariaDB/MySQL E2E covers over-precision, zero, negative, boolean and array inputs, and reconciles stock and accounting outputs. These changes remain subject to exact-head CI results and are not yet a production migration.
