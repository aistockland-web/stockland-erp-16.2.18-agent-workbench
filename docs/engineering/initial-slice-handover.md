# Initial Engineering Slice — Handover

## Implemented in the workbench branch
- Stockland-specific architecture, work agreement, technology roadmap, test matrix and platform decision.
- Provider, capability and device registries.
- Additive PHP gateway under `stockland-agent/v1`.
- OpenAI Responses adapter with explicit server-side enable flag, server-side secret, bounded history, per-user rate limit, `store=false` and a three-round tool-call loop.
- Exact API-safe tool names, server-side argument validation and fixed route dispatch.
- Authorized Product Master search, location-scoped stock, Daily POS job list/detail and permission-conditioned Management dashboard.
- A1 non-posting workflow briefs with duplicate detection and current-user-only draft listing/deletion of conversation history.
- Dedicated Daily POS CSV/XLSX preview path delegating to the existing ERP preview endpoint. No release/commit tool.
- Contextual mobile assistant panel.
- Camera start/stop, native BarcodeDetector feature detection, local QR image-data fallback, manual/keyboard scanner entry, exact Product Master item resolution, Code 128/QR labels and browser print/PDF.
- Pinned local device dependencies `jsbarcode@3.12.3` and `qr@0.7.2` with third-party notices.
- Deterministic hash-checking overlay builder, browser Codespaces config, disposable WordPress/MariaDB setup and GitHub Actions build.

## Not yet functionally verified
GitHub Actions source/build/static/package checks have passed on earlier commits. The camera/device changes are awaiting their CI run. The agent has not yet been run in an interactive disposable WordPress Stockland-profile/role session or with a configured AI provider on a mobile device. No hardware acceptance is claimed. The Codespace bootstrap is configured to build the local dependency bundle, activate the local overlay and create a disposable ERP page.

## Next engineering tasks
- Execute branch Codespace and verify WP REST auth/nonce with real disposable Stockland-profile roles and branch scope.
- Verify the OpenAI Responses tool loop against the configured model.
- Test Daily POS multipart preview through gateway and confirm original importer sees the uploaded file.
- Exercise BarcodeDetector and QR fallback on target Android browser; test keyboard scanner/manual entry and SKU match.
- Verify Code 128/QR print dimensions, scan readability, item identity and GTIN protection.
- Add real document intelligence for Receiving and Product Master as separate flows.
- Test prompt injection, provider outage, duplicate/concurrency, task/audit and recovery.
- Record exact CI/artifact hashes and open a review PR only after passing runtime tests.

## Evidence status
- Previous CI build/source/static checks: PASS (runs 46074927628 and 46075016752, earlier pre-device commits).
- Latest code after camera/device changes: CI PENDING.
- Interactive WordPress/provider/device tests: NOT RUN.
- Production deployment: NOT performed.
