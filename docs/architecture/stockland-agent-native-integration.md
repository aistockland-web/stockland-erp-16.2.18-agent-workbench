# Stockland ERP — Agent-Native Integration Architecture

## 1. Strategic goal
Make the existing ERP capable of integrating changing AI providers, workflow capabilities, document intelligence and devices without a platform reconstruction. Adopt mature, valuable features now; pilot emerging ones; do not add speculative placeholder modules.

The supplied standard's transferable elements are two separate agent planes, role-specific operational work, a typed capability registry, risk tiers, task persistence, evaluation and a governed extension lifecycle. Its Laravel/PostgreSQL/Angular platform is not imported.

## 2. Existing platform anchors
The source package establishes a WordPress plugin and PWA; PHP services for product/SKU, sales, inventory, ledger, workflow, accounting, requisition, sourcing, HR/payroll and integrity; REST routes under `stockland/v16`; `Stockland_Authority`, `Stockland_Roles`, location checks, `Stockland_DB` and existing audit/ledger infrastructure.

The agent gateway is a thin application layer, not another ERP backend.

## 3. Two planes

### Operational ERP Agent
Runs as the currently authenticated Stockland user. It interprets requests, discovers only permitted tools, retrieves approved records, processes approved files, prepares drafts/mappings/exceptions, obtains missing fields, routes a proposal for user review and reports the actual ERP result. It never edits source code, runs migrations or deploys.

Role specialists may include Product/SKU, Warehouse/Inventory, POS/Reconciliation, Wholesale, Procurement, Finance, HR/Payroll, Management and SOP/Knowledge. They share the same server-side policy; they are not unrestricted data principals.

### ERP Evolution / Codex Agents
Run only inside the private developer Codespace. Roles: Chief Architect, WordPress/PHP Engineer, Agent Integration Engineer, Frontend/Device Engineer, Security Reviewer, QA/Concurrency Reviewer and Documentation Reviewer. No live production DB, credentials or deployment authority. Custom agent prompt instructions do not isolate permissions; the parent session sandbox and GitHub access do.

## 4. Runtime design
```
Existing Stockland frontend/PWA
  ├─ normal ERP screens
  ├─ contextual agent panel
  └─ camera/scanner/QR/voice adapters (progressive)
          │ existing WP session + REST nonce
          ▼
Stockland Agent Gateway (PHP)
  ├─ conversation/task controller
  ├─ provider adapter registry
  ├─ typed capability registry
  ├─ current-user permission/scope resolver
  ├─ bounded orchestrator and specialist router
  ├─ safe file-intake/preview
  ├─ task state, retry and idempotency
  └─ audit/trace/cost/latency
          │ fixed allow-listed tool handlers
          ▼
Existing Stockland REST routes and domain services
  ├─ Product Master/SKU, Stock/Warehouse, transfers/receiving
  ├─ POS import/reconciliation, Wholesale, Procurement
  ├─ AP/AR, expenses, journals, GL/PLEDGER
  ├─ HR/payroll, SOP, reports and audit
          ▼
Existing MySQL/MariaDB tables and ledgers
```

No second transaction API is introduced. Agent endpoints only orchestrate; tools call exact existing Stockland routes/domain methods. No arbitrary SQL, arbitrary HTTP destination, filesystem or shell tool.

## 5. Provider interface
Stable provider adapter accepts messages, typed tool definitions and limits; normalizes text, function calls, refusal/incomplete/error state, usage and trace ID. It does not own business rules, approval policy or persisted ERP data.

The first real adapter is OpenAI Responses. Later providers implement the same contract. Copilot requires a verified callable Copilot Studio/Graph endpoint and authentication; a subscription or coding agent is not an API. Codex remains development-plane only.

## 6. Capability contract
Each capability requires stable name/version, owner, typed input/output/error schema, data class, current user/role/location scope, required permission, risk tier, confirmation/approval, idempotency, timeout/retry/rate limit, audit trace, tests, compatibility and rollback. Capability discovery is dynamic and permission-aware; recheck at execution. Model never supplies identity, role, branch or approver.

## 7. Stockland role-specific work
| Domain | Agent contribution | Human/domain boundary |
|---|---|---|
| Product/SKU | Search, duplicate detection, variant mapping suggestions, draft preparation | Product Master permission and authorized human maintenance |
| Warehouse/Inventory | Resolve SKU/location, read stock, prepare pick/transfer/receiving checklist, explain discrepancy | Existing movement, receiving, adjustment/count permissions |
| Retail POS | Parse file, mapping/total checks, stage and preview, exception explanation | Branch Manager remains final and sole release authority |
| Wholesale | Availability and order-response drafts, reconciliation support | Existing pricing, reservation, credit and posting controls |
| Procurement | Extract PO/GRN/invoice evidence and compare supplier documents | No supplier award, PO approval, stock posting or bank change |
| Finance | Matching/reconciliation support and explanations | No payment/journal/refund/tax posting |
| HR/Payroll | Approved-policy retrieval and lifecycle evidence-gap explanation | No adverse employment decisions, payroll run, payout or tax-rule activation |
| Management | Explain authorized KPIs with source and denominator | No fabricated cause or out-of-scope branch access |

Manufacturing line operator, CMT, SMV/SAM, sewing WIP and factory costing are not current Stockland runtime modules.

## 8. Autonomy tiers
A0 read/explain; A1 draft/recommend; A2 reversible low-impact scoped action; A3 material transaction with explicit user review and existing ERP authority; A4 high impact with Owner/Management/professional approval. Agent cannot self-approve. A confirmation click does not override an existing ERP approval.

## 9. State, reliability and privacy
Persist long jobs outside model context with created/interpreting/awaiting-input/prepared/awaiting-review/executing/completed and exception states. Every write capability specifies idempotency, transaction, timeout, retry, outbox and reconciliation. Initial conversation history is bounded per user; durable task/event storage requires an additive schema increment after package inspection.

Treat files, source pages, QR/barcodes, device messages and external tool output as untrusted. Hash original files, retain source rows/pages, parse with file-size/time limits, never execute macros, minimize PII, and never send unnecessary HR/finance/customer data to external models.

If AI is disabled or offline, normal ERP workflows continue.

## 10. Extension manifest and lifecycle
Manifest: publisher, ID, version, compatibility, dependencies, entry points, capabilities, events, permissions, data classes, config references, migrations, tests, owner, install/upgrade/disable/rollback. New technology: official-source and license check → security/value review → contract → synthetic prototype → tests → owner-approved feature flag → monitor → upgrade/retire.
