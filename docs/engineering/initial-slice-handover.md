# Initial Engineering Slice — Handover

## Implemented in the workbench branch
- Stockland-specific architecture, work agreement, technology roadmap and functional test matrix.
- Provider and capability JSON registries.
- Additive PHP agent gateway registered under `stockland-agent/v1`.
- OpenAI Responses provider adapter using server-side config, no browser key, bounded history and a three-round tool loop.
- Tool allow-list for Product Master search, authorized stock lookup, daily POS job read and permission-conditioned management dashboard.
- A1 user-owned workflow brief stored as `DRAFT_NOT_POSTED`.
- Minimal contextual assistant panel loaded after `stockland-app` on the ERP shell.
- Deterministic overlay builder that checks the exact installer SHA, finds the Stockland plugin entry file, validates version and adds the gateway include to a copied build tree.
- Browser Codespaces config, disposable WordPress/PHP 8.3 + MariaDB environment and CI package workflow.

## Not yet functionally verified
The bridge has been committed but **has not yet been run** against the binary installer, a WordPress runtime, an actual provider endpoint or a mobile device in this session. The GitHub connector could read metadata/text but could not return the binary ZIP bytes for re-hashing/extraction. The Codespace bootstrap and CI workflow are designed to perform those tests. Their results must determine what is corrected next.

## Known next engineering tasks
- Run source ZIP verification and overlay build.
- Validate PHP lint on every packaged plugin file.
- Check generated Responses API request against the selected enabled model.
- Verify WP REST dispatch and permission callbacks with real user roles and branch scope.
- Add a safe UI route to list/review saved workflow briefs.
- Add explicit provider enable/disable switch and rate/cost limits.
- Complete mobile camera/BarcodeDetector/manual scanner fallback and label generation/print.
- Add actual source-file upload preview using existing Stockland import services; no fake POS import.
- Test provider outage, duplicate/concurrent calls, history expiry/deletion and task/audit persistence.
- Add independent security review and exact-head evidence.

## Current status
Engineering source committed. Static and functional tests are NOT RUN. The overlay ZIP is NOT BUILT. No production release or deployment has occurred.
