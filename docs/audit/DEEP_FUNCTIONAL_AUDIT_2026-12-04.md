# Stockland Ethiopia ERP 16.2.18 — Deep Functional Audit

**Audit date:** 2026-12-04  
**Audited repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Audited branch and head:** `main` / `d8cf948cf6f1a827e0d0c9fe479a8175569afd80`  
**Remediation branch:** `fix/developer-agent-callback-and-qa-boundary-2026-12-04`  
**Product boundary:** one Stockland Ethiopia ERP 16.2.18 product. No replacement ERP or new product version is introduced.

## Executive result

The current main head has a substantial integrated build and disposable-database regression pipeline. The latest integrated-installer run is green on both PHP 8.3 and PHP 8.4 and performs a fresh install/upgrade test against MariaDB 10.11 and MySQL 8.0. It also invokes the Agent role, registry, queue, conversation, memory, MCP, observability, document-library and canonical business regression suites.

This does **not** certify every live operation, every user role, visual browser behavior or production installation. The latest receipt explicitly records browser visual smoke, interactive Codespaces verification and production deployment as **NOT RUN**. The repository's own capability contracts also identify open runtime timeout, rate-limit and negative-scope test work.

## CI and installer evidence

Latest observed run: [47339547513](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47339547513), on main at the audited head.

| Gate | Observed result |
|---|---|
| PHP 8.3 job | PASS |
| PHP 8.4 job | PASS |
| Disposable WordPress install/upgrade on MariaDB 10.11 | PASS |
| Disposable WordPress install/upgrade on MySQL 8.0 | PASS |
| Integrated archive/checksum/manifest/provenance checks | PASS |
| Packaged plugin PHP lint | PASS |
| Agent role, registry, durable queue/worker, conversation/memory/MCP/observability and document-library E2E | PASS in workflow receipt |
| Canonical ERP business E2E suite | PASS in workflow receipt |
| Browser visual smoke | NOT RUN |
| Interactive Codespaces verification | NOT RUN |
| Production install/deployment and rollback | NOT RUN |

Artifacts from run 47339547513:

- Tested distribution, artifact **15842967407**, SHA-256 `2f625113001d34c8ed0fd399f51b28e127351d687585160bfc1de3e17a88f728`.
- Rebuilt candidate, artifact **15844007708**, SHA-256 `f183aa0e342b7a2bf1857b31a344766d4d5c69e5134bbef63999e97c174474f6`.

A preceding run, **47338413931**, failed both PHP matrix jobs at archive verification. The job logs show that the checksum sidecar in that run referenced `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip`, but that file was absent from the checked-out `dist/` directory. The business and agent assertions before that step were passing. The subsequent main run 47339547513 passes archive verification, so the failure is historical and was corrected on the current main head; retain the failed run in release evidence rather than erasing it.

The latest repository instructions require the exact in-repository installer `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` (SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`) as the immutable build input. The build workflow must verify its committed sidecar, byte count and ZIP CRC, record the Git commit that stores that file, and preserve its embedded release manifest/source lineage unchanged. The historical `aistockland-web/Erp-version-16.1.89` branch is not an active build source; it may be consulted read-only for explicitly approved compatible feature lineage only.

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

## Remediation-branch package and latest CI evidence

The audit branch has a rebuilt distribution committed at its current branch head **5971f578913980851f8987cf0e01a58cafead404**. This is an audit-branch candidate, not a published release or a merge to `main`.

| Item | Exact value / result |
|---|---|
| Installer path | `dist/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip` |
| Committed installer SHA-256 | `5c3a77ed1415b2c839e3216a41df318131d30f932a8ef2b7555594ea39bd12b6` |
| SHA-256 sidecar | Matches the committed installer ZIP |
| Active ERP base input | `aistockland-web/stockland-erp-16.2.18-agent-workbench` / `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` |
| Immutable ERP base input SHA-256 | `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6` |
| ERP input commit | Exact Git commit returned by `git log -1 --format=%H -- installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`; CI verifies it against repository history |
| Original embedded release lineage | Preserved verbatim from the immutable ZIP's `RELEASE_MANIFEST.json`; not used as the active input repository commit |
| Workbench code source branch | `fix/developer-agent-callback-and-qa-boundary-2026-12-04` |
| Workbench code source / embedded overlay commit | `ff49d44f9c0ebe617e9d348e719170ad79b2c477` |
| Current PR branch head | `5971f578913980851f8987cf0e01a58cafead404` (distribution/README/sidecar reconciliation commit only after the code source commit) |

Latest clean manual CI run on the current PR head: [47394442912](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47394442912). It completed with **success** on branch head `5971f578913980851f8987cf0e01a58cafead404`.

- PHP 8.3 and PHP 8.4 both passed dependency installation from the committed lockfile, source/security contracts, installer build, PHP lint, exact committed ZIP/checksum/CRC/manifest/README/provenance verification, and fresh install/upgrade tests against both MariaDB 10.11 and MySQL 8.0.
- The run recorded the exact tested distribution receipt, verified the build and committed archives, and uploaded the tested Stockland ERP 16.2.18 distribution artifact.
- Provider-neutral runtime contract workflow [47394453665](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47394453665) passed on the same branch head.
- Dev Container/Compose/Codespaces configuration run [47394447784](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47394447784) passed Dev Container and Compose validation, locked Node dependency installation, canonical 16.2.18 installer verification, container image pulls and the complete disposable WordPress bootstrap/ERP baseline. Its functional/bootstrap steps and QA receipt upload passed; only runner teardown was still finishing at the last status read.
- The earlier pull-request run [47394251960](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/47394251960) failed PHP 8.4's packaged-source-input comparison on the pre-reconciliation code head. The subsequent clean manual run passes the strict provenance check on both PHP versions; the gate was retained and not bypassed.

After that successful run, the audit report itself was updated on branch head `ed10298d1b17cd6482ff4277e5c905b70d30f951`; that follow-up commit changes documentation only. The code source commit and committed installer ZIP remain `ff49d44f9c0ebe617e9d348e719170ad79b2c477` and SHA-256 `5c3a77ed1415b2c839e3216a41df318131d30f932a8ef2b7555594ea39bd12b6`.

The source archive is internally reconciled and passed the complete PHP 8.3/8.4 × MariaDB/MySQL installer matrix. The Dev Container's functional/bootstrap checks also passed. Browser visual smoke and a real production install/rollback rehearsal remain unperformed.


## Source-of-truth correction

The latest main-branch `AGENTS.md` requires the committed in-repository installer to be the active build input. Earlier versions of this audit and PR notes incorrectly described `Erp-version-16.1.89` as the active build source and labeled the local ZIP a historical snapshot. Those statements are superseded. The source config, builder, verifier, main CI workflow, Developer Agent workflow and setup documentation are aligned to the local immutable ZIP. The original release lineage embedded within that ZIP remains a separate provenance fact and is preserved without rewriting.
## Remediation branch scope

The remediation branch addresses callback URL egress validation, redirect handling, the Developer Agent QA-write boundary, queue lease-owned completion, voice-tool context/rate limiting, deterministic dependency locking, exact installer provenance, normal CI discovery of Python tests, stale setup instructions, and keyboard focus/reduced-motion behavior in the two Agent UI layers. Its committed ZIP and sidecar are rebuilt from the canonical ERP source and the exact Agent Workbench code commit. The PR's own PHP/Node/QA/package checks must pass before merge.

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

**Current main head CI:** PASS for the exact gates listed above.  
**Audit remediation branch:** pending its own CI run.  
**Complete live operational acceptance:** NOT CERTIFIED.  
**Production install/deployment:** NOT RUN.  
**No defect is declared fixed until the remediation branch CI passes and the relevant acceptance evidence is recorded.**
