# Stockland ERP 16.2.18 — Agent-Native Workbench

This repository evolves the existing Stockland Ethiopia ERP 16.2.18 as one integrated WordPress/PHP ERP. It is not a greenfield or replacement ERP. The certified source installer is immutable; reviewed overlay changes produce one additive upgrade package for the same application.

## The product is the store's operating system

The architecture is designed around Stockland's branded-apparel retail and wholesale business: Central Management, Central Warehouse and the Goro, Gerji, Mexico and Megenagna branches. Product/catalogue, retail/POS, warehouse/WMS, receiving, wholesale, procurement, finance, HR/payroll and management workflows are the product. AI agents are controlled assistants inside that product; they are not a separate ERP or the architecture's centre.

Read `docs/architecture/STOCKLAND_STORE_CENTRED_ERP_TECHNOLOGY_MODEL_2026-12-01.md` for the business module model, engineering-team responsibilities, operational-agent boundaries, model-provider design, device acceptance and final release conditions.

## Two distinct agent responsibilities

1. **ERP Developer Agent:** supports the software engineering group. It receives a feature request/specification, works on existing source in an isolated versioned development runner, implements reusable ERP modules, adds tests, runs fixed QA checks and opens a pull request. It has no production database, store login, live employee/payroll data or transaction-posting authority. Its workflow does not merge or deploy its own changes.
2. **Operational agents inside the ERP:** help Stockland employees with actual business work through the ERP's registered, typed, permission-checked capabilities. They use the current user's role and branch/warehouse scope. They do not receive Developer Agent code-editing tools.

## Admin workspaces

- **Developer Agent:** isolated source development, testing, upgrade packaging, health verification and rollback preparation.
- **Agent Configuration Room:** validated configuration of operational specialist profiles, allowed capabilities, knowledge, triggers, provider settings, scopes and policies.

A configuration screen or an agent profile is not proof of a complete working agent. When a business capability does not exist, the Developer Agent must build and test that reusable ERP capability before it is exposed to an operational agent.

## Workbench map

| Path | Purpose |
|---|---|
| `installer/` and source ZIP | Immutable 16.2.18 input and its recorded digest |
| `integration/stockland-agent-bridge/` | Additive PHP gateway/provider, role-scoped specialist panel and native PHP server-automation component |
| `config/` | Source package, provider, capability and device contracts |
| `intake/` | Verbatim technology specification, exact 16.2.18 baseline/build order, and Oracle/Cloudflare examples preserved as non-deployed references |
| `docs/architecture/` | Store-centred ERP model, Developer Agent, operational agents, provider and optional execution-plane design |
| `docs/plan/` | Delivery and integrated installer upgrade sequence |
| `docs/acceptance/` | Operational, development-agent, business workflow and device acceptance matrix |
| `scripts/build/` | Deterministic integrated overlay builder |
| `.devcontainer/` | Optional disposable human QA workspace |
| `.github/workflows/` | Automated build and test pipeline |

## Business and security rules that remain fixed

- WordPress/PHP and MySQL/MariaDB remain the ERP platform and system of record.
- The 16.2.18 certified source installer is immutable; changes are deterministic additive overlays.
- Existing Stockland role/location scope, audit, inventory and financial ledgers remain authoritative.
- The assigned Branch Manager remains final and sole Daily POS release approver. Product Master and Receiving imports remain separate from Daily POS.
- Agents cannot grant themselves roles, impersonate approvers, approve their own work, alter audit history or bypass transaction services.
- Sensitive HR/payroll material, credentials and unnecessary customer/employee data do not enter unrestricted model memory or prompts.
- The Developer Agent works in an isolated development runner and never receives production secrets or live business data.
- No secrets or real customer/employee/transaction data are committed.

## Shared-host runtime target

The deployable target is the existing InfinityFree-compatible WordPress/PHP/MySQL ERP—not an Oracle VM, Docker stack, n8n instance, Cloudflare Worker/D1 service or second always-on runtime. The native PHP scheduler checks its bounded due interval only during a real ERP/WordPress request and uses a short lock and memory guard. Import triggers are internal PHP events emitted after the relevant ERP transaction commits. Daily POS remains Branch Manager released; Product Master and Receiving remain separate. The existing import request chunks remain bounded.

A request-triggered PHP tick is server-side but cannot guarantee clock-time execution when the site receives no requests. There is no browser timer, external cron, WP-Cron loopback, WP-CLI or shell loop requirement. Oracle and n8n files are reference examples; Cloudflare source is not a required dependency of the shared-host installer.

## Model provider and optional execution plane

The in-product operational agents call an approved model through a server-side, replaceable provider adapter. Provider credentials must remain server-side. ERP data, permissions, approvals and ledgers remain authoritative, and normal ERP operations must continue when the model provider is unavailable. **The current integrated build does not prove that a live model provider has been activated.**

A provider-neutral external worker architecture exists as a future optional pattern for workloads that exceed bounded PHP requests. It is not the store's core technology model, is not required by the InfinityFree target and must not gain direct database access. Oracle, Cloudflare and n8n remain optional provider examples, not mandatory runtime services.

## Agent and technology references

- `docs/architecture/STOCKLAND_STORE_CENTRED_ERP_TECHNOLOGY_MODEL_2026-12-01.md` is the governing store-first technology and acceptance model.
- `docs/architecture/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md` describes only the optional provider-neutral worker pattern; it does not claim deployment.
- `docs/engineering/BRANCH_TECHNOLOGY_ADOPTION_REGISTER_2026-11-30.md` records source-branch provenance and deferred capabilities.
- `docs/engineering/DEVELOPER_AGENT_SANDBOX_POLICY_2026-11-30.md` defines the isolated engineering runner; it is not a persistent store agent.
- The in-ERP operational agent set currently contains five role-filtered A0/A1 profiles. Their current profile/configuration state is not complete operational-agent acceptance.
- The integrated package contains the native PHP server-automation component. Provider-specific Cloudflare source is reference-only and excluded from the shared-host plugin package.

## Multimodal assistant and replaceable profiles

- `docs/architecture/MULTIMODAL_ASSISTANT_AND_REPLACEABLE_AGENT_RUNTIME_2026-12-01.md` defines the global popup assistant, text/image/document/spreadsheet/audio/video input, live voice/camera boundaries, safe import pipeline, replaceable agent registry, and barcode-to-Product-Master behaviour for Purchase Orders, Receiving and POS.
- `prototypes/stockland-assistant/standalone.html` is a single-file responsive LOCAL MOCK MODE prototype. It demonstrates the persistent popup, context changes, multimodal controls, optional profile import/export and module-specific barcode behaviour. It makes no provider or ERP API call and does not post data.
- `prototypes/stockland-assistant/README.md` explains how to open the demo and replace its JSON profile registry. Build a preview with `python3 scripts/build/build-assistant-standalone.py --registry path/to/registry.json --output build/preview.html`; the builder validates capability references and prints a SHA-256. The normal static QA runner tests both the empty registry and the five disabled sample profiles.
- `config/agent-registry.v2.schema.json` and `config/agent-registry.example.json` define an empty-by-default replaceable registry. `tests/fixtures/operational-agent-seed-profiles.json` holds disabled test-only profiles separately.
- `config/provider-capability-manifest.schema.json` defines per-model modality negotiation. `config/provider-capability-manifest.example.json` is disabled and contains a credential reference only, never a key.
- `scripts/qa/test-assistant-prototype.py` checks the standalone UI and configuration examples as part of `scripts/qa/run-static-tests.sh`.

**Migration limitation:** the current v1 runtime still reads the five existing defaults and supports only its implemented provider/capability set. The v2 empty registry and test fixtures are the target contract; the production PHP registry loader, zero-profile fallback, bulk import/replace/rollback API and multimodal provider adapters are not yet implemented. Do not use the prototype as a live assistant or mark any modality accepted from it.

## Immutable source and integrated upgrade

The integrated build starts from `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`, pinned in `config/source-package.json`. The immutable source installer SHA-256 is `75ef94deb68e29637d34af9b50a02f83658980294475f6021618cd908077e9da`, built from ERP delivery HEAD `471bfc5`. The output remains ERP 16.2.18 and is a distinct additive upgrade ZIP.

## Latest verified integrated build

- Source feature commit: `7f1c0ac00167abe1dc9684b1331530371c63394f`; merged tree: `52c3e36d6cfaae6583c0a22af0795e72a94c997a`; upgrade-branch merge commit: `535238da2e05c986fa51e58f13be71d6bd200258`.
- [GitHub Actions run 46599006563](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46599006563): PHP 8.3 and 8.4 jobs succeeded; integrated build, PHP lint, MariaDB 10.11 upgrade test, MySQL 8.0 upgrade test and ZIP verification passed.
- GitHub artifact ID: `15462887981`; artifact wrapper digest: `sha256:59b0c4c4da1ec641190ebf1a08ebfec7799ae5f1f9908f4ed764f58f873d8b3d`.
- Installable inner upgrade ZIP SHA-256: `c7a43c39be6bebe00490179238ab5784c1d33189542a80715d3b301ba1565408`.
- Full PR and release evidence is in `docs/engineering/PR_RECONCILIATION_LEDGER_2026-12-01.md`.

This is a verified build, not a final operational release. Live model-provider activation, complete operational-agent functionality and successful real-device acceptance remain separate, currently unaccepted gates. Production installation/deployment was not performed by this build.

## Completion standard

Do not describe an agent, workflow, model provider, device or deployment as operational without exact end-to-end evidence. Maintain explicit PASS / FAIL / NOT RUN / BLOCKED / NOT ACCEPTED states, link evidence to the exact source commit and artifact, and preserve a verified upgrade/rollback path.
