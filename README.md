# Stockland ERP 16.2.18 — Agent-Native Workbench

This repository evolves the existing Stockland Ethiopia ERP 16.2.18 as one integrated WordPress/PHP ERP. It is not a greenfield or replacement ERP. The uploaded installer is the immutable source base; reviewed overlay changes produce one integrated upgrade package for the same application.

## Two agent planes
1. **ERP Developer Agent (inside Stockland Admin):** receives natural-language feature requests, APIs/OpenAPI, JSON/JSON Schema or sample files; inspects and edits the existing ERP in a versioned isolated workspace; implements frontend/backend/business modules; runs tests; builds and applies a verified upgrade under the Admin release policy.
2. **Operational agents (inside the ERP):** Product Master, Retail/POS, Warehouse/WMS, Receiving, Wholesale, Procurement, Finance, HR/Payroll, Management and future specialists perform real business tasks through registered Stockland capabilities.

## Admin workspaces
- **Developer Agent:** end-to-end source development, testing, upgrade packaging, health verification and rollback.
- **Agent Configuration Room:** form-based and validated JSON/JSON Schema configuration of operational specialist agents, tools, knowledge, triggers, providers, scopes and policies.

When a requested business capability does not exist, the Developer Agent builds and tests it once as a reusable module. The Configuration Room can then use it without agent-specific coding. A future manufacturing or other business module is built inside the same ERP, not as a second system or a placeholder screen.

## Workbench map
| Path | Purpose |
|---|---|
| `installer/` and source ZIP | Immutable 16.2.18 input and its recorded digest |
| `integration/stockland-agent-bridge/` | Additive PHP gateway/provider, role-scoped specialist panel and native PHP server-automation component |
| `config/` | Source package, provider, capability and device contracts |
| `intake/` | Verbatim technology specification, exact 16.2.18 baseline/build order, and Oracle/Cloudflare examples preserved as non-deployed references |
| `docs/architecture/` | Agent planes, Developer Agent, Configuration Room and provider-neutral technology design |
| `docs/plan/` | Full delivery and integrated installer upgrade sequence |
| `docs/acceptance/` | Operational, development-agent and business workflow acceptance matrix |
| `scripts/build/` | Deterministic integrated overlay builder |
| `.devcontainer/` | Optional disposable human QA workspace |
| `.github/workflows/` | Automated build and test pipeline |

## Rules that remain fixed
- WordPress/PHP and MySQL/MariaDB remain the ERP platform and system of record.
- The original 16.2.18 source installer is immutable; upgrades are deterministic overlays.
- Operational agents cannot access Developer Agent code tools.
- The Developer Agent uses isolated build/test runners and never receives live business data or production secrets.
- Existing Stockland role/location scope, audit, inventory and financial ledgers remain authoritative.
- Branch Manager remains final and sole Daily POS release authority; Product Master and Receiving imports stay separate.
- The supplied Ethiopian payroll/legal evidence is used as the authoritative source for payroll implementation and tests.
- No secrets or real customer/employee/transaction data are committed.

## 16.2.18 full-capacity server-side runtime

The development target is a self-managed Linux host running the existing WordPress/PHP/MySQL ERP. The ERP does not depend on Oracle, n8n, Docker, Cloudflare, a remote queue vendor or a second database.

The integrated PHP CLI worker runs on the same host as WordPress and MySQL, using the ERP's own durable MySQL queue. A systemd service supervises the worker and restarts it after failures. Native WordPress Cron and ordinary PHP requests remain fallback execution paths; they do not guarantee clock-time work on an idle site without the local worker.

The queue has unique idempotency keys, atomic job claims, expiring leases, retry/backoff, completed/dead-letter states and HMAC-signed trigger replay protection. Four ERP events enter this queue after their owning transactions: Daily POS staged, Daily POS released only after verified POSTED, Product Master staged and Product Master imported only after POSTED. Trusted PHP listeners can subscribe to the asynchronous event hooks. They cannot approve or post business records by themselves.

## Agent architecture and providers

- The ERP has a provider-neutral gateway/adapter interface, typed capability contracts, persistent owner-scoped conversation history, a replaceable versioned agent registry, and the Admin Developer Agent workspace.
- The OpenAI Responses adapter is optional and disabled until server-side credentials are configured.
- The built-in local Ollama adapter uses an OpenAI-compatible local Responses endpoint at http://127.0.0.1:11434/v1/responses. It requires no cloud API key and is restricted to loopback port 11434. Text and function calling are declared; image input remains off unless STOCKLAND_OLLAMA_VISION_ENABLED=1 and the selected model is verified. Document, spreadsheet, audio, realtime voice and video are not advertised by this adapter.
- The Ollama engine is MIT-licensed. Each model's license and distribution terms are separate and must be checked individually. Other providers can be added behind the PHP adapter interface without rewriting Stockland domain services.
- Codex CLI is a development tool, not an ERP runtime provider. ChatGPT sign-in entitlements depend on the user's actual plan/workspace; API-key use is separately usage-billed. The ERP local-model path does not depend on Codex or an API key.
- The generic Stockland assistant is available within live role/location authorization. Optional named specialists are stored in Agent Registry v2 and can be imported, previewed, replaced or rolled back by Owner. Registry data cannot create PHP code or arbitrary routes.

## Capacity profiles

Stockland_Capacity defaults to full for a dedicated/self-managed ERP server. Standard and compact remain available for smaller machines. The full profile raises the old shared-host limits to 5,000 Daily POS rows and 10,000 Product Master rows per chunk, up to 1,000,000 import rows and 512 MiB per upload, 50 queued jobs and a 30-second request tick budget. The same-host CLI worker can request memory_limit=-1; OS/cgroup and physical memory remain the real limit. PHP-FPM upload/post/memory limits must also be configured on the target host.

Detailed server and service configuration is in docs/operations/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md. The deployment examples are included in the generated integrated installer under deployment/.

## Preserved business authority

The existing Stockland system remains authoritative for login, role/location scope, inventory, procurement, POS, receiving, finance, payroll, audit and ledgers. The assigned Branch Manager remains the final and sole Daily POS release approver. Product Master, Daily POS and Receiving remain separate workflows. The currently implemented operational agent actions remain A0/A1 reads, previews and non-posting proposals; no model or worker has generic SQL/CRUD access or permission to bypass maker/checker controls.

## Engineering agents and isolated development

The four logical Explorer/Implementer/QA/Reviewer roles coordinate with the Admin Developer Agent's isolated private local Codex CLI workspace and optional GitHub Actions model runner. They are distinct from operational Stockland agents. The Developer Agent does not receive production business data or production secrets. The Codex CLI path uses the user's ChatGPT-account sign-in and applicable Codex allowance; the separate API model runner is optional and is not required by the local CLI workflow.

## Integrated upgrade source

The protected 16.2.18 source installer is pinned at SHA-256 22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6 (ERP delivery lineage HEAD 471bfc5). The build creates a separate additive plugin upgrade and verifies that the original source bytes remain unchanged.

## Latest engineering verification

Earlier run: [Actions run 46428654406](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/actions/runs/46428654406) passes PHP 8.3/8.4, root dependency audit/device bundling, PHP/Python syntax and native server-automation/agent/installer contracts. The exact Owner-source artifact retrieval is **BLOCKED** because the read-only repository secret `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN` is not configured. Therefore installer build, packaged-plugin lint, MariaDB/MySQL upgrade tests and artifact upload were skipped. There is no newly built installable upgrade from that run.

## Completion standard
The target is the complete current ERP and both agent planes, not a read-only demo. No current business process may remain a user-visible draft or placeholder. Do not claim a workflow or device is operational until its exact tests pass. The project must retain actual PASS/FAIL/NOT RUN/BLOCKED evidence and a verified upgrade/rollback path.

## Optional external execution plane (PR #3, reference and example only)
The ERP never depends on this plane. It is a provider-neutral, optional design for heavy scheduled work and the four engineering agents, run outside the ERP host. Workers call the ERP only through authenticated APIs, never the database, and cannot release Daily POS or bypass role/location authority. Oracle and n8n files under `deploy/oracle-free/` are examples, not a required deployment target, and the ERP does not connect to them.

| Path | Purpose |
|---|---|
| `docs/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md` | Scheduler, event intake, durable tasks, four logical agents, provider adapters |
| `docs/RECONCILIATION_LEDGER_ERP_PULL_REQUESTS_2026-11-30.md` | Incoming ERP PR inventory and adoption order |
| `docs/engineering/PR_RECONCILIATION_LEDGER_2026-12-01.md` | Current outcome of every related PR |
| `agent/SELF_BUILDER_SANDBOX_POLICY.md` | Boundaries for isolated engineering agents |
