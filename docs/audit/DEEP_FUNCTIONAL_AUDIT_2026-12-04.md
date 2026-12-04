# Stockland Ethiopia ERP 16.2.18 — Deep Functional Audit

**Audit date:** 2026-12-04  
**Audited repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Main base:** `main` / `b7e3c07e93b2a4cc81de9d2a2cf999f3fb201556`  
**Remediation branch head:** `fix/developer-agent-callback-and-qa-boundary-2026-12-04` / `dd18138a5771f158201c3118a100aa0a7dd217d0`  
**Remediation branch:** `fix/developer-agent-callback-and-qa-boundary-2026-12-04`  
**Product boundary:** one Stockland Ethiopia ERP 16.2.18 product. No replacement ERP or new product version is introduced.

## Executive result

The current main head (`b7e3c07e...`) has a working integrated build and disposable database regression path, but its latest exact-head installer run did **not** pass the final distribution provenance gate. The build, packaged PHP lint, MariaDB 10.11 upgrade and MySQL 8.0 upgrade steps passed on PHP 8.3 and PHP 8.4; the committed `dist/` ZIP was stale and failed source/provenance matching on both matrix jobs.

The open remediation PR adds the current callback/queue/voice/UI hardening, additive company identity and live camera frame input. Its provider-neutral runtime contract workflow is green. Its Codespaces environment is validating the disposable ERP bootstrap. The integrated-installer workflow for the latest PR head was cancelled before any job started, so a fresh exact-head package build and distribution receipt remain outstanding.

This audit does **not** certify every live operation, every user role, visual browser behavior, real camera/microphone hardware or production installation. These require their own evidence.

## CI and installer evidence

Latest exact-main run checked: [47417661046](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47417661046), on `main` at `b7e3c07e93b2a4cc81de9d2a2cf999f3fb201556`.

| Gate | Observed result |
|---|---|
| Source/security contract tests | PASS on PHP 8.3 and 8.4 |
| Integrated candidate build | PASS on PHP 8.3 and 8.4 |
| Built-plugin PHP lint | PASS on PHP 8.3 and 8.4 |
| Disposable ERP upgrade on MariaDB 10.11 | PASS on PHP 8.3 and 8.4 |
| Disposable ERP upgrade on MySQL 8.0 | PASS on PHP 8.3 and 8.4 |
| Strict committed `dist/` checksum/manifest/source provenance | **FAIL** on both PHP versions; committed package is stale |
| Final exact tested distribution receipt | NOT PRODUCED |
| Production deployment / rollback | NOT RUN |

Earlier main run [47339547513](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47339547513) completed a green build and its archived candidate artifacts remain historical evidence. They are **not** evidence that the current `dist/` ZIP matches current main source. The failed provenance run [47417661046](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47417661046) is retained as an open release blocker; it must be corrected by rebuilding and reconciling `dist/`, not by disabling the gate.

The active build input is the exact in-repository installer `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` (SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`). The build verifies the committed sidecar, byte count and ZIP CRC, records the commit containing that input, and preserves its embedded ERP release lineage unchanged. The Agent Workbench upgrade is built as an additive layer over this installer; it does not mutate the base archive.

## Code and functional coverage reviewed

### ERP and business workflows

The integrated workflow runs the canonical business E2E script collection against a disposable WordPress/database instance. Logs from the earlier failed run show POS staging/release authority tests, including rejection of a Sales Employee release attempt and acceptance of the assigned Branch Manager release. Those negative authorization errors are expected test behavior, not workflow failures.

Do not equate this with interactive acceptance of every ERP module, every branch/warehouse, every import layout, hardware device or live data migration. The user-acceptance matrix remains a broader checklist than what the green CI receipt proves.

The payroll E2E suite is explicitly synthetic. Its rates, tax bands and legal-evidence fixtures are test mechanisms, not Ethiopian statutory payroll rules or legal certification. Real payroll remains dependent on Owner-approved, sourced and independently reviewed rule sets.

### Agent-native technology layer

The current capability catalogue contains **15 capabilities** and the default registry seeds **five specialists**: Product Master, Warehouse/Inventory, Retail/POS, Procurement/Receiving and Management Intelligence. The baseline specialist profiles are A0 read and A1 draft/preview capabilities. Material business posting remains with existing ERP routes and authorized human roles; for example, the Branch Manager's Daily POS release remains outside the operational agent.

This is a useful guarded foundation, but it is not yet agent coverage for every ERP module and every end-to-end operation. HR/payroll, general ledger/accounting, broader wholesale/returns/damages, stock transfer/adjustment and other operational transactions are not all exposed as implemented agent capabilities in the present 15-entry catalogue. Do not enable those actions by merely adding prompt text: each needs a typed capability, server-side role/location scope, maker-checker/approval policy, idempotency, audit event, timeout, retry contract and negative E2E tests.

The capability catalogue still records **capability_timeout_ms: null** and **GAP_RECORDED_NOT_CLOSED** for hard timeout enforcement. Per-capability rate limits are configured per user and enforced with atomic MySQL counters. Tool execution is blocked when the metadata-only audit start event cannot be persisted; a finalization failure leaves a durable `started` event for reconciliation. Broader unauthorized-role, cross-location, concurrency and injected-failure acceptance remains open.

The first-party MySQL durable queue, bounded PHP worker, request-driven fallback, retries/leases/idempotency, explicit user-controlled encrypted memory, persistent user-scoped conversations, encrypted private documents and bounded keyword search are implemented and exercised by disposable integration tests. The product correctly documents that a queue does not execute autonomously while the site is idle unless a worker or trigger is actually running.

A queue correctness defect was found and fixed on the audit branch: the worker previously incremented its completed count even if the lease-owned conditional completion update affected zero rows or returned a database error. Completion is now counted only when exactly one row is persisted by the active lease; lost leases and persistence failures return `STALE_LEASE` and are surfaced separately. The PHP runtime test covers complete, stale and failed-update outcomes.

Provider support remains opt-in and limited to the built-in OpenAI Responses and local Ollama Responses adapters. The current manifest describes keyword retrieval, not vector-semantic document retrieval, and indicates that alternative provider adapters are not yet enabled. Provider activation requires Owner configuration and external API billing where applicable.

### Developer Agent security and runtime

The main-branch runner already confines filesystem paths, rejects symlink/path traversal, removes credentials from subprocess environments, limits tool calls/writes and validates its model-provider endpoint against an Owner-configured HTTPS host allow-list.

A separate runtime API defect was found in `/voice/tool`: the handler validated the selected specialist and permission but did not bind that specialist to the gateway's active-agent context before calling the shared dispatcher. The shared dispatcher therefore rejected otherwise-authorized voice tool requests as unassigned. The audit branch now binds the resolved specialist and request ID for the duration of dispatch, clears both in a `finally` block, and applies the existing per-user request-rate guard. A source regression test protects this flow.

The audit found three defects in this boundary and remediates them on the audit branch:

1. The signed callback URL was not separately host-allowlisted and the HTTP client could follow redirects. HMAC signing authenticates a message to a destination; it does not establish that the destination is trusted. Remediation adds a strict HTTPS callback hostname allow-list, route validation, private-IP rejection and a no-redirect handler.
2. The Developer Agent could write under `scripts/qa/`, which contains the tests and checks that certify its own changes. Remediation makes that tree read-only and permits only creation (not rewriting/deletion) of new test files under `tests/`.
3. The connection setup guide described obsolete secret/variable names, artifact-token steps and a non-current PR target. Remediation rewrites it to match the actual `main` → `agent/<uuid>` → PR-to-`main` workflow and current environment contract.
4. The `voice_tool` endpoint omitted the active specialist context and its own rate-limit check. Remediation binds and clears the specialist context around the shared capability dispatcher and adds per-user rate limiting.

### UI and CSS

The Owner Developer Agent overlay is a modal dialog with `aria-modal`, but the main-branch JavaScript did not contain a Tab/Shift+Tab focus trap or restore focus to the launcher after closing. The audit branch adds both, adds a programmatic focus target, adds visible keyboard focus and reduced-motion styles for both the Admin modal and the operational agent panel, and adds a source-level regression test.

The JavaScript syntax and CSS source are included in normal CI checks. **A browser-rendered visual, responsive, keyboard, screen-reader and real-camera/hardware review is still NOT RUN.** The new source-level test is not a substitute for a real browser test.

## Repository and release controls

The GitHub branch metadata returned `protected: false` for `main`. Required pull-request reviews and required status checks therefore need a repository administrator to enable branch protection/rulesets. This connector session can read repository state but does not expose a branch-protection write operation; no settings change is claimed.

## Current branch package and CI disposition

**Product:** Stockland Ethiopia ERP 16.2.18 — integrated Agent Workbench  
**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**PR:** [#19 — Audit and harden the Stockland ERP 16.2.18 Agent Workbench](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/19)  
**Branch:** `fix/developer-agent-callback-and-qa-boundary-2026-12-04`  
**Current branch head at this audit update:** `6ef812d1c4da5a14431503c0c7a8af8a3d8629d5`  
**Base:** `main` at `b7e3c07e93b2a4cc81de9d2a2cf999f3fb201556`  
**PR state:** open and mergeable; not yet merged to `main`. No production site or live ERP data was changed.

### Installer input and committed distribution

| Item | Verified value |
|---|---|
| Product version | 16.2.18 |
| Immutable source path | `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` |
| Immutable source SHA-256 | `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6` |
| Immutable source size | 2,334,839 bytes |
| Commit containing the immutable source file | `d895285921900a25b4999da78c1d27ef80f4bd3b` |
| Integrated distribution | `dist/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip` |
| Integrated distribution SHA-256 | `5f50ccfbc2a19e215055c179b12e3ced2d5984bcea3111c2312f7fe123b0619c` |
| Workbench source commit recorded in package README/manifest | `c591a6a2c4a8f44638ee1ea366eefc2079fb2e55` |
| Checksum sidecar | Matches committed ZIP |
| Embedded ERP release manifest and original source lineage | Verified unchanged |
| ZIP CRC and integrated file inventory | PASS |

The active build input remains the immutable installer stored in this repository. The Agent Workbench is applied as an additive overlay. The installer’s original release manifest and source lineage are preserved; the independent Owner-protected rollback reference remains untouched.

### Exact-head CI evidence

- [Integrated installer PR run 47426117537](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47426117537): **SUCCESS**. PHP 8.3 and 8.4 source/security contracts, deterministic installer build, full packaged PHP lint, disposable ERP fresh-install/upgrade on MariaDB 10.11 and MySQL 8.0, and archive checks passed. PHP 8.3 also reconciled the committed `dist/` ZIP, passed exact provenance verification, recorded the tested distribution receipt and uploaded the release artifact.
- [Updated committed-distribution run 47426277015](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47426277015): **SUCCESS** on the current branch head `6ef812d1...`. Both PHP versions tested the exact committed distribution on MariaDB 10.11 and MySQL 8.0; exact source provenance, archive checksum/CRC, manifests, release receipt and distribution upload passed.
- [Codespaces / Dev Container run 47426281408](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47426281408): **SUCCESS**. Compose and dependency configuration, pinned immutable installer and disposable WordPress/ERP baseline checks passed.
- [Provider-neutral runtime run 47426285779](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47426285779): **SUCCESS** on the same branch head.

### SOP and HR regression evidence

The dedicated SOP scenario that previously exposed the gap now passes all **17 assertions** in the 16.2.18 business E2E suite. It verifies the explicit 24-document Owner-approved manifest, all 24 catalogue imports, editable Amharic content, English/Amharic round-trip, publishing by an authorized HR Manager without a second approval, retention of the superseded version, encrypted private-vault storage, version history and download, actual DOCX package/table structure, non-HR denial, duplicate-version rejection, and audit records.

The related HR document editing regression passes **29 assertions**, including encrypted storage, Word validity, audit, maker/checker, TXT editing, editable Word table rows, and rejection of unsafe external-entity markup and unsupported formats.

### Agent Workbench and inbox verification

- Five operational specialist profiles are covered by role/capability tests through the actual Gateway dispatcher. Each uses its assigned read-only capability and is denied an unassigned capability. These are synthetic role/gateway tests, not external model sessions or business posting tests.
- Live voice session requests retain the selected specialist ID; the selector is locked for the duration of the session, and every voice-tool request sends the same bound specialist ID. The server resolves and rechecks role/capability authorization for each tool request.
- The inbox supports document/file attachments, camera photos and selectable snapshots, recorded audio/video, video-file intake, provider-configured live voice, and live camera image frames over the Realtime data channel. The camera implementation sends bounded JPEG image frames (approximately one per second), not a native video track. The control is disabled unless the configured provider declares Realtime image-frame support; explicit stop, camera shutdown, voice shutdown and provider errors stop the frame loop.
- Developer Agent callback egress restrictions, read-only QA boundaries, durable-queue lease ownership, callback redirect rejection, rate limits, and keyboard/reduced-motion safeguards are included in the passing source/security suites.

### Current acceptance boundaries

- The default operational registry has five specialists and 15 registered capabilities. These are a verified working baseline, not complete coverage of every ERP transaction. Remaining typed capability coverage for HR/payroll, accounting/AP/AR, wholesale/returns, transfers/adjustments and other workflows still needs incremental implementation and role/location/approval/idempotency/audit tests.
- A real external Developer Agent provider session, Owner-configured callback secrets, and a complete UI-to-provider task/branch/PR cycle have **NOT RUN**.
- Browser-rendered visual review at desktop/tablet/mobile sizes, assistive-technology review, and real camera/microphone/scanner/printer hardware tests are **NOT RUN**. Source-level UI/security contracts and PHP/database tests do not replace those checks.
- Production install, production data migration, and backup/restore rollback rehearsal are **NOT RUN**. No live environment was changed during this work.
- Repository branch protection and required-review/merge-queue settings still need separate administrative verification. The passing manual workflow runs are recorded above; do not describe `main` as protected unless the GitHub ruleset confirms it.

## Source-of-truth correction

The only active ERP build input for this task is the immutable Stockland ERP 16.2.18 installer committed in this workbench repository. The original embedded release lineage remains a preserved provenance fact and is not substituted for the Git commit that stores the immutable archive. Do not replace the installer with another repository, branch, release or product.

## Remediation branch scope

The remediation branch contains the callback-egress and redirect protections, Developer Agent QA-write boundary, lease-owned durable-queue completion, voice-tool specialist context and rate limits, accessible agent surfaces, editable company identity, universal inbox media controls, live camera frame transport and cleanup, provider-capability gating, SOP lifecycle API, Owner-approved SOP manifest, Amharic/English SOP editor and revision history UI, responsive SOP styles, deterministic CSS rebuild, and updated integration/regression contracts. All changes remain within the existing ERP 16.2.18 product and additive integrated installer.

## Remaining acceptance work

| Priority | Remaining work | Evidence needed |
|---|---|---|
| P0 | Merge PR #19 after final review of the exact tested head and ensure branch/ruleset policy is configured | GitHub PR merge record and repository ruleset verification |
| P1 | Run actual Developer Agent provider/callback end-to-end flow with Owner-configured secrets | Harmless authorized task, signed callback, task branch, PR and artifact |
| P1 | Expand typed capabilities across remaining ERP module transactions | Per-capability positive/negative role/location, approval, audit, idempotency, outage and recovery tests |
| P1 | Run browser-rendered visual, responsive, keyboard and assistive-technology acceptance | Browser automation report and screenshots/video |
| P1 | Validate camera, microphone and scanner/printer behavior on supported real devices | Device/browser permission and hardware acceptance results |
| P1 | Rehearse real install/upgrade and backup/restore rollback in a controlled staging environment | Installer logs, database comparison and restore receipt |
| P2 | Benchmark queue throughput, provider latency, document processing and storage growth | Repeatable workload and performance report |

## Certification statement

**Integrated build:** PASS.  
**Packaged PHP lint:** PASS.  
**Immutable ERP input checksum and source identity:** PASS.  
**Committed distribution checksum, CRC, manifests, source provenance and inventory:** PASS.  
**MariaDB 10.11 fresh install/upgrade, PHP 8.3 and 8.4:** PASS.  
**MySQL 8.0 fresh install/upgrade, PHP 8.3 and 8.4:** PASS.  
**SOP/HR business regression:** PASS, including 17 SOP assertions and 29 HR document assertions.  
**Codespaces/Dev Container configuration:** PASS.  
**Provider-neutral runtime contracts:** PASS.  
**Complete live operational acceptance:** NOT CERTIFIED.  
**Production install/deployment and rollback:** NOT RUN.

No production-release claim is made from CI alone. The tested integrated distribution is committed and reproducible, but the real-provider, browser/hardware, staging rollback and remaining module-capability acceptance work above must be completed before claiming full live operational certification.
