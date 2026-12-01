# Stockland ERP 16.2.18 — immutable technology intake

This directory preserves technology source files and deployment examples for traceability. Source material is not automatically an implementation choice. The current 16.2.18 target is the existing InfinityFree-compatible WordPress/PHP/MySQL ERP, with native PHP server-side automation and no required external scheduler, orchestration provider or always-on runtime.

## Governing implementation decision

- The ERP's PHP process evaluates due work inside a real, legitimate server-side WordPress/ERP request.
- The scheduled tick is due every 15 minutes, but it cannot run at an exact wall-clock time while the site receives no requests. On a quiet site the due tick runs late.
- ERP business events are emitted from the existing PHP import controller after the original transaction commits. The event hooks are internal PHP hooks; they are not browser callbacks or external webhooks.
- The package does not install or require Oracle VM, Docker, n8n, Cloudflare Worker/D1, WP-CLI, resident shell loops, self-HTTP loopback or an external cron service.
- Daily POS/Product Master chunk sizes remain 50/100 rows per request. No memory or execution-time limit is raised.
- The scheduler is metadata/housekeeping only. It does not approve, release, receive, move stock, create journals, finalize payroll or post any business transaction.

## Immutable source documents

- `STOCKLAND_ERP_INTELLIGENT_TECHNOLOGY_LAYER_2026-11-29.md` — exact technology-layer specification from `aistockland-web/Erp-version-16.1.89`, branch `infra/stockland-intelligent-technology-layer-2026-11-29`, captured head `0b9303493db1e83b112de88cbfd9fc408515c99d`.
- `16.2.18_CANONICAL_BASELINE_AND_BUILD_ORDER_2026-11-28.md` — the same source branch's canonical 16.2.18 baseline/build-order reference.
- `SOURCE_MANIFEST.json` records source blob IDs, Oracle scenario blob IDs, the pre-port Cloudflare source snapshot and the immutable Owner installer identity.

These source documents are preserved verbatim. Their proposed Cloudflare, D1, Worker, n8n and external-orchestration elements remain reference material, not a dependency of the current InfinityFree build.

## Scenario/reference material

- `reference/oracle-free/` contains the Owner-provided Oracle Compose, cron, backup and Gmail/n8n scenario files unchanged. They show a different always-on VM operating model; they are not installed or used by this upgrade.
- `reference/cloudflare-worker/` contains the previous optional Cloudflare bridge/runtime snapshot unchanged. It is retained for provenance and comparison only; none of it is copied into the WordPress plugin installer.

## Immutable Owner installer

- Repository: `aistockland-web/Erp-version-16.1.89`
- Actions artifact ID: `14764621822` (workflow run `45048006970`)
- Outer SHA-256: `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`
- Inner installer: `STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- Inner size: 2,292,790 bytes
- Inner SHA-256: `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`

The integrated builder reads this immutable ZIP, checks both source hashes, and emits a new additive 16.2.18 upgrade ZIP. It must never substitute the older `de7b...` or `7164...` packages.