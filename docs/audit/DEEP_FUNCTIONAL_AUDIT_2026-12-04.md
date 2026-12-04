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

**PR:** [#19 — Audit and harden the Stockland ERP 16.2.18 Agent Workbench](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/19)  
**Current PR head:** `dd18138a5771f158201c3118a100aa0a7dd217d0`  
**Base:** `main` at `b7e3c07e93b2a4cc81de9d2a2cf999f3fb201556`  
**Status:** open and mergeable; not merged; not a production release.

The latest PR head fixes callback egress and Developer Agent workspace boundaries, lease-owned queue completion, specialist context and rate limiting for live voice tools, inbox keyboard/reduced-motion behavior, editable company identity, and live camera frame input. The five specialist role cases now invoke their own read-only capabilities through the real gateway dispatcher and deny a separate unassigned capability. These are synthetic role/gateway tests; they do not call an external model and do not post business transactions.

### Installer input and distribution

| Item | Exact value / status |
|---|---|
| Product | Existing Stockland Ethiopia ERP 16.2.18 |
| Immutable input | `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` |
| Immutable input SHA-256 | `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6` |
| Immutable input size | 2,334,839 bytes |
| Commit containing immutable input in the tested checkout | `d895285921900a25b4999da78c1d27ef80f4bd3b` |
| Sidecar / ZIP CRC | PASS in the PR checks already observed |
| Additive overlay source | Current PR branch head above |
| Current `dist/` distribution | **Pending exact-head rebuild and reconciliation** |
| Current package SHA-256 / tested receipt | **Not yet available** |

The workflow keeps the strict provenance gate enabled. It only reconciles the new candidate ZIP, sidecar and README into `dist/` after a successful additive build. The final package must then pass the exact committed distribution checksum, manifest, source provenance and database-install matrix.

### Latest PR workflow evidence

- Provider-neutral runtime contracts [47421219658](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47421219658): **PASS** on the latest head.
- Dev Container/Codespaces [47421219889](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47421219889): disposable WordPress/ERP baseline step was running at last observation; no final receipt yet.
- Integrated installer [47421219714](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47421219714): **CANCELLED before job start** after subsequent branch updates; it is not a passing build.
- Earlier attempts exposed Python syntax/escaping defects in the newly added brand overlay. Those source defects were fixed; the latest exact-head integrated build must still prove the corrected builder and package.

### Current acceptance boundaries

- Five operational specialists and 15 registered capabilities are a permission-filtered baseline, not full coverage of every ERP transaction. HR/payroll, full accounting, wholesale/returns, transfer/adjustment and remaining module capabilities still need typed implementations and role/location/approval/idempotency/audit tests.
- Floating inbox source supports files, photos/snapshots, recorded audio/video, video-file analysis and provider-configured live voice. It now implements a Realtime live camera image-frame feed at approximately one JPEG frame per second, with channel backpressure handling and a 180-frame/three-minute segment limit. It stops on explicit camera/voice/provider shutdown. This is live image-frame streaming, not a native raw video track. Source-contract tests are added; exact-head CI and real hardware tests remain pending.
- Browser-rendered visual/responsive and assistive-technology acceptance, real camera/microphone hardware validation, production install, migration and backup/restore rollback remain **NOT RUN**.
- The immutable Owner-protected reference remains independent and unchanged.

## Source-of-truth correction

The committed in-repository 16.2.18 installer is the only active build input for this upgrade. The source config, builder, verifier, CI workflow, Developer Agent workflow and setup documentation must all resolve that exact archive and verify its checksum and embedded lineage. The archive remains unchanged; Agent Workbench enhancements are added by the integrated overlay.
## Remediation branch scope

The remediation branch addresses callback URL egress validation, redirect handling, the Developer Agent QA-write boundary, queue lease-owned completion, voice-tool context/rate limiting, deterministic dependency locking, exact installer provenance, normal CI discovery of Python tests, stale setup instructions, and keyboard focus/reduced-motion behavior in the two Agent UI layers. The distribution ZIP and sidecar are generated from the immutable installer in this repository plus the exact Agent Workbench source commit. The strict provenance gate is retained. The PR's own PHP/Node/QA/package checks must pass before merge.

## Remaining acceptance work

| Priority | Remaining work | Evidence needed |
|---|---|---|
| P0 | Enable protected `main`, required review and required green CI checks | Repository ruleset settings + PR merge gate |
| P0 | Configure and test actual Developer Agent provider and callback secrets/variables | Harmless task through UI, authenticated callback, task branch, PR and artifact |
| P1 | Add hard cancellation deadlines for synchronous capability execution | A runtime mechanism that can interrupt or bound the owning ERP service/query; post-execution timing is not described as a hard timeout |
| P1 | Expand agent capability coverage module by module without bypassing business approval rules | Typed capabilities, role/location negative tests, idempotency/audit/recovery tests |
| P1 | Reconcile per-capability acceptance declarations with broad E2E receipt labels | Evidence matrix tied to run id, commit, capability and role |
| P1 | Run real browser/UI review at desktop/tablet/mobile sizes, keyboard and assistive-tech checks | Screenshots/video and browser automation report |
| P1 | Run actual Codespaces/local install/upgrade and backup/restore rollback rehearsal | Environment logs, database diff and recovery evidence |
| P2 | Benchmark queue throughput, provider latency, document indexing and storage before production capacity claims | Measured workload/concurrency profile |
| P2 | Verify supported handheld scanners/cameras/printers and browser permissions on target devices | Device/OS/browser acceptance results |

## Certification statement

**Main current-head CI:** candidate build, lint, MariaDB and MySQL upgrade steps PASS; committed distribution provenance FAILS because `dist/` is stale.  
**PR #19 provider-neutral workflow:** PASS.  
**PR #19 Codespaces/Dev Container:** in progress at last observation.  
**PR #19 latest integrated installer:** cancelled before job start; exact-head package build NOT YET VERIFIED.  
**Complete live operational acceptance:** NOT CERTIFIED.  
**Production install/deployment and rollback:** NOT RUN.  
**No release is certified until the exact current PR head builds, reconciles the committed distribution, and all required installer/provenance/database gates pass.**
