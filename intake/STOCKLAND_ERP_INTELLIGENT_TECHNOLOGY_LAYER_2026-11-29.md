# Stockland ERP — Intelligent Technology Layer Execution

**Date:** 29 November 2026  
**Protected product:** Stockland Ethiopia ERP 16.2.18  
**Canonical application branch:** `delivery/stockland-full-erp-completion-2026-11-11`  
**Work branch:** `infra/stockland-intelligent-technology-layer-2026-11-29`

## 1. Objective

Add advanced, tool-connected intelligence and automation around the existing 16.2.18 ERP without replacing its WordPress/PHP/MySQL application, changing its business rules, or rewriting the protected installer. The result is one ERP with an external, separately deployable technology layer.

## 2. Protected invariants

- The 16.2.18 production installer/reference and its exact SHA-256 remain immutable.
- Product identity stays 16.2.18. Any later maintenance package has a new exact source commit, manifest, artifact ID and digest.
- WordPress/PHP/MySQL remains the authoritative source for Stockland users, permissions, operational records, stock, money, payroll, journals and audit history.
- Existing ERP domain services, approval paths, maker-checker controls, branch/location restrictions and idempotent transaction handling remain authoritative.
- No production installation, data mutation, DNS/origin change, secret provisioning or service deployment is included in a source-code work target.
- No in-app code-copy/paste agent or self-editing production agent is created. Codex engineering is repository-only, on isolated branches, using tests and PRs.
- Daily POS, Product Master and Receiving remain distinct import workflows. Only the assigned Branch Manager may release the Daily POS import.
- Agents may read authorized information, validate, stage, reconcile, explain and recommend. They may not autonomously approve or post POS, stock, receiving, transfers, accounting journals, payroll, payouts or payments.

## 3. Selected hosting and runtime pattern

### ERP and external orchestration

1. **ERP:** existing WordPress/PHP/MySQL application, unchanged as the business system of record.
2. **External orchestration:** a new, separate Cloudflare Worker + Workflows service. Do not modify the existing asset-only Worker named `erp`.
3. **D1:** execution metadata, idempotency records, compact agent-session summaries and approved non-sensitive knowledge metadata only. Never store authoritative ERP transactions, balances, payroll, personal documents or unrestricted conversation transcripts here.
4. **WordPress bridge:** narrow REST endpoints authenticate the external service and delegate to existing ERP domain services. External services never connect directly to the ERP MySQL database.
5. **AI model adapter:** provider-independent interface. Provider credentials are secrets, not source files. Free-tier model services must never receive payroll/employee/customer/supplier PII, secrets, or private business records.
6. **Development and verification:** Git branches, PRs and GitHub Actions with disposable synthetic fixtures. No production database in CI.

### Shared-host constraints

The ERP's shared-host request lifecycle must not depend on server cron, resident queue consumers, long-running PHP processes, or a permanently active agent. Background work must be initiated by authenticated webhooks or an external scheduler and processed in bounded, resumable steps. Existing import chunking and `import_jobs` / `import_rows` flows are reused where appropriate; do not invent a second importer.

### External service deployment state

The repository's prior account inventory recorded an asset-only `erp` Worker and no D1 database, Queue, Durable Object or DNS zone. These are dated observations, not current deployment proof. Re-read account inventory and pricing before provisioning. The new service must remain undeployed until its configuration, secrets, bindings, authentication, and contract tests are complete.

## 4. Technology features to deliver

### A. ERP AI Copilot

- Natural-language questions answered from authenticated, role- and branch-scoped ERP query tools.
- Responses distinguish source facts, calculated metrics and AI recommendations.
- Show the source report/record identifiers and the period/location filters behind each answer.
- Read-only by default. A proposed action is represented as a draft or existing ERP workflow request, never an automatic transaction.

### B. Specialist agent orchestration

One coordinator invokes only the required specialist, rather than running every agent in parallel.

| Specialist | Allowed responsibility | Prohibited authority |
|---|---|---|
| Data Intake | Read approved email/files; extract, normalize, validate, deduplicate and stage data | No final import release or posting |
| ERP Intelligence | Query authorized ERP tools; explain KPIs and operational questions | No writes to business records |
| Operations & Reconciliation | Scheduled comparisons, exception detection, low-stock alerts and proposed replenishment/transfers | No stock movement, adjustment, journal or approval |
| Codex Engineering | Repository inspection, isolated code changes, tests, commits and PRs | No production ERP editing or production database access |

### C. Document and file intelligence

Support approved Gmail and Drive intake, Excel/CSV files, supplier invoices, delivery notes and scanned documents. Extraction and OCR results must include source file identity, confidence, validation errors and duplicate checks. Data flows into the relevant existing staging/import path and waits for its established human release step.

### D. Inventory and business intelligence

Add evidence-grounded analysis for demand by SKU/size/colour/branch, low-stock and excess-stock signals, slow-moving stock, branch transfer recommendations, sales trends and reconciliation variances. Computations must use defined ERP queries and validated formulas; the model explains the results rather than inventing figures.

### E. MCP and approved tool integration

Expose only purpose-built, least-privilege tools to AI systems. Tools must carry explicit read/stage/write semantics, role and location scope, payload schemas, audit metadata and approval requirements. A tool's existence does not confer permission to use it.

### F. Persistent compact memory

Persist task summaries, execution cursors, approved business terminology and references to approved SOPs. Retrieve only the small context relevant to the current user, role, branch and task. Keep personal, payroll, customer/supplier confidential and secret material out of model-provider memory and unprotected vector indexes.

### G. Observability and controls

Provide job/run state, source and destination IDs, retry counts, latency, failure reasons, workflow history, approval waiting state, provider/model usage and redacted audit events. Logs must exclude secrets, signatures, raw attachments and private PII.

## 5. WordPress bridge contract

Every external call must:

- use HTTPS and a dedicated secret held only in platform secret storage;
- sign a canonical request containing method, exact path, timestamp, nonce, idempotency key and body hash using HMAC-SHA256;
- reject invalid signatures, expired timestamps, reused nonces, malformed JSON and oversized payloads;
- enforce idempotency and bounded retries;
- authenticate the originating ERP service separately from the current human actor;
- apply the active ERP profile, capability, row/object and branch/location scope on the WordPress side;
- delegate to existing domain services, record an audit event and return a minimal result;
- fail closed when the service secret, permission profile, source record or requested capability is unavailable.

The external Worker may not choose an approver or impersonate an ERP employee. No REST route may offer an agent a generic SQL, arbitrary CRUD or arbitrary method-dispatch facility.

## 6. Durable job and workflow behavior

The ERP database owns any user-visible business job and its authoritative outcome. The orchestrator/D1 keeps a non-authoritative execution mirror.

Use explicit, bounded states such as `QUEUED`, `CLAIMED`, `RUNNING`, `WAITING_APPROVAL`, `RETRY_WAIT`, `COMPLETED` and `FAILED`. Store an opaque job ID, idempotency key/hash, current step/cursor, attempt count, lease/expiry, timestamps and a final receipt. Do not copy sensitive business payloads into D1. A retry must resume from a verified checkpoint and must not duplicate a business effect.

Cloudflare Workflows is for waiting, retry, orchestration and network-bound operations, not heavy CPU computation or a full Codex CLI runtime. Cron Triggers are merely wake-up/sweeper signals; they are not a substitute for durable business job state.

## 7. Delivery sequence

1. **Codex role alignment:** complete and verify the four existing role definitions against the active 16.2.18 instructions.
2. **Runtime foundation:** add a separate Worker/Workflows project, schema migrations for minimal execution metadata, health/readiness route, request authentication, idempotency and unit/contract tests.
3. **WordPress integration contract:** trace the actual plugin bootstrap and authority/service patterns; add only narrow read/stage REST capabilities with authorization tests.
4. **Data-intake pipeline:** wire Gmail/Drive and document/file intake to existing separate import staging paths; include duplicate detection and human release.
5. **ERP Copilot and specialist tools:** implement scoped query tools, source references, coordinator and compact memory retrieval.
6. **Operations intelligence:** implement discrepancy, demand and replenishment analysis and alerting as recommendations/exceptions.
7. **MCP integrations and control center:** expose approved tools and provide run state, observability and model cost/usage visibility.
8. **End-to-end verification:** test security, access denial, replay, idempotency, retries, workflow resumption, branch scope, importer separation, human approval and no autonomous posting. Deploy only after a separate Owner-controlled infrastructure configuration step.

## 8. Acceptance tests

- Protected 16.2.18 installer bytes and digest are unchanged.
- Four Codex roles consistently recognize the 16.2.18 baseline and repository-only engineering boundary.
- HMAC canonicalization, expiry, nonce replay, body hash, idempotency, payload limits and secret redaction are covered by automated tests.
- D1 migrations are repeat-safe and contain no authoritative Stockland business tables or PII fields.
- Workflow retries/resumption are bounded, observable and do not duplicate effects.
- WordPress bridge denies unauthenticated, expired, replayed, unauthorized, wrong-branch and wrong-object requests.
- Daily POS, Product Master and Receiving remain separate; Daily POS release is Branch Manager-only.
- Tests prove no agent path can approve or post POS, stock movement, receiving, journal, payroll, payment or payout operations.
- AI answers are grounded in authorized source records; recommendations are explicitly labeled and traceable.
- No production data or credentials appear in tests, logs, artifacts or provider requests.
- All CI outcomes are tied to the exact source commit. Skipped/blocked/not-run checks are not PASS.

## 9. Execution status at creation

- Dedicated Git working branch created.
- Four existing Codex agent role files updated to remove conflicting old-version assumptions and define the 16.2.18, isolated-runtime, least-privilege boundaries.
- Worker/Workflows implementation, WordPress bridge, runtime provisioning, and production deployment remain subsequent targets; they are not represented as completed by the role-file update.
- No plugin PHP/JS/CSS/SQL, installer ZIP, production site, production database, or Cloudflare account resource was changed.


## Execution update — source foundation added

- Working branch: `infra/stockland-intelligent-technology-layer-2026-11-29`.
- Pull request: [#164 — Isolate Stockland 16.2.18 intelligent technology layer](https://github.com/aistockland-web/Erp-version-16.1.89/pull/164).
- The branch is 18 commits ahead of the exact canonical base `b61cd19614a64194cc46e89a60d968f6b6695e7e` and has no commits behind it at the latest comparison.
- Added a separate Worker/Workflow source project at `infra/stockland-intelligent-layer/`.
- Added an HMAC-SHA256 signed ingress contract with timestamp expiry, unique nonce, idempotency key, body hash, strict operation allowlist and bounded body reads.
- Added D1 migrations for opaque job/Workflow references, hashes, state and short-lived nonce records only. No ERP business data or PII tables are defined.
- Added a Workflow handoff state `WAITING_FOR_ERP_BRIDGE`. This target does not process business records; the WordPress REST bridge is not yet implemented.
- Added Node security/contract tests and an exact-branch GitHub Actions workflow that runs tests, generates binding types, applies migrations to local D1, and bundles in dry-run mode only.
- The checked-in Wrangler config uses a zero UUID placeholder, disables Workers.dev and preview URLs, and does not contain an account-specific deployment target. Do not deploy it.
- Cloudflare account read-back still shows only the pre-existing asset-only `erp` Worker and no D1 database. The existing Worker was not edited and no Cloudflare resource was created.
- Test/CI state at this update: GitHub connector returned no workflow runs or combined status checks for the new exact head; therefore the tests and dry-run bundle are **NOT RUN / NOT VERIFIED** from this session. Do not treat source files or a pending CI trigger as PASS.

## Next implementation targets

1. Verify and correct the new Worker CI job, package-lock reproducibility and Wrangler configuration against the exact PR head.
2. Trace the live 16.2.18 plugin bootstrap, REST registration, authority/profile/location checks and reusable job/import services.
3. Implement the narrow WordPress bridge with HMAC verification, job ownership/scope checks, and read/stage-only operations.
4. Connect Workflows to that bridge with resumable, bounded processing and exact authorization/approval regression tests.
5. Add approved document intake and grounded read-only assistant tools, followed by MCP and operations dashboards.

No Worker was deployed; no D1 database, secret, DNS change, production host connection, live transaction or production data mutation was performed.


## Execution update — first ERP bridge integration

- Added a dedicated GET route at /wp-json/stockland/v16/agent/insights.
- The route requires the custom WordPress capability stockland_use_agent_bridge and an active Stockland ERP profile. The capability is not granted by code to any existing role; an Owner must separately provision a dedicated service user, assign only its intended location scope and add this capability to that user.
- The route delegates to the existing dashboard_insights query, so existing branch/location scope is applied. It returns only retail aggregate insights, category totals, branch totals and date trend. The recent individual-sale array is explicitly removed before the response is returned.
- The Cloudflare Workflow now has one executable operation, ERP_REPORT_READ, which calls the route over HTTPS using a WordPress Application Password from Cloudflare secret storage. The app-password identity is checked by WordPress and its custom capability/profile checks remain mandatory.
- The Worker validates the returned contract and rejects unknown fields, PII-like record arrays or invalid source/mode metadata. The response result is retained only as Workflow state for the short workflow lifecycle; D1 stores only status and opaque identifiers/hashes.
- All other operations still stop at WAITING_FOR_ERP_BRIDGE. The current source does not expose import create/commit routes or any posting authority to an agent.
- No WordPress service account, Application Password, Cloudflare secret, D1 database, custom Worker, DNS configuration or deployment has been provisioned.

### Authentication clarification

- Agent/client → Worker: HMAC-SHA256 with timestamp, nonce, idempotency key, exact body hash, bounded payload and D1 replay tracking.
- Worker → WordPress read-only insights: HTTPS plus a dedicated WordPress Application Password, enforced by WordPress authentication, the one-user custom capability and Stockland active-profile/location checks. This read-only route has no business write side effects. Any future Worker-to-WordPress mutation must use its own signed/idempotent request contract and the existing business-service approval controls; the current Application Password route must not be expanded into a generic write API.

### Exact-head CI update

- Codex role/configuration check passed on the current branch.
- WordPress bridge contract job passed: PHP 8.3 syntax lint and dedicated Python contract assertions.
- Earlier Worker run passed all eight steps: Node HMAC tests, Wrangler binding/type generation, local D1 migration and dry-run bundle. That pass applied to the Worker foundation before the latest bridge workflow extension.
- The latest exact-head Worker, PHP 8.3/8.4 security/runtime and 16.2.18 disposable WordPress/database installer/E2E jobs were still running at the time of this update. They are not recorded as PASS here.


## Exact-head verification update — current PR head

- Current PR head at this record: `54e8e0c4043cf67db49183600bafceaff0dd0d9c`.
- Intelligent Layer workflow [run 46204251720 — SUCCESS](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46204251720):
  - Worker security/local binding job: PASS — HMAC/request contract tests, Wrangler binding/type generation, clean local D1 migration and non-deploying bundle check.
  - WordPress read-only bridge contract: PASS — PHP 8.3 lint and least-privilege route contract assertions.
- Free-plan Codex configuration workflow [run 46204251791 — SUCCESS](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46204251791): devcontainer/TOML, Codex sandbox roles and policy regressions pass.
- Windows branch-folder agent contract job in [installer verification run 46204251823]: PASS.
- The cumulative WordPress/database verification workflow [run 46204251823] is still IN PROGRESS. Disposable WordPress installation and browser/business/backup/restore steps are not all complete; no overall E2E PASS is claimed.
- The PHP 8.3/8.4 fail-closed security gates [run 46204251772] are still IN PROGRESS; no overall security PASS is claimed.
- Separate earlier Worker foundation run [46203996367] was a successful eight-step pass, but run 46204251720 is the newer exact-head Worker + bridge verification.
- Repository compare remains based on exact source commit `b61cd19614a64194cc46e89a60d968f6b6695e7e`, with 28 commits ahead and 0 behind at the last comparison.

These outcomes verify source and CI behavior only. They do not establish a production deployment, a configured WordPress service account, or a live agent session.


## Repository connector branch-scope correction

During the response-contract test extraction, the GitHub file-creation connector placed two newly-created helper files on the repository default branch despite the supplied working-branch parameter. This was detected by comparing commit ancestry and verifying the PR branch did not contain those files. Both files were immediately deleted from the default branch; a read-back confirmed both paths are absent there. The final response-contract helpers and tests are now embedded in existing `src/security.js` and `test/security.test.js` files on the dedicated working branch. No ERP PHP source, installer ZIP, manifest, or production data was changed by this correction. The default branch history retains the add/delete commits; its current file tree no longer contains either helper file.


## Two-way bridge authentication update

The read-only Worker-to-WordPress call now uses both WordPress Application Password authentication and a separate HMAC-SHA256 request signature. The signed canonical fields are method, path, sorted query string, timestamp, nonce, idempotency key and SHA-256 body hash. WordPress checks a five-minute timestamp window, validates the signature with `STOCKLAND_AGENT_BRIDGE_SECRET`, atomically records each nonce in a uniquely named WordPress option, rejects replay and prunes at most 100 expired nonce entries per request. The Worker uses a separate `ERP_BRIDGE_HMAC_SECRET` secret; it is not the same value as the inbound `AUTH_SECRET` or the WordPress Application Password.

The read-only service remains GET-only and returns aggregate retail insights. No HMAC or Application Password is configured in source or CI, and no credential has been created. WordPress service-account provisioning and secret placement remain separate owner-controlled setup steps.

The current exact-head Worker/bridge CI run after this authentication update has not yet completed; only prior source-head results are valid evidence until the latest head passes again.


## Execution target — signed read-only bridge runtime acceptance and bounded retention

**Target scope:** add a real disposable WordPress REST integration test for the signed `GET /wp-json/stockland/v16/agent/insights` route; make PHP and Worker query canonicalization byte-identical; prove the service capability is not inherited from any existing role; and bound D1/Workflow state retention without changing the protected installer or production environment.

### Implementation record

- Added `ci/qa/agent_bridge_integration.php`, invoked only after the exact-source installer has been installed and the 49-key operational baseline is complete in the disposable WordPress/MySQL/MariaDB matrix.
- Synthetic QA-only fixtures cover a dedicated subscriber-based service user, active Branch Manager ERP profile, one explicit active location assignment, two branch locations and two synthetic closed-sale rows. The test removes its rows, profiles, users and nonce options in a `finally` block.
- The route matrix checks valid HMAC, missing signature, expired timestamp, invalid HMAC, replayed nonce, no dedicated capability, inactive ERP profile and an out-of-scope location. The success response must contain only aggregate insight fields, omit `recent_sales` and contain no personal/individual-sale fields.
- The test checks that no existing WordPress role receives `stockland_use_agent_bridge`, and checks the bounded `wp_options` nonce cleanup (100 expired options per request).
- Added a fixed PHP/Worker HMAC test vector. Worker query canonicalization now sorts keys and uses RFC3986 encoding to match PHP `ksort` + `http_build_query(..., PHP_QUERY_RFC3986)`.
- Added D1 metadata pruning: at most 500 expired nonce rows and 100 workflow-metadata rows older than 30 days per authenticated dispatch. Added the corresponding metadata index migration.
- Configured Workflow state retention to one day after success and three days after error. The existing bridge step remains bounded at two retries, 10-second exponential delay and 30-second timeout. No business write or approval path was added.

### Hosting and owner-controlled boundary

WordPress Application Passwords are core-supported from WordPress 5.6 and use HTTP Basic Authentication over HTTPS. The actual host must pass the `Authorization` header and permit inbound server-to-server REST API calls. InfinityFree's published free-hosting support notice states that its browser-security layer blocks automated inbound REST API/cURL/third-party API requests. If that is the current ERP origin, the production bridge is **BLOCKED by the hosting path** until the provider confirms a supported exception or the Owner selects an API-capable hosting route. Do not bypass the provider's browser-security control.

Owner-only prerequisites remain unchanged: create a dedicated WordPress service user; give it an active Stockland ERP profile and only its intended location scope; assign `stockland_use_agent_bridge` to that user only; create a revocable WordPress Application Password; configure the matching HMAC secrets in protected WordPress configuration and Cloudflare secret storage; provision a separate D1 database and Workflow binding; and verify authenticated REST reachability over the actual HTTPS host. None of those credentials or resources is provisioned by this PR.

### Verification state at this target

- Read-only Cloudflare account inventory checked 2026-11-29: **no D1 databases exist**; the only Worker script listed is the existing `erp` asset Worker. It was not changed. No new resource was created.

- Source implementation: **COMMITTED TO THE DEDICATED PR BRANCH**.
- Disposable WordPress signed-route integration: **CI PENDING** until the exact-head master-installer WordPress matrix completes.
- Worker unit tests, local D1 migration and dry-run bundle: **CI PENDING** on the new exact head.
- PHP 8.3/8.4 security/runtime and fail-closed gates: **CI PENDING** on the new exact head.
- Production hosting Application Password/Authorization-header reachability: **BLOCKED / OWNER HOST CONFIRMATION REQUIRED**.
- Cloudflare resource provisioning, secrets and deployment: **NOT RUN**.
- Protected Owner-verified 16.2.18 reference installer: unchanged; no release, merge or production install is authorized by this target.


## Execution update — 29 November 2026, exact-head verification

### Repository and protected reference

- Refreshed PR [#164](https://github.com/aistockland-web/Erp-version-16.1.89/pull/164) from GitHub rather than relying on the earlier recorded head.
- Source branch: `infra/stockland-intelligent-technology-layer-2026-11-29`; canonical base: `delivery/stockland-full-erp-completion-2026-11-11`.
- Exact base SHA at this verification: `b61cd19614a64194cc46e89a60d968f6b6695e7e`.
- Exact tested PR head before this execution-record/test update: `8c9ce1672dfbe14de2e9561014b0e865831e3a49`.
- Owner-verified immutable 16.2.18 reference remains artifact `14764621822`, inner SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`. This PR does not contain or change the protected installer ZIP. No production install, deployment, secret provisioning or live data access occurred.

### Exact-head Actions results

All listed runs were refreshed against the exact tested head above and completed successfully:

| Workflow | Run | Result |
| --- | --- | --- |
| Stockland Intelligent Layer | [46229637728](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46229637728) | PASS — Worker security/local D1 checks and WordPress read-only bridge contract |
| Codex configuration | [46229637739](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46229637739) | PASS |
| 16.2.18 fail-closed security | [46229637747](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46229637747) | PASS — PHP 8.3 and 8.4 |
| 16.2.18 security/runtime | [46229637727](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46229637727) | PASS — PHP 8.3 and 8.4 |
| 16.2.18 master-installer WordPress verification | [46229637800](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46229637800) | PASS — five disposable WordPress/database/PHP matrix jobs; artifact publication was SKIPPED for the PR event |

The signed read-only bridge integration ran successfully in all five WordPress matrix jobs. Each printed:

- PASS valid HMAC, expiry, missing/invalid signature, replay, dedicated capability, active profile, location scope and aggregate-only response.
- PASS bounded WordPress `wp_options` nonce cleanup (100 expired entries per request).
- PASS PHP/Worker canonical HMAC test vector.

The integration uses synthetic QA-only users, branch locations and closed-sale fixtures. It verifies that the response excludes `recent_sales` and personal fields. No live ERP user, sales row, secret or production database was used. The exact-head test also confirms that the custom bridge capability is not added to any existing WordPress role.

### Bridge, retry and retention review

- Worker-to-WordPress signing parity is covered by the shared canonical test vector. The Worker signs method, exact path, canonical query, timestamp, nonce, idempotency key and empty GET body hash. WordPress validates the same request components.
- WordPress replay protection uses an atomic unique `wp_options` insert keyed by a SHA-256 nonce digest. Expired entries are pruned in batches of at most 100 per request.
- Worker D1 nonce entries expire after 10 minutes and cleanup is capped at 500 rows per authenticated dispatch. D1 workflow metadata is non-authoritative and older than 30 days is pruned in batches of at most 100.
- Cloudflare Workflow binding retention is configured to one day after success and three days after error. Its ERP GET step has a 30-second per-attempt timeout, two retries with 10-second exponential backoff (three total attempts). Permanent 401/403 and other non-retryable HTTP responses terminate without repeated retries.
- Cloudflare's current Workflows documentation confirms that `retries.limit` is the number of retries in addition to the initial attempt, and that the configured `default_retention` values control persisted instance-state retention. References: [step retries](https://developers.cloudflare.com/workflows/build/sleeping-and-retrying/), [Workflow retention configuration](https://developers.cloudflare.com/workers/wrangler/configuration/), [Workflow limits](https://developers.cloudflare.com/workflows/reference/limits/).
- D1 migration schemas contain only opaque job/instance identifiers, hashes, operation/status and timestamps, plus nonce/expiry metadata. No ERP business rows, inventory balances, financial journals, payroll, payment or PII columns are present.

### Current Cloudflare account inventory — read only

Inventory was refreshed on 29 November 2026:

- Existing Worker `erp`: asset-only (`has_assets=true`, `has_modules=false`); invocation logs enabled and query-string redaction enabled.
- D1 databases: 0.
- Cloudflare Workflows: 0.
- No new service resources or secrets were created. The existing `erp` Worker was not changed.

The checked-in Worker configuration remains intentionally undeployable: `workers_dev=false`, `preview_urls=false`, and the D1 binding retains its zero-UUID local placeholder. No production or preview deployment was attempted.

### WordPress Application Password and host compatibility

WordPress core Application Passwords are supported from WordPress 5.6 and authenticate REST calls with HTTP Basic Authentication over HTTPS. The actual hosting path must preserve the `Authorization` header and allow server-to-server REST requests. Reference: [WordPress REST authentication](https://developer.wordpress.org/rest-api/using-the-rest-api/authentication/) and [Application Passwords](https://developer.wordpress.org/advanced-administration/security/application-passwords/).

The repository README records that InfinityFree free-hosting browser security blocks automated REST/API clients. A separate hosting path was reported in an older Owner handoff, but the current origin/host and its ability to accept authenticated server-to-server REST requests have not been independently verified. Therefore Application Password support is **CODE-SUPPORTED / HOST PATH NOT VERIFIED**. Do not attempt to bypass provider browser-security controls. No credential should be created until the actual host is confirmed as API-capable.

### Reproducibility finding

`infra/stockland-intelligent-layer/package.json` pins Wrangler directly to `4.169.0`, but there is no committed `package-lock.json`; the current Worker CI uses `npm install`. Direct dependency version is pinned, but the full transitive dependency graph is not yet lockfile-reproducible. This is **OPEN** and must be corrected before provisioning or deployment. No deployment is authorized or attempted.

### Next safe target — document-intake contract guardrails

The next implementation target is a connector-gated document-intake contract, not a new importer:

1. The authorized ERP user must explicitly select the destination. The model must not infer a posting destination from an attachment.
2. Daily POS remains its existing `DAILY_SALES` preview/staging path. Only the assigned Branch Manager can release a READY/PARTIAL job; uploading or validating never releases it.
3. Product Master remains its separate `PRODUCT_MASTER` preview/staging path. Management/Owner retain its existing commit authority. Product Master cannot set stock quantities; physical stock belongs to Warehouse Receiving.
4. Receiving remains the approved Central Warehouse purchase-order flow: Management entry, independent Owner approval, then an active Warehouse Manager records actual accepted quantities against the approved PO. Legacy free-form receipt creation/completion returns `purchase_order_required` and HTTP 409.
5. The Worker currently accepts only the opaque `erp_job_id` and allowlisted operation; `INTAKE_VALIDATE` remains `WAITING_FOR_ERP_BRIDGE`. No Worker route calls the Daily POS release, Product Master commit, PO receive, or a generic SQL/CRUD endpoint.
6. Connector reads must be read-only and scoped to approved Gmail labels/Drive folders. Do not mark, move, label, delete, send or reply to mail. Keep attachment bytes out of D1, logs, provider model prompts and unapproved storage. Preserve source identity and SHA-256 in a controlled audit record; retain the original file only in an Owner-approved encrypted/private storage path.
7. The current ChatGPT tool inventory exposes Gmail actions but no Google Drive connector. No mailbox was read and no OAuth app credentials exist in this repository. End-to-end Gmail/Drive intake is therefore **BLOCKED** until a supported Drive connector and approved runtime OAuth/storage path exist.

Regression coverage has been added to `ci/qa/test_intelligent_agent_bridge_contract.py` to keep the three existing import/receiving paths separate and to ensure the external intake operation remains disabled until its own bridge contract and tests exist. This is a static contract guard, not proof of a working Gmail/Drive connector.

### Owner-controlled prerequisites still open

- Dedicated WordPress service account with an active ERP profile and only its intended branch/location scope.
- Assign `stockland_use_agent_bridge` to that service account only; do not add it to existing roles.
- Create a revocable WordPress Application Password for that account.
- Configure separate secrets: Cloudflare `AUTH_SECRET`, Cloudflare `ERP_BRIDGE_HMAC_SECRET`, WordPress `STOCKLAND_AGENT_BRIDGE_SECRET`, and the ERP Application Password in Cloudflare secret storage. None is committed or provisioned.
- Verify the actual WordPress host supports authenticated server-to-server REST over HTTPS.
- Recheck Cloudflare account inventory, plan/limits and official documentation immediately before any D1/Workflow provisioning. The current inventory is zero D1/Workflow resources.
- Add a committed lockfile and switch CI to a clean `npm ci` workflow before any deployment.

### Notion execution record

The controlling Notion pages were searched and read. The workspace's previously reported block quota prevents reliable creation/appending of a new execution record; no new Notion page was created. This repository plan and PR remain the current engineering record until the Notion quota is resolved.


## Execution target — deterministic Worker dependency lock

**Target opened:** 29 November 2026  
**Base source SHA:** `369577a8e9178e7b3eaf30c56cdfa93951e79c1f`  
**Target branch:** `infra/stockland-intelligent-technology-layer-2026-11-29`  
**Scope:** Generate the npm lockfile from the exact Node 22 CI checkout, review the resolved dependency graph, commit the lockfile, and change the Worker verification job from `npm install` to `npm ci`.

**Reason:** The direct Wrangler dependency is pinned to `4.169.0`, but the project previously had no committed `package-lock.json`; therefore transitive dependencies were not reproducible across CI runs. This must be closed before any Cloudflare provisioning or deployment.

**Expected files:** `.github/workflows/stockland-intelligent-layer.yml`, `infra/stockland-intelligent-layer/package-lock.json`, and this execution plan.

**Acceptance:** The lockfile is generated by npm in the exact Node 22 CI environment; the lockfile is reviewed for the pinned Wrangler version and package integrity; a follow-up exact-head run must pass `npm ci`, Worker unit tests, Wrangler type generation, local-only D1 migrations, and Worker dry-run bundling. No remote deployment, secrets, D1 database, Workflow resource, ERP transaction, or protected installer change is part of this target.

**Safety:** Keep the original 16.2.18 reference installer unchanged. Keep the branch and PR review-only. Do not use Codespaces, production credentials, paid services, or external business data. Do not enable any business write operation.

**Notion record:** The controlling Notion decisions were fetched and reviewed, but the workspace currently prevents creation/appending of a durable execution block due its block quota. This repository plan is being used as the execution record until that quota is resolved.

**Status before implementation:** IN PROGRESS — exact-head lockfile bootstrap job committed; generated lockfile not yet reviewed or committed; final `npm ci` gate NOT RUN.


### Execution update — deterministic Worker dependency lock

- The exact-branch bootstrap checkout was `295a356290fb336404d65017b2841db094ed9ef6`; its source-tree SHA was `178975bca0fcbcf4be9d324abd8ee23533f2e240`.
- Node/npm used by the generator: Node `v22.23.5`, npm `10.9.9`.
- Generated `package-lock.json`: lockfile format v3, 134 package records, Wrangler remains exactly `4.169.0`, file size 68,474 bytes, SHA-256 `b0c16546c7eab4c75b60e3eaa370de09ff64793a5a7b2db618e234bf9f63cb6b`.
- Exact-source bootstrap workflow [run 46232441351](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46232441351) passed the generated-lockfile clean install (`npm ci`), Worker tests, Wrangler type generation, local D1 migration, and dry-run bundle. The job also committed the generated file to this isolated branch; commit `330ce8ffea25d5da66e2824badfaf18acdc9dbff` (`build: lock Worker dependency graph [skip ci]`).
- Artifact `15298302195` contains the exact lockfile and source receipt; outer artifact SHA-256 `48f632bdf8728909f09d5446f8ac7594c47fa2696d224d96bbb636202f7e9534`.
- The temporary lockfile bootstrap job is being removed now. The permanent Worker CI install step will use `npm ci` against the committed lockfile.
- Final exact-head CI after removing the bootstrap job and switching the permanent workflow to `npm ci`: **PENDING**.
- No deployment, resource creation, secret provisioning, production data access, or protected installer modification occurred.


### Execution update — lockfile finalization and workflow isolation

- The lockfile is committed at `330ce8ffea25d5da66e2824badfaf18acdc9dbff`; the branch copy is 68,474 bytes, lockfile v3, 134 package records, and pins Wrangler `4.169.0`.
- The temporary lockfile bootstrap job has been removed. The permanent Worker job now uses `npm ci --no-audit --no-fund`.
- During the final workflow review, an escaped expression was found in the concurrency group: `\${{ github.event.pull_request.number || github.ref }}`. That made the group literal rather than PR-specific and could cause unrelated runs to cancel one another. The final workflow commit will correct it to a real GitHub Actions expression, `${{ github.event.pull_request.number || github.ref }}`.
- Current pre-fix source head: `561b69b40f02523bfe1f55f04a83082008a493f6`.
- Final exact-head verification after the concurrency correction: **PENDING**.


## Exact-head verification — 29 November 2026

**Tested PR head:** `1dbcbfa1b9d8aa6597428d2a75318e2781a9e728`  
**Canonical base:** `delivery/stockland-full-erp-completion-2026-11-11` at `b61cd19614a64194cc46e89a60d968f6b6695e7e`  
**PR:** [#164](https://github.com/aistockland-web/Erp-version-16.1.89/pull/164), open, Draft, unmerged.

All exact-head workflows associated with this PR head completed successfully:

| Gate | Exact-head run | Result |
| --- | --- | --- |
| Intelligent Layer | [46232675922](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46232675922) | PASS — `npm ci`, 18 Worker tests, Wrangler types, local D1 migration and Worker dry-run |
| Codex configuration | [46232676002](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46232676002) | PASS |
| Fail-closed security | [46232675917](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46232675917) | PASS — PHP 8.3 and 8.4 |
| Security/runtime | [46232675924](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46232675924) | PASS — PHP 8.3 and 8.4 |
| Master-installer WordPress verification | [46232675926](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46232675926) | PASS — five disposable WordPress/database/PHP jobs and Windows folder-agent contract; artifact publication SKIPPED for PR event |

The signed read-only bridge integration passed in the five disposable WordPress/database/PHP jobs. The test covers valid HMAC, missing/expired/invalid signatures, replayed nonce, dedicated capability, active/inactive profile, in-scope/out-of-scope location, aggregate-only response with personal fields and `recent_sales` excluded, bounded nonce cleanup, and the PHP/Worker canonical HMAC vector. The test uses synthetic QA-only data.

The final Worker workflow now uses the committed lockfile with `npm ci`. The concurrency group expression is valid and scoped to the PR number (or branch ref for push runs), preventing unrelated PR executions from sharing a literal group.

The master-installer verification workflow builds a disposable test package from the PR checkout to exercise the existing install/upgrade test harness; it does not publish a PR installer artifact. The protected Owner-verified reference artifact `14764621822` and inner SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601` remain unchanged. The PR changed-file list contains no installer ZIP.

**Disposition:** READ-ONLY INTELLIGENT LAYER BASELINE TESTED PASS. PR remains Draft and unmerged. This does not authorize deployment, credential provisioning, production installation, or business posting.

**Remaining external prerequisites:** dedicated WordPress service account with active scoped ERP profile; one-user-only capability assignment; revocable Application Password; separate HMAC secrets in approved secret storage; owner-confirmed API-capable HTTPS host with Authorization-header preservation; and separate Cloudflare D1/Workflow resources. Cloudflare inventory remains 0 D1 and 0 Workflows; existing `erp` Worker remains asset-only. No secrets or resources were created.

**Next target:** design and test a connector-gated document-intake contract only. Gmail/Drive source access and private file storage remain blocked until an approved Drive connector and an Owner-approved encrypted/private storage path are available. The existing Daily POS, Product Master, and Receiving staging paths remain distinct; no automatic release, commit, receipt, inventory movement, journal, payroll, payment, or payout is enabled.


## Execution target — connector-gated document-intake contract (29 November 2026)

**Target opened against PR head:** `75700a28fe7ae060ea1f0ed62c37045545eafa59`  
**Canonical base:** `delivery/stockland-full-erp-completion-2026-11-11` at `b61cd19614a64194cc46e89a60d968f6b6695e7e`  
**PR:** [#164](https://github.com/aistockland-web/Erp-version-16.1.89/pull/164), open, Draft, unmerged.

### Pre-target review

- Read the current dated directive at the top of `AGENTS.md` and the complete latest intelligent technology-layer execution plan from the exact PR branch.
- Searched and read the applicable Notion decisions: [Source Intake Fail-Closed Correction — 14 Nov 2026](https://app.notion.com/p/4186db0f767e81a5964de4ec57246ca4), [Cloudflare Free Plan & Exact 16.2.18 Environment — 14 Nov 2026](https://app.notion.com/p/4186db0f767e81e8a860dedddd3f8cd3), [Canonical Release Audit & Acceptance Gates](https://app.notion.com/p/3fc6db0f767e81f2a3bbe644048054f9), and [16.2.13 Cumulative Deep Audit & Release Reconciliation — 9 Nov 2026](https://app.notion.com/p/4136db0f767e81ee87cec44eac9c4340). No newer matching document-intake decision was returned by the workspace search. The Notion workspace's existing block quota still prevents creation/appending of a durable execution record; this repository plan is the execution record until that quota is resolved.
- Refreshed PR metadata, changed-file list, branch ref, discussions, reviews, review threads, exact-head workflow runs and job logs. PR #164 has no comments, reviews or inline review threads at this checkpoint.
- The protected Owner-verified installer remains artifact `14764621822`, inner SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`. The PR changed-file list contains no installer ZIP.

### Exact-head signed read-only bridge verification

All five latest PR-triggered workflows associated with exact head `75700a28fe7ae060ea1f0ed62c37045545eafa59` completed successfully:

| Gate | Run | Result |
| --- | --- | --- |
| Stockland Intelligent Layer | [46233034703](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46233034703) | PASS — Worker security, local-only D1 migration, dry-run bundle and WordPress bridge contract |
| Codex configuration | [46233034736](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46233034736) | PASS |
| 16.2.18 security/runtime | [46233034712](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46233034712) | PASS — PHP 8.3 and 8.4 |
| 16.2.18 fail-closed security | [46233034665](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46233034665) | PASS — PHP 8.3 and 8.4 |
| Master-installer WordPress verification | [46233034660](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46233034660) | PASS — five disposable WordPress/database/PHP matrix jobs; PR artifact publication skipped |

The signed WordPress read-only bridge integration passed in all five matrix jobs. Each job log confirms valid HMAC; missing, expired and invalid signatures rejected; nonce replay rejected; dedicated capability required; active profile required; out-of-scope location rejected; aggregate-only response with `recent_sales` and personal fields excluded; bounded `wp_options` nonce cleanup; and PHP/Worker canonical HMAC parity. Synthetic QA users, locations and closed-sale fixtures only. The integration also verifies the bridge capability is not assigned to any existing WordPress role by default.

The master-installer logs contain expected 4xx/5xx observations during the explicitly labelled 16.2.13 pre-upgrade baseline phase, including the legacy procurement receipt failure. The same receipt workflow passed with HTTP 200 and replay protection in the exact 16.2.18 disposable installation; the in-place upgrade, 86-table snapshot comparison, gated HR migration and resilience checks then passed. These expected legacy baseline observations are not current 16.2.18 failures and are not silently relabelled as successful baseline transactions.

### Next target scope

Create a machine-readable, **contract-only and disabled** document-intake specification plus static regression tests. This target does not implement a connector, file downloader, OCR/model pipeline, importer, new WordPress REST route, or business mutation.

Expected files:
- `infra/stockland-intelligent-layer/contracts/document-intake.v1.json`
- `ci/qa/test_document_intake_contract.py`
- `infra/stockland-intelligent-layer/README.md`
- This execution plan.

Acceptance requirements:
1. Gmail and Google Drive are declared read-only and restricted to Owner-approved labels/folders. No mark-read, label, move, delete, send, reply, share, create or update operation is permitted. The current runtime connector inventory has Gmail actions but no supported Google Drive connector; neither mailbox nor Drive content is read by this target.
2. The authorized ERP user must explicitly select exactly one destination: `DAILY_SALES`, `PRODUCT_MASTER`, or `RECEIVING`. Missing, ambiguous or unsupported destination fails closed. The model may suggest but must never infer or select a destination.
3. Daily POS intake can only prepare a preview for the existing `/wp-json/stockland/v16/import/daily-sales/preview` path. It cannot call the commit/release path; the assigned Branch Manager remains the final and sole Daily POS release approver.
4. Product Master intake can only prepare a preview for the existing `/wp-json/stockland/v16/import/products/preview` path. It cannot call commit; existing Management/Owner authority remains in force. Product Master must never set physical stock quantities.
5. Receiving remains the existing Central Warehouse purchase-order process: Management entry, separate Owner approval, then an active Warehouse Manager records actual accepted quantities against an approved PO. Free-form receipt creation/completion remains rejected with `purchase_order_required` / HTTP 409. The external intake layer cannot invoke the receive route.
6. Attachment bytes, message bodies and document content must not enter Worker requests, D1, execution logs, model prompts or unapproved storage. Source identity and content SHA-256, if later captured, belong only in an approved ERP-controlled audit record. File download remains disabled until an Owner-approved encrypted/private storage path and recovery controls exist.
7. Worker dispatch remains limited to `erp_job_id` and `operation`; `INTAKE_VALIDATE` remains `WAITING_FOR_ERP_BRIDGE`. No generic SQL/CRUD, direct MySQL, or business posting endpoint is added.
8. Static tests verify the contract against the existing WordPress import/receiving routes and the Worker allowlist/inert workflow behavior. Static contract tests are not described as live Gmail/Drive integration tests.

**Safety:** no production files/data, user mail, Drive content, personal/HR/customer/supplier data, OAuth credentials, secrets, private storage, Cloudflare resources or deployments. Do not alter the existing `erp` asset Worker. No change to POS/Product Master/Receiving business approval or posting behavior.

**Status at target opening:** signed read-only insights integration PASS on exact head; document-intake connector execution BLOCKED by absent supported Drive connector and unapproved encrypted/private file storage; contract-only implementation NOT YET COMMITTED.


### Execution result — connector-gated document-intake contract

**Implementation code head:** `e6760e02bb85cd69372ed4da8601a2dbd95259d1`  
**PR:** [#164](https://github.com/aistockland-web/Erp-version-16.1.89/pull/164), still open and Draft.

Committed target files:
- `infra/stockland-intelligent-layer/contracts/document-intake.v1.json` — machine-readable, explicitly disabled contract.
- `ci/qa/test_document_intake_contract.py` — nine static fail-closed tests covering source scope, explicit destination, all three existing ERP paths, inert Worker intake operation, content/PII exclusions and Owner gates.
- `infra/stockland-intelligent-layer/README.md` — operational boundaries and enablement prerequisites.
- `.github/workflows/stockland-intelligent-layer.yml` — runs both bridge and document-intake static contract tests on the feature branch and PR.
- This plan — target opening and result record.

Relevant commits:
- Plan-first target record: `ccaa336fb321c125bd87986c2416782f13354f71`
- Contract manifest: `bd1c3506e7bfa445ac286ec1eec52d474c394b4d`
- Static test: `c53a3f4d6da4a745d2bd39b89084e8e5bf2e8060`
- CI wiring: `700b4f83491b4b5a191f72a2a522e1121ecee93d`
- Manifest format correction: `1a53940517413c49aacbaf2c5aeb1c4d010c443e`
- README boundaries: `dc6420e3671607a51b70ea6a8089050e6ced85cc`
- Test root-cause fix: `e6760e02bb85cd69372ed4da8601a2dbd95259d1`

### Exact-head CI evidence on implementation head `e6760e02bb85cd69372ed4da8601a2dbd95259d1`

| Gate | Run | Result |
| --- | --- | --- |
| Intelligent Layer, including Worker and both Python contract suites | [46234743131](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46234743131) | PASS — 18 Worker tests; 20 Python tests; Wrangler types; local-only D1 migration; dry-run bundle |
| Codex configuration | [46234743075](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46234743075) | PASS |
| PHP 8.3/8.4 security and runtime | [46234743157](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46234743157) | PASS |
| PHP 8.3/8.4 fail-closed security | [46234743096](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46234743096) | PASS |
| WordPress/database/PHP/browser/upgrade acceptance | [46234743107](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46234743107) | PASS — all five disposable matrix jobs plus Windows branch-folder contract job |

The first contract-test attempt, run [46234667062](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46234667062), exposed one test-only failure: the static receiving-route matcher used a double-escaped regex literal and did not match the actual PHP route string. The full job log was read. The test was corrected to match the repository's actual literal; no PHP business code was changed. The exact implementation-head rerun above passed all 20 Python tests.

The five final WordPress matrix logs each independently confirm the signed read-only bridge tests passed: valid signature, expiry, missing/invalid signature, replayed nonce, dedicated capability, active profile, assigned-location scope, aggregate-only response, bounded nonce cleanup and PHP/Worker canonical HMAC parity. They also confirm the 16.2.18 synthetic procurement receipt and replay returned HTTP 200. MySQL 8's 16.2.13 pre-upgrade baseline section records the expected legacy receipt HTTP 500; the harness labels it as expected baseline behaviour, then the 16.2.18 post-upgrade path and snapshot/resilience checks pass. No failure was hidden or reclassified.

The master-installer workflow's `Publish downloadable one-pack installer artifact` job was **SKIPPED** for this PR. Disposable test builds/evidence were not promoted. The protected Owner-verified installer artifact `14764621822` and digest `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601` remain the immutable reference; the PR changed-file list contains no installer ZIP.

### Target disposition

| Item | State |
| --- | --- |
| Signed read-only insights route and disposable integration | PASS |
| Connector-gated document-intake contract and static regression tests | PASS |
| Daily POS / Product Master / Receiving separation | PASS — contract matches existing routes and authorities |
| Gmail ERP-runtime OAuth and Owner-approved label scope | NOT CONFIGURED |
| Google Drive connector and Owner-approved folder scope | BLOCKED — no supported Drive connector in current tool inventory |
| Owner-approved encrypted/private file storage, key rotation, recovery and encrypted backup | BLOCKED — not provisioned or approved |
| Actual Gmail/Drive intake, attachment download, OCR or file parsing | NOT RUN / DISABLED |
| Cloudflare D1/Workflow provisioning, secrets and deployment | NOT RUN — no provisioning authorized; account inventory will be rechecked before any future provisioning |
| Live ERP / production data / production credentials | NOT ACCESSED |
| PR merge, formal release, install or deployment | NOT PERFORMED |

Remaining Owner-controlled prerequisites for the existing read-only Worker bridge are unchanged: a dedicated WordPress service user with an active scoped ERP profile/location; assignment of `stockland_use_agent_bridge` to that user only (never an existing role); its WordPress Application Password; matching inbound/outbound HMAC secrets in the supported WordPress environment and Cloudflare secret store; and separate Cloudflare D1/Workflow resources. No credential or resource was created.

Document-intake enablement additionally requires Owner-approved Gmail labels and runtime OAuth, a supported Drive connector and folder scope, encrypted private storage plus key/recovery/backup controls, an explicit destination-selection UI and exact-head integration/security tests. Until then, no mailbox or Drive content is read and the Worker `INTAKE_VALIDATE` operation remains inert.

**Next engineering target after this contract:** grounded read-only ERP intelligence beyond the existing aggregate insights route. It must be separately planned and must not add generic SQL/CRUD or business write capabilities.


## Execution target — Agent Configuration Room foundation (30 November 2026)

**Target branch:** `infra/stockland-intelligent-technology-layer-2026-11-29`  
**Product boundary:** existing Stockland ERP 16.2.18; protected reference installer remains immutable.

### Planned implementation

Deliver the first ERP-native Agent Configuration Room increment in the existing PWA and WordPress/PHP control plane:

- A Management/Owner-only configuration page using the existing `stockland_manage_settings` capability.
- A versioned agent registry stored as configuration metadata in the existing WordPress options store; no new ERP business tables.
- Specialist templates for Product/Catalog, Inventory/WMS, Retail/POS, Wholesale/Procurement, Finance Intelligence, HR/Payroll, Management Intelligence, Data Intake and Operations/Reconciliation.
- A capability catalogue that marks only the existing aggregate-only retail insights capability as available. Other capabilities remain planned and unassignable.
- Model-provider preferences without API-key or credential fields. Providers remain unconfigured until a separately secured Model Gateway exists.
- Draft, suspended and retired configuration states. Activation is fail-closed while the Worker runtime is source-only and undeployed.
- Configuration-only validation, explicitly not a live model evaluation or an agent execution.
- Append-only audit events for create/update/validation; no business transaction or approval route is added.

### Expected source changes

- `src/stockland-erp-app/includes/rest/class-rest-app.php`: scoped GET/POST configuration endpoints; strict allowlists; no generic SQL/CRUD; configuration validation; audit events.
- `src/stockland-erp-app/assets/app.js`: native Agent Configuration Room navigation, registry view, specialist templates, edit/duplicate/retire, save and configuration-validation interactions.
- `ci/qa/test_agent_platform_room_contract.py`: contract assertions for authorization, supported capability set, non-executable states, audit and UI integration.
- `.github/workflows/stockland-intelligent-layer.yml`: exact-source PHP/JavaScript and control-plane contract checks.
- This document: implementation and exact-head verification receipt.

### Acceptance and safety boundary

- Only Owner and Management profiles with the existing settings capability can use the configuration endpoints.
- Unknown configuration fields, unapproved capabilities, unsupported roles, secrets and an ACTIVE status are rejected.
- The only assignable capability is the already implemented scoped read-only aggregate insight tool. It does not grant data access by itself; the existing dedicated service-user/WordPress bridge controls remain mandatory.
- The room cannot approve/release/post POS, Product Master, Receiving, stock movements, journals, payroll, payouts or payments.
- No new service resources, secrets, provider calls, Gmail/Drive content reads, production data access, installer rebuild, merge, release or deployment are part of this target.
- Runtime execution, orchestration, compact memory, knowledge connectors, real model evaluation and operational observability remain subsequent work and must not be shown as available.

**Target disposition at opening:** PLANNED — no implementation changes in this record yet.


## Implementation update — ERP-native Agent Configuration Room foundation

- Added a Management/Owner control-plane interface in the existing 16.2.18 PWA, gated by the existing `stockland_manage_settings` capability.
- Added strict configuration endpoints for registry read, agent profile save and configuration-only validation. Profiles are metadata in an existing WordPress option; no new ERP business tables, alternate identity system, generic CRUD or SQL tool were added.
- Added nine specialist templates, a capability/tool catalogue, provider preferences and explicit knowledge/runtime readiness states. Only the already implemented aggregate-only retail insights capability is assignable.
- Added Draft, Suspended and Retired configuration states. The API rejects Active; no activation, model call, provider request or workflow execution is possible from the room.
- Agent configuration changes and validation receipts append to the existing Stockland audit chain. Saves use a bounded advisory lock and database transaction.
- Added static control-plane contract tests and exact-source JavaScript/PHP checks to the intelligent-layer workflow.
- The room's Validate Configuration action is a deterministic metadata check only. It is not the Evaluation Centre, a live model evaluation or an agent run.

### Remaining platform work

The complete platform is not yet finished. Specialist runtime/orchestration, provider adapters and protected secret storage, approval-aware workflow execution, knowledge connectors, approved Gmail/Drive intake, persistent compact memory, the real Evaluation Centre, MCP exposure, operational observability, Cloudflare resource provisioning and authenticated live-host bridge setup remain subsequent targets. The current Worker stays undeployed, provider credentials remain absent, and no production ERP data or installer bytes are changed.

### Exact-head acceptance for this increment

Record the implementation commit and exact Actions outcomes after the branch update. Pending, skipped or not-run checks must not be called PASS.


### First exact-head CI correction

The first run on implementation head `66a4471eb552ba4d7074c2e04fd85ceee867f1ae` passed PHP 8.3 syntax and Worker checks but failed the newly added Node syntax step because a single-quoted UI string contained an unescaped apostrophe. The failure was confined to new PWA presentation text; no ERP business route or installer file was changed. The registry loader was also hardened so an unavailable registry shows a retry state instead of continuously retrying. Both corrections are included in the next exact-head commit; the full job must pass before this increment is treated as verified.


### Exact-head verification — Agent Configuration Room implementation

**Implementation commit:** `5dbba16833355154424139cef361644f3d190381`  
**Workflow:** [Stockland Intelligent Layer run #46326888115](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46326888115) — **SUCCESS**.

| Check | Exact result |
|---|---|
| PHP 8.3 syntax — `class-rest-app.php` | PASS — no syntax errors |
| Node 22 syntax — ERP PWA `app.js` | PASS |
| Python bridge, document-intake and Agent Room contracts | PASS — 27 tests |
| Worker HMAC/request contracts | PASS |
| Wrangler binding/type generation | PASS |
| D1 migrations | PASS — applied to the local CI simulator only |
| Worker bundle | PASS — dry-run only; no deployment |

The initial run on the preceding code commit failed at the Node syntax step because a new UI help sentence contained an unescaped apostrophe. The sentence was corrected, the failed retry-loop behavior was guarded, and the corrected exact-head run above passed both jobs. No ERP business rule or production installer was changed in that correction.

**Verified scope:** PHP syntax, JavaScript syntax, source-contract assertions, Worker tests, local D1 migration and dry-run bundling. This is not authenticated live-host acceptance, a deployed Agent Platform, an end-to-end model call, or production authorization.


## Execution target — branch-scoped inventory summary read contract (30 November 2026)

**Opening source:** PR #164 head `eca72d8f753f0cddd73ce0f528228086646308db`; canonical base `b61cd19614a64194cc46e89a60d968f6b6695e7e`.

### Objective

Close the implementation and verification gap for the second narrowly scoped ERP read-only intelligence operation, `ERP_INVENTORY_SUMMARY_READ`. Its PHP route and Worker handler are already present on the opening branch head, but they are not accepted until the contract, regression suite and exact-head CI pass.

### Required behavior

- Only authenticated `GET /wp-json/stockland/v16/agent/inventory-insights` is exposed; no query filters, generic SQL, CRUD, file intake or write route.
- The bridge service identity must have an active, explicitly assigned branch-scoped Stockland ERP profile and at least one active location. Owner, Management and Auditor company-wide profiles are not eligible for this service identity, even if the custom bridge capability is manually assigned.
- The existing `stockland_use_agent_bridge` capability remains per-user only and is never added to existing roles.
- The fixed aggregate query reads the ERP stock ledger, active reservations and in-transit transfer quantities. It returns at most 50 assigned locations and no SKU, variant, product, transfer, employee, customer, supplier, payroll or other person-level rows.
- Active Product Master SKU count is a global catalog count repeated as context per authorized location; the top-level total counts it once, not once per location. Physical, reserved, available, inbound and over-reserved location metrics are summed across the authorized locations.
- Worker response validation requires exact keys, unique location IDs, consistent catalog counts, finite quantities and matching aggregate totals. Response bytes remain bounded. The operation remains read-only and source-only.
- The existing retail-insights route keeps its separate period/location query contract. Daily POS, Product Master and Receiving remain separate and unchanged.

### Regression and acceptance

- Add the missing machine-readable inventory-summary contract referenced by the existing Python suite.
- Correct the document-intake static assertion so the inert intake operation remains blocked while the two explicitly implemented read-only operations remain allowed.
- Extend disposable WordPress integration with synthetic-only negative authorization cases, inventory HMAC/replay checks, assigned-location isolation, aggregate reconciliation and forbidden-field assertions.
- Test the global catalog-count total across multiple locations in Worker unit tests.
- Run Worker/Python contracts, PHP lint, WordPress/database/browser acceptance, PHP 8.3/8.4 runtime/security and fail-closed gates on the exact branch head. Read all failures and repair root causes.
- No external account resources, credentials, model providers, production data, installer artifact, release, merge or deployment are part of this target.

**Opening evidence:** Intelligent Layer push run [#46361740791](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46361740791) failed on `eca72d8f753f0cddd73ce0f528228086646308db`. Full WordPress bridge contract job log identified two test/contract defects: the referenced inventory contract file was missing, and the document-intake test still expected the former single-operation Worker condition. PHP lint, JavaScript syntax, Worker tests, Wrangler type generation, local D1 migration and dry-run bundle passed in that run. This target remains **IN PROGRESS / NOT ACCEPTED** until corrected exact-head CI evidence is recorded.


### Implementation review — inventory aggregate semantics and Agent Room capability parity

**Review source:** PR #164 opening head `260773106b05c9380f360c7285e7ce1326e516da`.

- The first inventory integration failure at [run #46361740791](https://github.com/aistockland-web/Erp-version-16.1.89/actions/runs/46361740791) was read in full. It was a missing contract file plus a stale document-intake assertion; the current branch contains the contract and the two-operation assertion.
- A subsequent source review found that the Worker validator summed the global Product Master catalog count across every location, while the PHP endpoint intentionally counts that global catalog once in top-level totals. The validator is corrected to require the same catalog count on each location, compare the top-level value once, and sum only location metrics.
- The regression suite now covers multi-location consistency, a correctly single-counted global catalog, double-count rejection, inconsistent per-location catalog counts, empty scope, forbidden row-level fields, mismatched totals and the 50-location bound.
- The Agent Configuration Room catalogue and validator expose two assignable read-only capabilities now implemented by explicit scoped contracts: retail aggregate insights and branch-scoped inventory summary. UI help text is aligned; all other capabilities remain planned/disabled. Audience selection still grants no ERP access and does not replace the dedicated service-account authorization.
- Exact-head Worker, Python, PHP, disposable WordPress/database/browser, PHP 8.3/8.4 security and fail-closed workflows are **PENDING** for the corrected commit. The preceding run #46326888115 tested the earlier Agent Room implementation commit only; it is not evidence for the inventory contract.
- No production ERP data, Owner credentials, Cloudflare resource, installer, live site, or business transaction was accessed or changed.


## Integrated 16.2.18 installer composition — 30 November 2026

The Agent and Technology layer is now an explicit part of the **same one-pack 16.2.18 maintenance installer**, not a competing product or a stand-alone WordPress integration ZIP.

- The existing ERP plugin remains the one application and system of record. Its ERP-native Agent Configuration Room, specialist templates, role/audience configuration, capability catalogue, audit trail, signed read-only retail insights route and aggregate inventory route are included in the plugin source.
- The deterministic master-installer builder additionally packages the reviewed Cloudflare Worker/Workflows source under `resources/intelligent-layer/worker/` inside the same installer ZIP. The bundle includes Worker entry, HMAC/security logic, bounded Workflow orchestration, retention helper, D1 metadata-only migrations, read-operation and disabled-intake contracts, pinned npm lockfile, tests, Wrangler template and runbook.
- The service source is present in the WordPress plugin archive for one-pack distribution and traceability. It is **not executed by PHP**, does not connect to ERP MySQL and does not deploy itself. Cloudflare Worker, D1 and Workflow resources remain separately provisioned infrastructure, requiring explicit Owner control and current account/plan verification.
- The Agent Configuration Room is still configuration-only. The only assignable capabilities are the tested, scoped, aggregate-only retail insights and inventory summary reads. Agent activation, model calls, document download, Gmail/Drive ingestion, business writes and posting remain disabled.
- The four `.codex/agents` files remain repository engineering configuration, not customer-facing installer payload. No Developer Agent or self-editing production agent is installed.
- The separate Workbench overlay ZIP is not used as the master package source: its duplicated installer copies have conflicting digests, and its direct OpenAI provider gateway is not part of the selected no-model-spend/Worker-boundary runtime. The safe ERP-native Agent Configuration Room and tested Worker source are instead bundled by the canonical builder.
- New package identity is the exact tested source checkout, regenerated manifest, installer SHA-256 and Actions artifact ID. The original Owner-verified reference artifact `14764621822` / SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601` remains immutable and separate.
- PR verification will upload a draft Actions artifact only after the full disposable WordPress/PHP/database and Windows-folder checks pass. It will not create a GitHub Release/tag, merge the PR, install or deploy to production.

### Installer acceptance gates

1. The plugin version header, runtime constant and manifest all remain `16.2.18`.
2. Archive CRC, exact member inventory and SHA-256 of each plugin and Worker source file match the exact source checkout.
3. The Worker bundle includes no `.dev.vars`, real credentials, private keys, application data, D1 production identifiers, or deployed Cloudflare resource.
4. D1 migrations remain limited to opaque workflow/idempotency and nonce metadata; no business ledger, stock, finance, payroll, payment or personal record tables.
5. The WordPress installer E2E continues to install the same single plugin archive and verifies the Agent Configuration Room/read-only bridge while the Worker source remains inert.
6. The Actions maintenance artifact is distinct from the immutable reference installer; its SHA-256 and artifact ID are recorded without a formal Release or production action.
