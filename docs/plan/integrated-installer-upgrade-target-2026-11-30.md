> **Current Owner alignment — 2 Dec 2026:** the 1 Dec note that described Owner artifact `14764621822` as superseded is withdrawn. The Owner reference and its inner/outer hashes remain immutable. Active integrated builds now use a fresh installer generated from the exact current canonical ERP delivery checkout. Historical source selections below are retained for lineage only and are not active build instructions.

The governing source/architecture decision is also recorded at the top of `AGENTS.md` and `README.md`. No fixed capacity profile or hosting-provider-specific runtime is an ERP requirement.

# Integrated Stockland ERP 16.2.18 agent/technology installer target

**Working branch:** `upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30`  
**Integration base:** `work/agent-native-integration` at `5f6fdbd386d28066dbbd3ee3f6529241d8cfa60c`  
**Protected ERP identity:** Stockland Ethiopia ERP **16.2.18**  
**Immutable Owner reference:** artifact `14764621822`; inner SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`; outer artifact SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`.

## Owner outcome

Stockland ERP 16.2.18 is a standalone, provider- and host-independent product. Do not impose InfinityFree, a fixed hosting tier, a resident Worker, external scheduler or a specific AI provider as a product dependency. The ERP remains the existing WordPress/PHP/MySQL application and system of record.

Deliver a coherent, installer-compatible 16.2.18 upgrade containing the tested operational-agent gateway, Agent Configuration Room, Admin Developer Agent control surface, PHP/domain integrations, provider adapters, device/camera/barcode/QR assets, schemas, defaults and upgrade/rollback documentation. This is an additive, reviewable maintenance upgrade to the same ERP and not a new product-version line.

The Owner-protected installer is an immutable reference and rollback identity, not the active source build for every future commit. Each integrated package starts from a fresh master installer deterministically built from the exact canonical ERP delivery-branch checkout. Each new source ZIP and integrated overlay has its own SHA-256 and artifact identity; neither is relabelled as the Owner reference.

## Architecture boundary

- WordPress/PHP/MySQL remains the one Stockland ERP identity, business system of record, user/role/location authority, transaction ledger and audit chain.
- Operational specialists are presented inside the existing ERP experience. Their PHP/JS/CSS/configuration and reviewed device assets are included in the installable plugin.
- The Developer Agent is presented inside Stockland Admin. Source edits and tests occur only in a bounded isolated GitHub Actions runner, never in the live plugin filesystem or production database.
- Execution is provider-neutral. Native PHP services and optional external execution adapters must be isolated behind explicit contracts; no host, external scheduler, Cloudflare account, model provider, or background runtime is mandatory for core ERP operation.
- Workload budgets are based on actual workload and the selected runtime's measurable limits. Historical `full`/`standard`/`compact` profiles and fixed row/memory limits are not active Owner policy.
- No generic SQL/CRUD, arbitrary HTTP, shell, production file-system, permission mutation or autonomous business-posting tools are exposed to operational agents.
- Daily POS, Product Master and Receiving stay separate. The assigned Branch Manager remains the final and sole Daily POS release approver. Existing stock, finance, procurement and HR maker-checker controls remain intact.
- Provider API calls and Developer Agent dispatch remain disabled unless separately configured with Owner-controlled secrets; no API key, OAuth token, application password or production secret is included in the package.

## Source and provenance finding

The canonical ERP builder lineage has two distinct stages before this workbench overlay:

1. **Operational source lineage:** 16.1.95 is the protected rollback/reference package (SHA-256 `494e777247508d009dfdb216c9607bb1bc96717197e94a0e8ad3459b7cc81625`). The 16.2.9 builder line pins that .95 package; the subsequent .10, .11, .12 and .13 packages are cumulative changes. The recovered 16.2.13 operational archive is SHA-256 `74e3205d0b42151997dc356c29b09204688accee817c17a013a70cf90be04c13`. It is the source lineage for the 16.2.18 master installer, not the direct source ZIP for this workbench's agent overlay.
2. **Canonical 16.2.18 master build:** `scripts/codespaces/bootstrap_project_source.py` validates the exact .13 archive and materializes the editable `src/stockland-erp-app/` tree. Approved cumulative 16.2.18 source changes are then built by `scripts/release/build_master_installer.py`. The embedded `RELEASE_MANIFEST.json` records .13 as `working_base_archive`, .95 as the protected rollback reference, and .9 as a selective comparison source (not a whole-package overlay).
3. **This workbench's agent/technology overlay:** `scripts/build/build-integrated-agent-upgrade.py` takes an already-built, exact-version **16.2.18 master installer ZIP** as immutable input. It validates the .18 plugin header, REST namespace and embedded manifest, copies the ERP plugin tree, and adds the operational-agent and Admin Developer Agent components, device assets, server automation/event hooks and upgrade manifests. It emits a distinct additive 16.2.18 integrated upgrade ZIP. It is not the original ERP master-installer builder and must not use .95 or the .13 archive directly.

The Owner-protected reference is retained separately in `config/source-package.json`:
- Artifact: `14764621822`, run `45048006970`.
- Inner installer SHA-256: `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`.
- Outer Actions artifact SHA-256: `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879`.

It is not the active input copied into current CI. The active input is generated by checking out `aistockland-web/Erp-version-16.1.89` at `delivery/stockland-full-erp-completion-2026-11-11`, resolving the exact commit SHA, running that checkout's `scripts/release/build_master_installer.py --update-manifest`, and verifying the newly generated inner ZIP SHA-256 and CRC. The integrated builder records repository, branch, commit, generated source ZIP digest and overlay commit. The historic 22b installer committed in this workbench is not used by active workflows.

Do not relabel the .13 archive as a 16.2.18 installer, and do not relabel any later .18 build as byte-identical to artifact `14764621822`. Later .18 master builds (including the 30 November canonical build) have their own source commit, installer checksum and artifact identity. Changing this workbench's pinned 16.2.18 source artifact is a separate, explicit source-selection change; the builder must always verify whichever exact .18 artifact is pinned.

## Target implementation

1. Preserve the protected reference artifact byte-for-byte and separately. Generate the active source ZIP from the exact current canonical ERP checkout; never overwrite or rebuild the reference artifact.
2. Harden the deterministic overlay builder: explicit installer path and expected hash, unique plugin entry, version/namespace/manifest checks, ZIP CRC, safe extraction, checked file copies, required hook/anchor checks, and deterministic output manifest/receipt. Fix the current literal backslash-newline injection in the frontend footer hook.
3. Ensure all in-product agent components and assets are copied into the exact existing plugin structure and loaded once by the existing bootstrap.
4. Include the native PHP scheduler/event component in the existing WordPress plugin, with no external runtime, scheduler, or deployment adapter.
5. Add regression tests that inspect the resulting ZIP, prove all embedded agent components exist, prove the original base ZIP digest is unchanged, verify the package version remains 16.2.18, check the new manifest and checksum, and assert no secrets or production data are bundled.
6. Run PHP 8.3/8.4 syntax and plugin tests, JS syntax, static/security and dependency checks, disposable WordPress install/upgrade checks, role/location allow/deny tests, browser tests, and existing ERP regression gates against the exact integrated package. Failures must be read and fixed; static tests alone are not full acceptance.
7. Publish only a reviewable branch/PR and exact CI evidence. Do not merge, create a formal release, install or deploy to a live site automatically.

## Exit conditions

The integrated package may be called a **verified installer upgrade** only after the exact immutable source hash, output CRC/inventory, embedded manifest, PHP 8.3/8.4, disposable WordPress install/upgrade, relevant ERP regression, security and browser checks all pass on one exact commit. Otherwise report the exact package/build as incomplete and keep it a review candidate.

## Owner-controlled prerequisites (not to be fabricated)

- The canonical ERP repository is public and GitHub Actions can check out its designated delivery branch without a cross-repository artifact token. If repository visibility changes, the Owner must explicitly authorize read-only source access. The old 22b ZIP is retained as a historical development snapshot only.
- If an authenticated live provider or Developer Agent dispatch test is required: Owner-created secrets only, configured outside source control. No provider call or dispatch is part of the build itself.
- A real request must reach the InfinityFree-hosted site for request-driven due tasks to run; exact clock-time unattended execution is not available on the free plan.
- The Owner must use the hosting provider's supported backup/export/restore facilities; the Oracle shell backup loop is not deployable on the target shared host.

## Hosting and automation correction — 30 November 2026

The Owner clarified that the Oracle/Docker/n8n files are examples, not a server dependency to make the ERP compatible. The installer no longer packages the Cloudflare companion or signed external report bridge. It packages `Stockland_Server_Automation`, booted from the existing WordPress plugin. The PHP request tick checks a 15-minute due interval, uses a short lock, observes the current PHP memory ceiling and only invokes code-registered internal hooks. The builder adds four allow-listed event emissions after the existing 16.2.18 importer commits: Daily POS staged, Daily POS released after a verified POSTED result, Product Master staged and Product Master committed. These events are metadata/trigger signals only, not approval or posting functions.

This paragraph records the 30 November hosting-specific experiment and its row limits; it is historical only. The Owner's 2 December standalone-product decision supersedes these fixed limits and hosting assumptions. Do not treat these values as current product configuration or engineering acceptance criteria.

## Branch intake and feature selection — 30 November 2026

The implementation review compared the integrated workbench branch with the newer 16.2.18 technology work and the source technology branch. The resulting selection is recorded in docs/engineering/BRANCH_TECHNOLOGY_ADOPTION_REGISTER_2026-11-30.md.

Selected integration:
- Keep the implemented ERP-native operational specialist gateway, Agent Configuration Room, Admin Developer Agent surface, device/camera/barcode/QR bundle, schema/defaults and Codex engineering roles from work/agent-native-integration.
- Keep the operational agent gateway and in-product Developer Agent, but exclude the provider-specific signed external report bridge from the installer. Preserve the bridge source only under `intake/reference/cloudflare-worker/`.
- Use the native PHP scheduler and internal importer event hooks in the installer. Do not package Cloudflare Worker/Workflow source, D1 migrations, Wrangler configuration, Docker, n8n or external cron services.
- Carry the exact disabled document-intake contract. Gmail/Drive access, download/storage/OCR, model use of document content and destination execution remain disabled until every contract gate is independently satisfied.
- Adopt the provider-neutral scheduler/event/task/worker/memory architecture as the governing future execution design. The four engineering roles are not conflated with the five ERP operational specialist profiles, and the design is not claimed as a deployed runtime.

Developer Agent branch/source correction:
- The Admin Developer Agent targets this dedicated upgrade branch for isolated task PRs.
- Its isolated runner checks out the exact canonical ERP delivery branch, verifies the newly built source installer SHA-256, runs the integrated Python builder, and emits `STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip` with canonical source commit/branch, overlay commit, manifest/SBOM/receipt and its own checksum. The Owner reference artifact is not fetched or rewritten by this runner.
- The runner stages only approved source/config/documentation/test paths. The generated npm lockfile and build outputs are build inputs, not source changes.
- The integrated CI is configured to run for PRs targeting either the parent implementation branch or this integrated upgrade branch.

Rejected as canonical inputs:
- The legacy de7b and 7164 installer copies as substitutes for the pinned 16.2.18 input. The original 16.2.13 archive remains a required upstream lineage reference for the canonical .18 master build, but is not a direct input to this workbench's second-stage agent overlay.
- Oracle/n8n examples as required hosting architecture; they remain historical/provider-specific examples only.
- The source technology branch's external Worker/Workflow/D1 architecture as a current hosting dependency; it is retained only as reference intake.
- Any claim that the request-driven PHP scheduler is an autonomous clock-time daemon, that unattended backups/Gmail polling exist on InfinityFree free hosting, or that persistent agent memory/document intake is active.

No source repository branch, certified installer, production installation, production database, Cloudflare resource or secret is changed by this branch intake.
## Exact-head verification — 30 November 2026

**Latest exact branch head:** `f77125bc7c04577e8cd121bc4d54b1698ece4e29`.

- [GitHub Actions run #46429582842](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46429582842) completed successfully on this exact commit for both PHP 8.3 and PHP 8.4.
- Root npm dependency resolution/audit and camera/barcode/QR bundle: **PASS**.
- PHP/Python syntax, operational-agent and Developer-Agent contracts, integrated installer source-contract checks, native PHP scheduler/event contracts and the executable PHP scheduler harness: **PASS**.
- The source retrieval step reports `ready=false` because `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` is absent from this repository's Actions secrets.
- Integrated installer build, packaged PHP lint, MariaDB 10.11/MySQL 8.0 install-upgrade verification, output ZIP inventory/CRC and artifact upload: **SKIPPED / NOT RUN**. No integrated upgrade ZIP has been produced.
- The scheduler harness is a stubbed PHP contract harness, not a full WordPress database-concurrency E2E or live InfinityFree timing test.
- Operational conversation context remains user-scoped and short-lived (20-message cap, 24-hour expiry on access); shared persistent business memory and durable task/outbox execution are not implemented by this upgrade slice.

**Required next build input:** configure the read-only cross-repository Actions secret `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` so CI can retrieve artifact `14764621822`, then rerun the workflow. It must verify outer SHA-256 `051535659f6ede6f829dc10eb43845fb66cf356ed3a495b2300572244c420879` and inner installer SHA-256 `54d510b2c6e15f060173d08a5ee1c3ff097b6cec5d2821a2fbdb08a398fa4601`. Missing access must remain BLOCKED; never substitute the old `de7b...` or `7164...` ZIPs.

**Not performed:** merge, formal release, live ERP installation, production deployment, provider activation, Oracle/Docker/n8n runtime setup, Cloudflare resource provisioning, unattended backup service, Gmail polling or live-host workflow execution.
