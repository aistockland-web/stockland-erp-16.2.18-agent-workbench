# Stockland ERP — Agent-Native Integration Architecture

## 1. Strategic goal
Evolve the existing Stockland ERP 16.2.18 into a complete, agent-native, technology-adaptive business application. The same ERP must be able to improve its own frontend, backend, data model, workflows and connectors through an Admin-page Developer Agent, while operational agents participate in live business work.

This architecture has two distinct planes and two Admin workspaces. They share the same application and release system, but never share unrestricted authority:
- **Developer plane:** one ERP Developer Agent in Stockland Admin, able to implement and upgrade the ERP in an isolated engineering runner.
- **Operational plane:** configurable specialist agents embedded in the ERP, able to perform business tasks only through registered Stockland capabilities.

The source installer remains immutable. Every improvement is an additive, tested overlay and one integrated upgrade to the same ERP.

## 2. Platform anchors
The system of record remains the existing WordPress/PHP plugin, PHP 8.3/8.4, MySQL 8/MariaDB, standalone JavaScript/PWA, Stockland REST namespace `stockland/v16`, domain services, role/location authority, audit, inventory and financial ledgers. The agent layer is not a second ERP backend.

Do not migrate this project to Laravel/PostgreSQL/Angular or add a competing ledger. A remote runner or provider service is an execution adapter, not a second business-data store.

## 3. Developer plane — ERP Developer Agent in Admin
### 3.1 User experience
A dedicated `Stockland Admin → Developer Agent` page remains available to authorized administrators. It supports:
- natural-language feature requests and interactive clarification only for genuinely missing requirements;
- API endpoint details, OpenAPI documents, JSON/JSON Schema, sample payloads, file formats and connector specifications;
- source/module discovery, affected-screen preview and implementation impact;
- progress, task logs, test results, changed-file summaries and versioned upgrade history;
- upgrade-package preview, apply action, health verification and rollback.

The administrator does not need to operate a terminal, manually copy code, create a separate development agent or rebuild a replacement ERP.

### 3.2 Execution lifecycle
```
Admin request / API / JSON / sample file
        ↓
Authorized request + requirements normalization
        ↓
Inspect exact source package + current installed manifest
        ↓
Plan affected UI, domain services, schema, permissions and integrations
        ↓
Create isolated versioned work branch and disposable workspace
        ↓
Developer Agent edits code/config/tests/docs
        ↓
Static + security + unit + integration + full regression tests
        ↓
Build one integrated upgrade + manifest + hash + provenance
        ↓
Staging/update preview + migration/rollback plan
        ↓
Apply under configured Admin release policy
        ↓
Post-upgrade health, smoke tests and audit receipt
        ↓
Keep previous known-good package available for rollback
```

The developer agent must implement code, not merely propose code or create a backlog. Its normal cycle is end-to-end. It may autonomously repair and rerun failed checks within the task budget. Routine reversible upgrades can be pre-authorized; security-sensitive, financial, payroll/statutory, approval-chain or destructive production changes keep the required approval gate.

### 3.3 Execution tools and sandbox
Expose narrow typed tools rather than general machine access:
- inspect source/manifest and search/read approved repository paths;
- create a task branch and apply a structured patch to allowed workbench paths;
- run named, versioned test/build jobs in an ephemeral container or GitHub Actions runner;
- retrieve test logs and artifact metadata;
- produce an upgrade preview and invoke the existing controlled installer/update path;
- verify application health and initiate rollback to a recorded known-good artifact.

The runner has synthetic test data only, short-lived repository credentials and explicit egress allowlists. It has no production database, HR/payroll vault, live transaction exports, WordPress production secret, arbitrary shell, arbitrary SQL, Docker socket or unrestricted filesystem/network access. Code and API responses are untrusted inputs. File paths are normalized and confined to the workspace. Model output cannot grant permissions or modify the policy that guards its own tools.

### 3.4 API and JSON-driven development
A supplied OpenAPI/JSON Schema/API description is an input contract, not an automatic authorization. The Developer Agent:
1. validates schema, protocol, authentication model, licensing, rate limits and data classification;
2. creates a provider/device/business adapter and typed contract tests;
3. connects it to an explicit domain service or registered capability;
4. tests success, invalid credentials, denied scope, timeout, duplicate and provider outage;
5. records secret references in server-side configuration (never the JSON file);
6. publishes the connector only after its contract and permissions pass.

A wholly new business function may require code, data structures and UI; the Developer Agent creates those once as a reusable module. The Configuration Room can then compose the new capability without another round of agent-specific code.

## 4. Operational plane — real business agents
Operational agents run in the authenticated Stockland ERP session and participate in real tasks and events. They are configured in the Agent Configuration Room and dispatched through the same permission-aware gateway.

Core specialist families for current Stockland operations:
- Product Master, catalog, SKU, barcode and variants;
- Retail/POS, reconciliation, sales and returns;
- Central Warehouse and User Warehouse Management;
- Receiving/New Arrival, requisitions, reservations, transfers, returns, damage, adjustments, counts and daily close;
- wholesale, procurement, suppliers and customer orders;
- accounting, AP/AR, expenses, cash/bank, VAT, COGS, journals, GL/PLEDGER and reconciliation;
- HR lifecycle, attendance, time, leave, compensation, Ethiopian payroll, remittance and final settlement;
- Management Intelligence, reporting, notifications, SOP/knowledge and document workflows.

Specialists may hand work to one another through typed task contracts. Real-time triggers include authorized ERP events, scheduled tasks, uploaded documents, API/webhook arrivals and device events. Long-running tasks live in ERP task storage/queue with ownership, status, retry/recovery and audit correlation; they are not kept only in chat history.

All current ERP modules and current business processes are in the delivery scope now. Do not expose a current module as a placeholder or defer it under a "future" heading. The exact workflow must be implemented and tested before calling it operational.

## 5. Agent Configuration Room
Provide a separate Admin workspace for operational-agent configuration. Prefer structured forms and a validated JSON/JSON Schema import/export path; users should not need to hand-write code.

Each agent definition records:
- stable ID, display name, purpose, domain and owner;
- role audience and server-derived branch/location scope;
- model/provider adapter and fallback/degraded behavior;
- instructions, structured input/output schemas and allowed handoffs;
- registered capability/tool IDs and versions;
- approved knowledge sources and retrieval filters;
- event triggers, schedules and task limits;
- A0–A4 risk tier, confirmation and approval policy;
- timeout, retry, idempotency, rate/cost limits and data retention;
- evaluation suite, release version, status and rollback target.

The room supports create, duplicate, validate, simulation, evaluation, publish, pause, retire and restore. Dynamic discovery only exposes tools currently authorized to the authenticated user. A capability is unavailable until its service, tests and policy are registered.

## 6. Provider, model and orchestration technology
Keep a provider-neutral model gateway. Current integration uses the OpenAI Responses API adapter; additional providers require real adapters, server-side credentials, endpoint/auth verification, structured tool-call tests and fallback handling. A display label or user subscription is not proof of an API connection.

Use structured function/tool calling with strict JSON schemas; bounded supervisor/specialist routing and handoffs; durable tasks; source-linked retrieval; document extraction with original-file hashes and row/page provenance; multimodal inputs where actually supported; explicit human approval interruptions; real-time event triggers; and structured trace/evaluation records for model calls, handoffs, tool calls, approvals, outcomes, latency, cost and failures.

MCP-compatible connectors may be registered as scoped external tools when their server identity, transport, authentication, allowed methods, data policy and failure handling are reviewed. Never expose arbitrary remote MCP tools directly to all agents.

Provider documentation references:
- [OpenAI Responses API tools and connectors](https://developers.openai.com/api/docs/guides/tools)
- [Function calling and JSON Schema](https://developers.openai.com/api/docs/guides/function-calling)
- [MCP server integration](https://developers.openai.com/api/docs/guides/tools-connectors-mcp)
- [Agent workflow and handoff concepts](https://developers.openai.com/tracks/building-agents)
These are provider capabilities; Stockland must still implement and test its own permission, task, data and business-control layer.

## 7. ERP capabilities and integration contracts
The agent gateway orchestrates; it does not replace domain logic. Operational tools call exact existing Stockland REST routes or domain service methods. Every tool declares stable name/version, owner, typed input/output/error schema, data classification, current permission, server-side scope source, risk/confirmation, idempotency, timeout/retry/rate limit, audit/trace, tests, compatibility and rollback.

No unrestricted SQL, generic CRUD, arbitrary HTTP destination, unrestricted filesystem, or shell capability is exposed to operational agents. The Developer Agent uses a different, narrower repository/build tool surface in its isolated runner.

## 8. Authority and business invariants
- Identity, role, branch/location, record scope and approver come from the authenticated ERP session and server-side policy.
- A0 = read/explain; A1 = draft/recommend; A2 = scoped reversible action; A3 = material action with the configured user confirmation and existing ERP approvals; A4 = high-impact action under authorized Owner/Management/professional control.
- An agent cannot approve its own proposal or override statutory, employment, privacy, audit, finance, stock or quality controls.
- Daily POS stays upload → validate → stage → reconcile → Branch Manager review → Branch Manager release → exactly-once posting. Branch Manager is the final and sole business release authority; no additional Owner approval is inserted after release.
- Daily POS, Product Master import and Receiving/New Arrival are separate workflows.
- Finance, warehouse, procurement and HR/payroll maker-checker remains as currently defined.
- The owner's supplied Ethiopian payroll/legal evidence is authoritative. Map it to effective-dated rules and test records; do not invent values or reopen evidence approval that is already satisfied.

## 9. Future business and technology expansion
The platform anticipates future change through extension contracts, not empty placeholder modules. When asked to add manufacturing or another business, the Developer Agent builds a complete module inside the same ERP: data model, services, screens, role/location policy, events, inventory/finance integration, reports, imports, tests, migrations, upgrade and rollback. It then registers the reusable capabilities so operational agents can use them.

New provider, model, document format, communication channel or device follows the same adapter lifecycle. Adopt mature and useful technology now; do not claim unconnected hardware or unsupported providers are active.

## 10. Reliability, privacy and recovery
Persist long-running tasks with queued/running/awaiting-input/awaiting-approval/completed/failed/cancelled/recovery states. Use idempotency keys, bounded queues, retries, dead-letter visibility, transactional outbox/reconciliation and operator-visible failure reasons. Normal ERP operations continue without AI or internet.

Treat files, prompts, QR/barcodes, external API results and generated patches as untrusted. Minimize personal data in model requests; protect HR/payroll and finance data; keep secrets server-side; log identifiers and outcomes rather than unnecessary payloads. Test prompt injection, cross-user/session isolation, cross-branch access, stale permissions, provider outage, duplicate concurrency, backup restore and rollback.

## 11. Implementation status rule
Existing branch code includes an initial gateway/provider/panel/device slice. That source presence is not proof that the complete agent planes or the full ERP workflows are operational. All remaining current-scope functions, interactive role tests, provider execution, Admin Developer Agent, Configuration Room, full end-to-end regression and upgrade/rollback verification must be completed before release is described as fully operational.
