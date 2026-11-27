# Stockland Agent Workbench — Engineering Instructions

## Mission
Evolve the existing Stockland ERP 16.2.18 into an agent-native, device-aware application without replacing its platform, ledgers, permissions, workflows or production installer in place.

## Source rules
- Source package is the uploaded 16.2.18 installer ZIP; expected digest is in `config/source-package.json`.
- Never modify the original `aistockland-web/Erp-version-16.1.89` repository or delivery branch.
- Work only on `work/agent-native-integration` or a new review branch based on it.
- Preserve installer bytes. Extract to disposable build folders and write overlay output elsewhere.
- No secrets, .env, WordPress salts, provider keys, DB dumps, employee records, payroll, customer data or real transaction exports in Git.
- Preserve current WordPress/PHP + MySQL/MariaDB platform. Do not import the other project's Laravel/PostgreSQL/Angular stack.

## Two planes — do not merge

### Operational ERP Agent
May interpret intent, discover currently authorized capabilities, retrieve permission-filtered records, process permitted documents, create structured drafts/proposals and coordinate a workflow through the current ERP.

Must not:
- Run shell/SQL, arbitrary file access, generic CRUD, source edits, migrations, role changes, deployment or unrestricted HTTP.
- Supply its own user identity, role, branch, scope, approver or approval.
- Post payment/journal/payroll, release POS imports, change prices, approve PO/transfer, release holds or perform destructive actions without current Stockland approval.
- Bypass maker-checker or record/location scope.

### Developer / Codex Agents
May inspect isolated source, create patches, run tests, review diffs and prepare PRs using synthetic data. No production secrets, live DB access or unattended production deployment. Custom agent prompts are not a security sandbox; enforce actual limits through parent sandbox, repository permissions and branch controls.

## Stockland invariants
- One existing Stockland company and one inventory/financial source of truth.
- Central Warehouse, Goro, Gerji, Mexico and Megenagna are Stockland-specific locations.
- Preserve current routes under `stockland/v16`, capability IDs, schema IDs, ledger semantics, posted rows, audit history and workflow rules.
- No destructive DDL, truncate, reseed, historical rewrite or second accounting engine.
- HR lifecycle schema approval and payroll statutory-rule gates remain separate.
- Ordinary ERP screens/API keep working with AI, internet or device services offline.

## POS contract — fixed
Daily third-party POS intake: Sales Employee/Branch Manager upload → validate → stage → reconcile → Branch Manager review → Branch Manager “RELEASE TO ERP” → exactly-once posting. Agent may help with parsing, SKU mapping, exceptions and preview; it cannot release/commit. Branch Manager is final and sole business release authority. No extra Owner approval is inserted after the Branch Manager release.

Daily POS import, Product Master import and Receiving/New Arrival remain three separate workflows.

## Capability contract
Every tool declares stable name/version/domain owner, typed schema, data classification, current permission and scope source, risk tier/confirmation, idempotency/timeout/retry/rate limit, audit/trace, tests, deprecation and rollback. Only registered tools are shown to a model. Recheck authorization at execution time. Tool/model arguments are untrusted.

## Required change workflow
Read exact package and governing docs → scope one implementation slice → patch in overlay → PHP/JS/JSON/zip static tests → disposable WP + MariaDB/MySQL functional tests → independent read-only security/QA review → commit with exact evidence → PR. Do not call NOT RUN a pass or imply production readiness from a syntax check.

Evidence labels: PASS / FAIL / NOT RUN / BLOCKED / NOT APPLICABLE / PENDING OWNER INPUT.
