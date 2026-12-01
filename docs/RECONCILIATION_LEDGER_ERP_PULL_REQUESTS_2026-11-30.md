# ERP branch and pull-request reconciliation ledger — 30 November 2026

## Purpose and boundary

This ledger records incoming development that is to be reconciled inside the Stockland 16.2.18 agent workbench. It is a review and transport map, not a merge approval. The ERP repository branches remain unchanged by this workbench commit. No pull request listed here has been merged by this operation.

Workbench repository: aistockland-web/stockland-erp-16.2.18-agent-workbench  
Reconciliation branch: reconcile/server-side-agent-runtime-2026-11-30  
Base workbench main head: aaaa7c950d004d6b9d2dff9974326b1483ca5c58  
The prior architecture note referred to eee629c41fb9deaf0ec9ac569f69fd5c2c62ca4c as its reviewed main head; main has since advanced to the base SHA above. Treat the earlier head as historical review context.

Source repository: aistockland-web/Erp-version-16.1.89  
The open-PR search on 30 November 2026 returned the eight PRs below. State/draft/mergeability values are GitHub metadata at the time inspected. They are not CI results, security approvals or proof of functionality.

## Incoming PR inventory

| PR | Current title / source head | Scope observed | Reconciliation disposition |
|---|---|---|---|
| [#167](https://github.com/aistockland-web/Erp-version-16.1.89/pull/167) | HR payroll workspace repair; head 8803bcb6cd1eab127b99ea1b042164dcdf2fe543 | Workflow verification, HR/payroll UI acceptance script, app.js; compare against #165 also identifies upgrade_e2e.sh and upgrade_stock_balance_fixture.php changes | Keep as a separate candidate. Do not assume it supersedes #165; the two heads are diverged. Inspect the full diff, UI state, upgrade fixture and exact CI before selecting hunks. |
| [#165](https://github.com/aistockland-web/Erp-version-16.1.89/pull/165) | HR payroll lifecycle panel and browser E2E; head f811e59a2663f02dc5a2f913c817242ff0287611 | Same three named paths as the #167 PR metadata: workflow, UI acceptance script and app.js | Keep as a distinct candidate and source of test intent. Do not merge or cherry-pick alongside #167 without conflict analysis. |
| [#164](https://github.com/aistockland-web/Erp-version-16.1.89/pull/164) | Isolate 16.2.18 intelligent technology layer; head 0b9303493db1e83b112de88cbfd9fc408515c99d | 32 files: Cloudflare Worker/Workflows, D1 migrations, Wrangler config, HMAC/security, retention, read-only ERP bridge, contracts and tests | Primary technology reference, but provider-specific. Preserve it as an adapter candidate; do not make Cloudflare, D1 or Wrangler a core dependency. Extract provider-neutral contracts and retest them before transport into core. |
| [#153](https://github.com/aistockland-web/Erp-version-16.1.89/pull/153) | Requisition authority and real Daily POS release E2E; head 0fd7508d0a30cd9eb788c3cb5ce04b6954a5278a | Six files: disposable WordPress E2E runner, requisition approval E2E, real multipart Daily POS import/release E2E, UI contract and REST workflow fix | Preserve as critical regression-test source. It is still a draft and its PR metadata reports non-mergeable. Run on the selected exact source baseline and inspect authority semantics before adoption. |
| [#152](https://github.com/aistockland-web/Erp-version-16.1.89/pull/152) | Exact-head installer evidence dated 21 November; head 8f6a6525c51b97ccbf3ffff387d4e1b1b17d5072 | One installer evidence document | Historical evidence candidate only. Reconcile against the exact current source commit, package bytes, ZIP integrity, manifest and SHA-256; do not use a dated evidence document as proof of a later build. |
| [#150](https://github.com/aistockland-web/Erp-version-16.1.89/pull/150) | Isolated GitBook read-only bridge; head 739ecb91497a89cc00260e8f4d354dd26e71414f | Eight files: optional bridge, security/audit docs, manifest, tests and CI | Optional documentation connector. Keep read-only and independently permissioned. It must not be a runtime dependency for POS, inventory, finance, payroll or installer operation. |
| [#149](https://github.com/aistockland-web/Erp-version-16.1.89/pull/149) | User manual walkthroughs and delivery materials; head 258f1334057fd0106245836be02c598043cbf3be | 384 files, including manual chapters/assets, Codex/agent setup, workflows, scripts and installer ZIP/checksum copies | Do not bulk-merge. Selectively reconcile current user-manual chapters and genuine workflow evidence after checking screenshots and source lineage. Exclude duplicate installer binaries and unrelated tooling from this workbench transport. |
| [#145](https://github.com/aistockland-web/Erp-version-16.1.89/pull/145) | Final delivery hub and acceptance gates; head 4dbb10a0dca0a48afe30a4f74cd032a2f29f6385 | One delivery/acceptance hub document | Documentation source to compare with the current CAP. Preserve evidence-based gate status; do not rewrite open gates as passed. |

## Specific comparison findings

### HR/payroll PR #167 versus #165

Both PRs are open and touch overlapping HR/payroll UI acceptance paths. A direct commit comparison of #165 head f811e59a2663f02dc5a2f913c817242ff0287611 to #167 head 8803bcb6cd1eab127b99ea1b042164dcdf2fe543 returned status **diverged**, with 9 commits ahead and 16 behind. The comparison included changes to five paths: the WordPress verification workflow, HR/payroll UI acceptance script, upgrade_e2e.sh, upgrade_stock_balance_fixture.php and app.js.

Therefore, PR number/date alone is not a valid selection rule. Review both complete diffs and tests. Select non-conflicting, demonstrably correct changes into one consolidated branch; retain any unique upgrade fixture coverage. Neither PR is declared adopted by this ledger.

### Technology PR #164

The source README describes a separate source-only Cloudflare Worker/Workflows project. Its implementation uses D1 and Wrangler and currently exposes a signed dispatch ingress plus two read-only ERP insight operations. The README explicitly says other write operations remain waiting for the ERP bridge and that no Worker, D1 database, Workflow resource or production secret is provisioned by the source project.

This is useful security and contract material, not a completed four-agent execution platform. The provider-neutral runtime spec in docs/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md is the governing architecture for this workbench. A future Cloudflare adapter may be retained as one implementation, but core task, worker, agent and ERP capability contracts must be provider independent.

### Requisition and Daily POS PR #153

The PR adds real disposable WordPress E2E coverage for requisition approval and multipart HTTP Daily POS import/release, and adjusts a requisition detail-response path. Preserve the test intent: actual HTTP upload, role-negative checks, duplicate request handling, real Branch Manager release and posting, stock/ledger checks and audit evidence. Do not accept a passing UI string-contract test as a substitute for a real domain transaction. The test must also prove that no worker or agent can release Daily POS on behalf of the Branch Manager.

## Workbench evidence and artifact cautions

- Workbench main at the recorded base SHA contains two installer ZIP locations plus root-level earlier uploads. The CAP file records different digests for the root ZIP and installer-directory ZIP. Do not select one based only on filename. Verify actual bytes, embedded manifest, ZIP integrity and source commit before any future installer integration.
- The CAP remains open for engineering. Its E1–E5 functional, compatibility, security, authority and audit statuses remain Unverified; E6–E7 and several other gates are Partial; capacity and independent security testing remain Open in the recorded review. This reconciliation does not change those statuses.
- The current workbench Oracle deployment directory contains a provider-specific Compose example. Its sample WordPress PHP memory limit is 512 MB and its sandbox allocation is much larger than the approximately 510 MB ERP-host constraint. It is not evidence that the full stack fits the shared ERP host.
- The current cron loop is a small scheduler prototype that runs WP-Cron due events and a health command. It is not, by itself, a durable worker queue, lease/retry system or four-agent orchestrator.
- The Gmail/n8n workflow is a starter template with placeholder source identity, branch/device values and a simple CSV parser. Do not activate it as a production POS import without the source contract, secure credential lifecycle, robust parser, durable staging acknowledgement and duplicate/error tests.

## Adoption sequence and repository rules

1. Keep all reconciliation work on this workbench branch or subsequent isolated workbench branches.
2. Create a provider-neutral task/worker/capability contract before adopting provider-specific runtimes.
3. Import source code only after its exact PR head, file list, provenance and required tests are recorded. Do not copy a whole PR when it contains unrelated files or installer duplicates.
4. Consolidate #167/#165 by file-level comparison; preserve #153 approval/POS E2E; selectively curate #149 and #145 documentation; treat #150 as optional read-only integration; revalidate #152 evidence; refactor #164 behind adapters.
5. Keep every agent behind the ERP's authenticated capability boundary. No direct ERP database credentials, arbitrary shell, self-approval or bypass of Stockland approval services.
6. Keep the certified 16.2.18 baseline branch and installer unchanged. Do not create a separate agent installer. The end state is one integrated installer/upgrade pack after gates pass.
7. Do not close or merge source PRs merely because this ledger lists them. Their source repositories and existing review history remain the authoritative PR locations.

## Change status

This ledger and the linked architecture spec are documentation changes in the isolated workbench branch only. No source PR was merged, no source branch was modified, no provider account/server was contacted, no installer was rebuilt and no production activation was performed.


## Implementation transport follow-up — 30 November 2026

A second isolated workbench commit transports the first bounded code slice, without merging any ERP source PR:

- `runtime/core/`: a provider-neutral, adapter-injected one-task worker kernel, package manifest and 10 synthetic unit tests. The local test command `node --test` on Node.js v22.16.0 returned 10 passed, 0 failed. This is a local test result for the exact staged content before this follow-up commit; it is not a GitHub Actions run, disposable WordPress E2E, deployment test or evidence that adapters exist.
- `runtime/contracts/`: JSON Schemas for a task envelope and worker result. Neither schema is a queue implementation.
- `.codex/agents/`: four adapted Explorer, Implementer, QA and Reviewer profiles for this workbench. The profiles restrict source modifications, preserve the certified installer, require synthetic tests and prohibit production/provider connections.
- `runtime/adapters/cloudflare-worker-reference/`: byte-for-byte source snapshot of the optional #164 Cloudflare Worker package, with the Wrangler file renamed to `wrangler.reference.jsonc`, plus README and blob-level provenance table. It is isolated from the neutral core and is not a required or deployed provider.

The neutral worker is an initial execution kernel only. It has no durable task-store, ERP API, authenticated connector, scheduler, event source, supervisor, telemetry backend or actual four-agent profile-to-capability map. Its adapters are interfaces to be implemented and tested. A task store must enforce atomic claim/lease/token updates and lease expiry recovery; ERP and domain APIs must independently re-check permissions and idempotency.

No files from the Cloudflare provider package were imported into `runtime/core/`. No ERP PHP/JS, source repository, database migration, installer archive or production configuration was changed. No PR #164 source branch was changed or merged. CAP status is unchanged.


### Exact workbench transport provenance

The implementation transport commit is `33e3e69cfadf0a6d43d8f7650c7a5448b5137ead`. Its provider-neutral worker source blob is `9b2396331ee61487b6a666c4e2945d11fcb9f64b` and its unit-test source blob is `41f1da0244166d8632f28bd31666d65b88425981`. The workbench branch was compared with `main`: it is two commits ahead, zero commits behind, with 32 changed paths in the draft PR at the time of inspection.

The exact worker and unit-test blobs were checked against the local staged copies by Git blob SHA-1 before reporting the local Node.js v22.16.0 test result (10 passed, 0 failed). This confirms the unit test ran against the same worker/test file content now committed. It does not confirm GitHub Actions execution or external integration.
