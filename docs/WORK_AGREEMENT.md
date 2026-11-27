# Work Agreement — Stockland Agent-Native Integration

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Working branch:** `work/agent-native-integration`  
**Target:** existing Stockland ERP 16.2.18 one-pack WordPress plugin.

## 1. Objective
Make the ERP agent-native and technology-adaptive. The operational agent must participate in real role work—interpret intent, retrieve authorized records, process documents, prepare drafts, validate next steps, stage proposals, coordinate workflows and return a concise result. It must do more than read reports, but existing ERP services and human approvals retain transaction authority.

Codex/developer agents remain a separate development plane, not live operational users.

## 2. Included scope
- Provider-neutral runtime adapter contract, provider JSON registry and capability catalogue.
- Typed tools, permission-aware discovery, current-user/location checks, risk tiers and trace.
- Contextual assistant panel integrated with current ERP page/PWA.
- Bounded conversation/task continuity and non-posting workflow briefs.
- Document-intake foundation for XLSX/CSV/PDF with source preservation and preview.
- Camera, barcode/QR generation and reading, scanner and printer interfaces.
- Future voice and external device/provider connectors behind adapters.
- Stockland workflow task participation for Product/SKU, Inventory/Warehouse, Daily POS, Wholesale, Procurement, Finance, HR and Management.

## 3. Not imported from the manufacturing project
The supplied greenfield project targets Laravel/PostgreSQL/Angular and has manufacturing/line/WIP/SMV/CMT functions. These are not present as live capabilities in Stockland 16.2.18. They may guide future adapter categories, but no factory/MES/PLM module or manufacturing data model is silently introduced.

## 4. Platform/source of truth
Existing WordPress/PHP, MySQL/MariaDB, REST/domain controllers, Stockland role/location scope, audit and the current inventory/financial ledgers remain authoritative. No production DB is copied to Codespaces.

## 5. Autonomy
| Tier | Meaning | Control |
|---|---|---|
| A0 | Read/explain | Current access only |
| A1 | Draft/recommend | Visible, non-posting draft |
| A2 | Reversible low impact | Existing scoped permission + audit |
| A3 | Material transaction | Explicit user confirmation, then existing ERP authority/approval |
| A4 | High impact | Explicit Owner/Management/professional approval |

Agent cannot approve its own proposal. Confirming a proposal does not bypass an existing approval step.

## 6. POS control
Agent can parse and preview but cannot release or commit daily POS. Branch Manager remains the final and sole business release authority. Do not add a second Owner approval. Daily POS, Product Master import and Receiving/New Arrival are independent flows.

## 7. Provider/connector flexibility
A provider swap changes the adapter and configuration, not business rules or capability handlers. OpenAI Responses is the first real adapter. Copilot Studio/custom providers need a real supported endpoint, auth contract and adapter tests. Codex is developer tooling, not a runtime model provider. Secrets live only in server-side secret configuration.

## 8. Delivery/timebox
The user has allocated roughly four hours for the initial work session. Prioritize the verified source, workbench, a safe agent vertical slice, CI/package workflow and tests. Full device certification, every provider, all roles and production UAT cannot be inferred from the first build.

## 9. Change control
No change to original source repository or installer. No push to this repository's main from the work branch. New schema, material workflow, statutory/payroll, credential activation and production release need explicit owner approval. Routine implementation within the agreed scope should proceed without repeated pauses.

## 10. Handover
Each slice includes business purpose/role, exact files/API, data and permissions, positive/negative/duplicate/concurrency/outage tests, privacy/performance, disable/rollback, exact commit/CI/artifact/hash and accurate PASS/FAIL/NOT RUN/BLOCKED status.
