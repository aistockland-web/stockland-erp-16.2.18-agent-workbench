# Initial Engineering Slice — Handover

## Implemented in the workbench branch
- Stockland-specific architecture, work agreement, roadmap, test matrix and ADR.
- Provider, capability and device registries.
- Additive PHP gateway under `stockland-agent/v1`.
- OpenAI Responses adapter with explicit server-side enable flag, key/model constants, bounded history, 30-per-5-minute user rate limit, `store=false`, and a three-round tool-call loop.
- Exact dotted capability-name dispatch (not generic key sanitization) and server-side input validation.
- Authorized product catalog search, location-scoped stock, Daily POS job list/detail and permission-conditioned Management dashboard.
- A1 non-posting workflow briefs with duplicate detection and user-only draft listing/deletion of conversation history.
- Daily POS CSV/XLSX upload control for users with the existing Daily POS capability. It delegates to the existing ERP preview route, returns a staged job and then asks the agent to read the job details. It cannot release or commit.
- Mobile assistant panel loaded after the existing app on the ERP shell.
- Source-hash-checking deterministic overlay build, Codespaces config, disposable WordPress/MariaDB environment and GitHub Actions build.

## Not yet functionally verified
The initial workbench code has passed GitHub Actions source hash, overlay build, PHP lint, JS/JSON static checks and output ZIP validation. The agent has not yet been run in a live disposable WordPress role session or against a configured provider or mobile device. The Codespace/runtime tests are still required. The binary installer could not be fetched as UTF-8 through the GitHub content connector; CI successfully reads it as a binary workspace checkout and verifies its SHA.

## Next engineering tasks
- Run the exact branch Codespace and confirm WP REST dispatch, authentication nonce and actual role/location fixtures.
- Validate Responses API function tool loop against the chosen enabled model.
- Test POS multipart upload through the gateway and verify the existing importer receives the uploaded file in the internal REST dispatch.
- Add real document-intelligence flows for receiving and product data as separate capabilities.
- Add camera/BarcodeDetector/manual scanner fallback, server-owned label creation and print acceptance.
- Validate conversation retention/deletion and draft lifecycle on a disposable WP instance.
- Add security, prompt-injection, duplicate, concurrency, provider-outage, and mobile tests.
- Record exact workflow evidence and open a review PR.

## Evidence status
CI source/build checks: PASS (workflow runs 46074927628 and 46075016752). Interactive WordPress/provider/device function tests: NOT RUN. Production deployment: NOT performed.
