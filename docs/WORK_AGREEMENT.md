# Work Agreement — Stockland ERP Agent Workbench

**Repository:** `aistockland-web/stockland-erp-16.2.18-agent-workbench`  
**Integration base:** `work/agent-native-integration`  
**Product:** the existing Stockland Ethiopia ERP 16.2.18, evolved as one integrated WordPress/PHP application.

## 1. Objective
Deliver a fully operational ERP with two connected agent planes:
- **ERP Developer Agent:** a persistent developer inside Stockland Admin. It receives a natural-language feature request, API/OpenAPI document, JSON configuration or sample file; inspects the current ERP; develops the frontend/backend/domain changes; tests and packages the upgrade; and applies an authorized update to the existing ERP.
- **Operational agents:** specialist agents inside the business ERP that participate in live Stockland work through registered capabilities and current ERP authority.

This is not a separate ERP builder. The code execution environment is an implementation detail behind the Admin page. The owner interacts with the Developer Agent inside the ERP, not by copying source code or operating a developer terminal.

## 2. Admin workspaces
### Developer Agent
Inspect → plan → implement → test → build → upgrade → verify → rollback when needed. It can create or extend complete ERP modules, screens, services, data models, API/device adapters, workflows and tests in a controlled versioned workspace. It must work on the existing plugin and preserve the business system of record.

### Agent Configuration Room
Manage operational agent definitions through an accessible UI and validated versioned JSON/JSON Schema. Assign approved tools, capabilities, knowledge, events, role/location scopes, providers, limits, handoffs and policies. New agents should be configurable without agent-specific code when their required capabilities already exist. When they do not, the Developer Agent builds the missing reusable capability first.

## 3. Current ERP scope — deliver now
The active implementation scope includes Product Master and SKU/variants; retail and wholesale POS; Central and User Warehouse Management; receiving/new arrivals; requisitions, reservations, transfers, receipts, returns, damage, adjustments, physical counts and daily close; customers and suppliers; procurement; AP/AR, expenses, cash/bank, VAT, COGS, journals, GL/PLEDGER and reports; HR lifecycle, attendance/time, leave, compensation and Ethiopian payroll/remittance/final settlement; notifications, audit/history, document import, printing/export, SOP/knowledge and the responsive PWA.

No current business process may be left in the UI as a draft or empty placeholder. Incomplete implementation is work to finish in this delivery, not a future roadmap item. The project must report test evidence honestly and must not claim an untested workflow is live.

## 4. Platform and source of truth
Preserve the existing WordPress/PHP 8.3/8.4 plugin, MySQL 8 or MariaDB, Stockland REST routes, domain services, role/location permissions, inventory identity, audit and financial ledgers. The uploaded production installer is immutable input. Integrate changes as a deterministic overlay and produce one integrated upgrade package for the same ERP. Do not import another project's Laravel/PostgreSQL/Angular stack or create a second ledger/database.

## 5. Developer Agent execution
- The Admin page is the user-facing control surface; an isolated, short-lived runner performs source editing, builds and tests.
- Use repository-scoped, time-limited credentials; no live production database, user data, HR vault, production secrets or direct production shell in the code runner.
- The agent may edit application files, add complete modules, produce additive schema migrations, run test/build commands from an allowlist, create a versioned branch and prepare a single upgrade package.
- Every package records source installer hash, workbench commit, overlay/build ID, migration plan, compatibility, checksum, dependency notices/SBOM, test results and rollback path.
- Avoid repeated developer sign-offs. Routine changes progress through the automated pipeline. Low-risk reversible changes may use a pre-authorized auto-apply policy; sensitive production releases retain one clear authorization boundary and tested backup/rollback.
- A failed test or policy check blocks packaging/application; the agent may repair and rerun without asking the owner to repeat the original request.

## 6. Operational agent policy
Use typed JSON Schema tools and registered capabilities only. Each invocation resolves the current ERP user, permission, branch/location and record scope on the server and rechecks before any action. The model cannot set identity, approver, role or location scope.

| Tier | Meaning | Control |
|---|---|---|
| A0 | Read/explain | Current access only |
| A1 | Draft/recommend | Visible, non-posting draft |
| A2 | Reversible low impact | Existing scoped permission and audit |
| A3 | Material transaction | Explicit user confirmation plus existing ERP authorization/approval |
| A4 | High impact | Authorized Owner/Management/professional approval |

Agents cannot approve their own work. The Developer Agent's source-editing tools are not exposed to operational agents or ordinary business roles.

## 7. Fixed Stockland workflows
- Daily POS: upload → validate → stage → reconcile → Branch Manager review → Branch Manager "RELEASE TO ERP" → exactly-once posting. Branch Manager remains the final and sole business release authority. Do not insert an additional Owner approval.
- Product Master import and Receiving/New Arrival are independent workflows; do not combine them with Daily POS.
- Preserve existing finance, stock, procurement and HR maker-checker and posting rules.
- The supplied Ethiopian payroll/legal evidence is authoritative. Map it into effective-dated rules and tests without inventing values or reopening evidence requests already satisfied.

## 8. Future expansion without ERP replacement
A request for manufacturing, another business line, a new external API, a device or a new provider is handled by the same Admin Developer Agent. It extends the same plugin with complete screens, services, schemas, events, permissions, reports, accounting/stock integration, migrations, tests and rollback. The new capability is then added to the registry so operational agents can use it. Do not create future placeholder modules or promise configuration alone can implement a capability that does not yet exist.

## 9. Handover
Each completed change includes business purpose/role, affected API and files, data/permission impact, positive/negative/duplicate/concurrency/outage tests, privacy/performance checks, migration/rollback, exact commit/CI/artifact/hash and accurate PASS/FAIL/NOT RUN/BLOCKED status. A design or partial slice is not the completed ERP.
