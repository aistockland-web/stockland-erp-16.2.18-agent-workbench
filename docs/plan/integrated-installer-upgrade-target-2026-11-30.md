# Integrated Stockland ERP 16.2.18 agent/technology installer target

**Working branch:** `upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30`  
**Integration base:** `work/agent-native-integration` at `5f6fdbd386d28066dbbd3ee3f6529241d8cfa60c`  
**Protected ERP identity:** Stockland Ethiopia ERP **16.2.18**  
**Immutable Owner reference:** artifact `14764621822`; inner SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`; outer artifact SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`.

## Owner outcome

Deliver one coherent, installer-compatible 16.2.18 maintenance upgrade in which the operational agent panel, Agent Configuration Room, Admin Developer Agent control surface, PHP gateway/provider adapters, device/camera/barcode/QR assets, schemas, defaults and installation/upgrade documentation are shipped inside the existing Stockland plugin package. The upgrade is an additive overlay to the exact Owner-verified installer, not a replacement ERP, a separate user-managed hub, or a new product-version line.

The immutable source ZIP is read-only input. The integrated output receives a new filename, artifact ID, build receipt and SHA-256. It must never be described as the same bytes or digest as artifact `14764621822`.

## Architecture boundary

- WordPress/PHP/MySQL remains the one Stockland ERP identity, business system of record, user/role/location authority, transaction ledger and audit chain.
- Operational specialists are presented inside the existing ERP experience. Their PHP/JS/CSS/configuration and reviewed device assets are included in the installable plugin.
- The Developer Agent is presented inside Stockland Admin. Source edits and tests occur only in a bounded isolated GitHub Actions runner, never in the live plugin filesystem or production database.
- Any long-running event/orchestration worker that cannot run safely on the shared WordPress host is shipped as a companion source component in the same integrated distribution, but is not automatically deployed. It remains inactive until the Owner provisions and verifies its own credentials/resources.
- The external runtime is an execution adapter, never a second ERP/database. D1 or equivalent metadata must not contain business transactions, balances, payroll/payment data or PII.
- No generic SQL/CRUD, arbitrary HTTP, shell, production file-system, permission mutation or autonomous business-posting tools are exposed to operational agents.
- Daily POS, Product Master and Receiving stay separate. The assigned Branch Manager remains the final and sole Daily POS release approver. Existing stock, finance, procurement and HR maker-checker controls remain intact.
- Provider API calls and Developer Agent dispatch remain disabled unless separately configured with Owner-controlled secrets; no API key, OAuth token, application password or production secret is included in the package.

## Source and provenance finding

The workbench currently has distinct ZIPs and sidecars with digests `7164ff1d…` and `de7b0879…`. Neither is the Owner reference `54d510b2…`. They are not overwritten or relabelled. The workbench's existing `config/source-package.json` points to the de7b package, so it cannot serve as proof that the requested integrated upgrade is based on the Owner reference. This target will make the source package an explicit, hash-verified build input and fail closed on mismatch. The exact Owner reference artifact has been downloaded and both outer and inner SHA-256 values independently verified.

## Target implementation

1. Preserve the protected ZIP; stage a byte-for-byte copy in disposable CI storage only after verifying its SHA-256.
2. Harden the deterministic overlay builder: explicit installer path and expected hash, unique plugin entry, version/namespace/manifest checks, ZIP CRC, safe extraction, checked file copies, required hook/anchor checks, and deterministic output manifest/receipt. Fix the current literal backslash-newline injection in the frontend footer hook.
3. Ensure all in-product agent components and assets are copied into the exact existing plugin structure and loaded once by the existing bootstrap.
4. Include the companion runtime source and owner configuration guide in the same integrated distribution only when the corresponding source and license/dependency inventory are present; do not deploy or provision it.
5. Add regression tests that inspect the resulting ZIP, prove all embedded agent components exist, prove the original base ZIP digest is unchanged, verify the package version remains 16.2.18, check the new manifest and checksum, and assert no secrets or production data are bundled.
6. Run PHP 8.3/8.4 syntax and plugin tests, JS syntax, static/security and dependency checks, disposable WordPress install/upgrade checks, role/location allow/deny tests, browser tests, and existing ERP regression gates against the exact integrated package. Failures must be read and fixed; static tests alone are not full acceptance.
7. Publish only a reviewable branch/PR and exact CI evidence. Do not merge, create a formal release, install or deploy to a live site automatically.

## Exit conditions

The integrated package may be called a **verified installer upgrade** only after the exact immutable source hash, output CRC/inventory, embedded manifest, PHP 8.3/8.4, disposable WordPress install/upgrade, relevant ERP regression, security and browser checks all pass on one exact commit. Otherwise report the exact package/build as incomplete and keep it a review candidate.

## Owner-controlled prerequisites (not to be fabricated)

- Cross-repository read access for GitHub Actions to retrieve the immutable artifact from product repo artifact `14764621822`, or an Owner-provided byte-identical copy in the approved input channel. Never use the de7/7164 look-alike packages as a substitute.
- If an authenticated live provider or Developer Agent dispatch test is required: Owner-created secrets only, configured outside source control. No provider call or dispatch is part of the build itself.
- Cloudflare account inventory/plan/docs and explicit Owner infrastructure control before any D1/Workflow/resource creation or deployment.
- Hosting-path proof for server-to-server Authorization headers before enabling the Worker-to-WordPress bridge.

## Branch intake and feature selection — 30 November 2026

The implementation review compared the integrated workbench branch with the newer 16.2.18 technology work and the source technology branch. The resulting selection is recorded in docs/engineering/BRANCH_TECHNOLOGY_ADOPTION_REGISTER_2026-11-30.md.

Selected integration:
- Keep the implemented ERP-native operational specialist gateway, Agent Configuration Room, Admin Developer Agent surface, device/camera/barcode/QR bundle, schema/defaults and Codex engineering roles from work/agent-native-integration.
- Keep the dedicated signed WordPress read bridge and its aggregate-only response validation, nonce/idempotency checks and current-user/location scoping.
- Package the optional Cloudflare Worker/Workflow companion source, pinned lockfile and D1 metadata migrations as inactive source only. The ingress and Workflow allow only ERP_REPORT_READ; inventory-summary, document-intake, reconciliation and all write/post operations remain rejected.
- Carry the exact disabled document-intake contract. Gmail/Drive access, download/storage/OCR, model use of document content and destination execution remain disabled until every contract gate is independently satisfied.
- Adopt the provider-neutral scheduler/event/task/worker/memory architecture as the governing future execution design. The four engineering roles are not conflated with the five ERP operational specialist profiles, and the design is not claimed as a deployed runtime.

Developer Agent branch/source correction:
- The Admin Developer Agent now targets this dedicated upgrade branch for task PRs.
- Its isolated runner retrieves only Owner artifact 14764621822, verifies the outer and inner hashes, runs the integrated Python builder, and emits STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip with a new manifest/SBOM/receipt/checksum.
- The runner stages only approved source/config/documentation/test paths. The generated npm lockfile and build outputs are build inputs, not source changes.
- The integrated CI is configured to run for PRs targeting either the parent implementation branch or this integrated upgrade branch.

Rejected as canonical inputs:
- The legacy de7b and 7164 installer copies, and any older 16.2.13 intake/QC receipt.
- Oracle/n8n examples as required hosting architecture; they remain historical/provider-specific examples only.
- The source technology branch's broader inventory-summary and document-intake handlers as enabled runtime operations, because the integrated installer-side acceptance evidence is not complete for those operations.
- Any claim that provider-neutral scheduling, durable event outbox, four-agent orchestration, persistent memory or an active Cloudflare service is already deployed.

No source repository branch, certified installer, production installation, production database, Cloudflare resource or secret is changed by this branch intake.
## Exact-head engineering verification — 30 November 2026

**Integrated branch head:** `79496d6f52457888c33c10cbe1107ec5f6a8be38`  
**Draft review:** [PR #4](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/pull/4)  
**Actions run:** [#46426602061](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46426602061) — completed successfully on PHP 8.3 and PHP 8.4.

### What passed on the exact head

- Root device-kit dependency lock resolution, install and npm audit — PASS on both PHP jobs.
- Camera/barcode/QR bundle — PASS on both PHP jobs.
- Inactive Cloudflare companion install, 13 Worker security/request tests, report-only HMAC test vector, local D1 migrations 0001/0002, Wrangler binding/types and dry-run bundle — PASS on both PHP jobs.
- Source/static/engineering contract suite — PASS on both PHP jobs, including five operational specialist profiles, role/capability allowlists, Developer Agent target branch, disabled document intake, report-only Worker dispatch and integrated builder/manifest/rollback/SBOM contracts.
- Disposable Actions service containers initialized; no ERP database migration or upgrade test was run because the immutable source was unavailable to the workflow.

### Owner-source gate and skipped work

The cross-repository step completed with `ready=false` and the job summary explicitly reported **BLOCKED**: repository secret `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` is not configured. The step itself is green only because it reports the missing Owner prerequisite without failing source-independent checks.

Consequently, these steps were **SKIPPED**, not PASS:
- Build `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip`
- Lint every PHP file in the built plugin
- In-place disposable 16.2.18 upgrade on MariaDB 10.11
- In-place disposable 16.2.18 upgrade on MySQL 8.0
- Integrated archive/manifest/CRC verification
- Canonical upgrade artifact upload

No integrated installer artifact was produced in run #46426602061. The run's overall GitHub conclusion is SUCCESS for the completed source-independent checks, not an installer acceptance or release certificate.

### Current disposition

**Branch intake and source-independent CI: PASS. Integrated installer build: BLOCKED.** The only remaining build prerequisite identified by this run is Owner-controlled read access to artifact `14764621822` via `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN`. Do not substitute the `de7b` or `7164` ZIPs. Once the Owner secret is configured, rerun the exact branch workflow so the installer, PHP lint, MariaDB/MySQL upgrade and archive gates actually execute.

Live provider/runtime activation, hardware/browser acceptance, Cloudflare provisioning, production install/deployment, formal release and PR merge: **NOT RUN**.
