# Server-side execution, agent memory and event-trigger architecture — upgrade note (16.2.18)

Date: 30 November 2026  
Applies to: the isolated Stockland ERP 16.2.18 agent workbench and its server-side deployment design.

> **Provider-neutral clarification (30 November 2026):** The canonical target architecture is now defined in docs/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md. The Oracle deployment folder is an optional reference example only, not a required provider or active deployment. The ERP host's approximately 510 MB memory constraint means the four-agent runtime and substantial scheduled/event work belong in a separate server-side execution plane. This clarification does not claim implementation or deployment.
> PR intake and branch reconciliation are tracked in docs/RECONCILIATION_LEDGER_ERP_PULL_REQUESTS_2026-11-30.md.

## Status and scope

This note defines how server-side scheduling, event triggers, durable tasks and agent memory should fit around the existing Stockland ERP. It does **not** modify the frozen 16.2.18 ERP baseline, authorize deployment, or claim that the Oracle VM or agent services are running in production.

The current evidence supports four different status levels which must not be mixed:

- **Repository configuration exists:** Docker Compose, the cron loop, an n8n Gmail-trigger workflow template and the isolated sandbox configuration are committed.
- **Runtime deployment is not evidenced here:** there is no attached host deployment record, live health output, alert-delivery test or restore rehearsal proving the stack is running.
- **Some implementation is reported but not independently verifiable at the reviewed workbench `main` head:** the import worker, REST intake and suite s25 results are described in this note's earlier revision and deployment README, but the worker source, cited test runner and exact run logs are not linked in this workbench tree. The acceptance policy therefore classifies the related functional, authority and audit evidence as Unverified.
- **Agent memory and autonomous event orchestration remain design work:** the pgvector service is present as a container image choice, not as a completed knowledge-memory feature.

Reviewed workbench `main` head: `eee629c41fb9deaf0ec9ac569f69fd5c2c62ca4c`.  
Related isolated reference branch: `work/agent-native-integration` at `a17b2ed0023ee10e7fd4d15f31c572572228c0a2`. That branch is reference material and is not the 16.2.18 production installer.

The business system of record remains WordPress/PHP, MySQL/MariaDB, Stockland domain services, role/location authority, audit history and the existing inventory and financial ledgers. Agent services may assist with retrieval, explanation, ingestion and bounded background work; they are not a second ERP, ledger, identity system or approval authority.

## 1. What is present in the repository

| Area | Evidence in the repository | Accurate status |
|---|---|---|
| Server scheduler | `deploy/oracle-free/docker-compose.yml`, `config/cron-loop.sh`; WordPress sets `DISABLE_WP_CRON` | Scheduler configuration is present; no live-host execution evidence is attached |
| Health schedule | The loop runs `wp stockland health` hourly | Command invocation is configured; alert delivery and operational response are not evidenced |
| External trigger example | `deploy/oracle-free/n8n/gmail-pos-export-to-erp-api.workflow.json` | Importable starter template; placeholders, OAuth and activation still require configuration and test |
| n8n/Postgres | Compose has n8n and a `pgvector/pgvector:pg16` database image | Workflow database infrastructure is described; no Stockland memory schema, embedding pipeline, access filter or retention job is present |
| Import worker and API | Deployment README and prior architecture note describe `wp stockland import-commit` and the daily-sales Push API | Reported; implementation and exact test evidence are not verifiable from the reviewed workbench `main` tree |
| Agent-native branch | `work/agent-native-integration` contains an initial gateway/provider/panel, specialist definitions and contract-test scripts | Separate branch implementation slice; not evidence of production deployment or a complete agent platform |

The current acceptance-policy document is the controlling record for engineering-gate status. It records functional, compatibility, security, authority and audit evidence as Unverified where the exact source/run proof is missing. Do not promote a capability to “tested” solely because this architecture note or a README describes a test.

## 2. Memory architecture: separate conversation context from business truth

“Memory” has more than one meaning. Stockland must not treat a chat transcript, a vector result and an ERP transaction as equivalent data.

### 2.1 Memory layers

| Layer | Purpose | Authoritative store | Policy |
|---|---|---|---|
| Request context | Current user request and the tools/results needed to answer it | Current request/session | Discard after the request unless the user explicitly saves a task |
| Short-lived conversation context | Continue a conversation for the same authenticated user | User-scoped conversation record | Isolated by user and conversation; bounded message/token count; default 24-hour expiry; user-visible deletion |
| Durable operational task state | Continue imports, reconciliations and long-running agent work after a request ends | ERP-owned task/queue records in MySQL | Durable status, requester, branch scope, idempotency key, retry count, timestamps, trace/audit correlation and recovery state |
| Curated knowledge memory | Retrieve approved SOPs, product guidance and sanitized, reviewed operational lessons | Dedicated knowledge store using PostgreSQL + pgvector | Retrieval-only; every chunk has source/version/classification/role/location metadata and a retention rule |
| Transactional business data | Current stock, sales, prices, receipts, payroll, accounts and approvals | Existing ERP domain tables and ledgers | Always read live through an authorized ERP capability; never use embeddings as the current balance or calculation source |
| Engineering history | Code changes, tests, decisions and upgrade lineage | Git commits, PRs, CI artifacts and release manifests | Versioned and attributable; not mixed with business-user memory |

The isolated `work/agent-native-integration` branch contains a limited example of short-lived conversation context: it stores up to 20 messages under the current WordPress user and a conversation-specific user-meta key, treats records older than 24 hours as expired when accessed, and provides a user-scoped delete endpoint. The branch does **not** implement semantic/vector memory. Its 24-hour expiry is lazy (checked on access), not proof of scheduled deletion. Treat this as a prototype/reference, not an enforced production retention control.

That branch's developer-task list is also a bounded WordPress option holding up to 50 recent tasks. It is useful for a small UI history, but it is not the durable, transactional queue required for imports or long-running operational work.

### 2.2 What may enter curated knowledge memory

Approved, versioned knowledge may include:
- Stockland SOPs, training material, approved policy explanations and non-sensitive process guides.
- Product catalog descriptions and reference material that are already approved for the user's role and branch.
- Sanitized and reviewed summaries of recurring import or process exceptions, with personal, customer, employee and supplier identifiers removed where they are not necessary.

Do not embed or copy into agent memory:
- HR/payroll vault contents, salaries, compensation, bank details, employee identity documents, legal-opinion attachments or private personnel cases.
- Passwords, application passwords, API keys, tokens, encryption keys, session cookies or raw authentication material.
- Raw customer, supplier or employee records, private correspondence, live ledger rows or complete transaction exports merely to make them searchable.
- Unreviewed model output, prompt text, uploaded files or external tool responses as trusted facts.

Current stock, available quantity, selling price, tax, payroll, balances and approval status must be read from the live ERP through an authorized, typed capability at the time of the request. A vector similarity score is never authorization, proof of truth or an approval.

### 2.3 Retrieval and write controls

Every knowledge item should carry, at minimum: source path/URL, source hash, version/effective date, business owner, classification, permitted roles, permitted branch/location scope, ingestion timestamp, reviewer/status and expiry/review date.

Enforce access **before** content reaches the model:
1. Authenticate the user in Stockland.
2. Derive role, branch/location and record scope from the server-side session and authorization services.
3. Apply the same filters to the knowledge query and verify the source access before returning each chunk.
4. Provide citations/source identifiers in the answer; make uncertainty and stale-source status visible.
5. Log the retrieval IDs and outcome without logging unnecessary personal or confidential content.

A model instruction such as “do not reveal other branches” is not an access-control mechanism. Retrieval filters must not be caller-editable and must not trust a role or branch value supplied in chat, JSON or a webhook.

Shared memory is curated, not automatic. Do not persist every conversation as company knowledge. A separate review/curation process must approve a reusable lesson, link it to its source, remove prohibited data and assign an expiry. Source updates and revocations must invalidate affected chunks. User conversation deletion and knowledge-source withdrawal must have explicit deletion paths, including vector rows and cached copies.

### 2.4 Database separation

The Compose file currently uses the pgvector image for `n8n_db`, which n8n itself uses as its application database. This does not create a Stockland memory system. Before enabling knowledge retrieval:
- Create a separately named database or isolated schema and least-privilege database role for Stockland knowledge memory.
- Apply a versioned migration that explicitly enables the vector extension and creates the required tables, indexes and metadata constraints.
- Keep n8n workflow/execution data separate from curated knowledge records.
- Encrypt transport and storage, restrict network access, define backup/restore and deletion behaviour, and test role/location isolation.
- Do not make the vector database a source of truth for ERP business records or a replacement for ERP audit tables.

No pgvector schema, ingestion service, embedding job, retrieval authorization layer or memory-retention job is currently evidenced in this repository. Therefore shared semantic memory is **not implemented**.

## 3. Server-side scheduler and trigger model

### 3.1 Scheduler that is actually configured

The Compose configuration disables request-driven WordPress cron using `DISABLE_WP_CRON` and starts a dedicated `cron` container. `deploy/oracle-free/config/cron-loop.sh` waits for WordPress installation, then:
- invokes `wp cron event run --due-now` approximately once per minute;
- invokes `wp stockland health` hourly.

This is a container-managed scheduler loop, separate from a visitor's HTTP request. It is not evidence that a host has been provisioned or that the services have passed a live operational test.

The current loop writes the health attention message to the container log, but the repository does not demonstrate delivery to an alert channel, an assigned responder, escalation, or an incident-response test. The WordPress cron command's output is suppressed in the loop. Those gaps align with the acceptance policy's Partial operations-readiness status.

Keep scheduled callbacks short. Their primary job should be to claim/dispatch due work and record outcomes. Large imports, document extraction, model calls and external API waits belong in bounded workers or orchestrated jobs, not in a long-running PHP web request or a single unbounded WP-Cron callback.

### 3.2 Trigger sources and present status

| Trigger | Intended use | Current status |
|---|---|---|
| Schedule | Hourly health; daily reconciliation/summary; periodic cleanup and retention | Health schedule is configured; other agent schedules are design until separately registered and tested |
| Gmail attachment polling | Receive third-party POS exports | One n8n template polls every minute; sender, host, label, branch and POS-device values are placeholders |
| ERP business event | React to a released import, receipt, transfer, count or other authorized ERP event | Architecture target; a durable event-outbox/dispatcher is not evidenced in the reviewed workbench `main` |
| API/webhook arrival | Receive POS middleware or another registered external system | A staging-only Push API is described; exact live endpoint verification, signature/replay protection and end-to-end run proof are not attached here |
| User action | Start an explanation, draft, preview or approved workflow | Existing ERP UI remains the normal entry point; agent capability availability must be checked for the current user |
| Device event | React to an authorized scanner/POS/device adapter | Device/provider contracts are present in the separate agent-native branch; real connected-device event execution is not demonstrated by this server deployment note |

The included Gmail workflow is an **example intake template**, not a production-ready integration. It contains a sample sender, placeholder ERP hostname, placeholder Gmail label, a placeholder registered POS device ID and a fixed branch-location value. Its CSV parser is intentionally simple and is not sufficient for quoted commas, embedded newlines, locale-specific numbers or all third-party POS formats. Before activation, replace these values, validate the real file contract, test malformed and duplicate files, and verify that an unsuccessful ERP response cannot cause the source email to be marked processed.

### 3.3 Recommended event flow

For a business event that should cause asynchronous work, use this sequence:

1. The ERP completes the authorized business transaction and writes a corresponding event to an ERP-owned transactional outbox in the same database transaction.
2. A dispatcher claims the outbox event and sends a signed, minimal event envelope to the internal queue or approved n8n webhook. The event includes a unique event ID, event type/version, source record ID, occurred-at time and correlation ID; it does not include secrets or unnecessary personal data.
3. The receiver validates the signature, timestamp, nonce/replay window, schema, event version and allow-listed source. It acknowledges receipt only after durable enqueue.
4. A durable worker claims the task with a lease/lock and idempotency key. It reloads the source record and current user/branch/role permissions from the ERP; it does not trust stale permissions embedded in the original event.
5. The worker invokes only a registered, versioned Stockland capability with typed input and output. Any human approval requirement pauses the task and returns it to the correct ERP screen or approval queue.
6. The worker records result, error class, retry state, source/event ID and audit correlation. Duplicate deliveries return the stored result or safely no-op; they do not repeat stock or ledger effects.

Use at-least-once delivery with idempotent consumers rather than claiming exactly-once network delivery. Protect against duplicate workers with database-backed claims/leases, bounded retries with backoff, a visible dead-letter/recovery state and operator-visible failure reasons. A process restart must not lose a task or silently mark it complete.

Suggested durable task states are: `queued`, `running`, `awaiting_input`, `awaiting_approval`, `completed`, `failed`, `cancelled` and `recovery`. Store requester/actor, source event, branch scope, capability/version, attempt count, next retry, idempotency key, timestamps and correlation IDs. Keep chat history separate from this queue.

### 3.4 Division of responsibility

- **ERP / MySQL:** business rules, permissions, transactions, outbox, task state, final audit and approval decisions.
- **WP-CLI worker:** invokes bounded ERP operations through the same domain/permission path as the UI and REST API; it is not a bypass around them.
- **Container scheduler:** runs due WordPress events and health checks.
- **n8n:** external trigger intake, routing, file movement, notifications and bounded orchestration. It must not become the ledger or approval engine.
- **PostgreSQL + pgvector:** only the future curated retrieval index, once the separate schema and access controls exist.
- **LLM provider:** produces explanations, extraction results and drafts. It does not grant authority or persist business truth.

The ERP must continue normal operations if n8n, the LLM provider, Cloudflare Tunnel or the vector database is unavailable. Queue work for retry or expose a clear failure; do not make POS, warehouse, finance or payroll depend on an AI provider being online.

## 4. Authority, Daily POS and worker identity

The existing ERP's role, branch/location, approval, audit and maker-checker controls remain authoritative. Agents and automation may read, explain, validate, stage and prepare work only within the permissions of the authenticated ERP user and their registered capability set.

For Daily POS the mandatory sequence remains:

**Upload → validate → stage → reconcile → Branch Manager review → Branch Manager release → exactly-once ERP posting.**

The Branch Manager release is the final and sole business release authority. Do not add a second Owner/Management approval after that release. Conversely, an n8n trigger, scheduled task, API key, agent answer or worker process is not a Branch Manager release and cannot manufacture one.

A background worker may complete bounded processing only after the ERP confirms the required release state and records the real releasing user and approval receipt. It must preserve the original initiating/releasing actor and task identity in the audit chain. A CLI argument such as `--user=<id>` must never become a general impersonation switch: reject arbitrary caller-supplied privileged IDs, re-check current permission and branch scope server-side, and prove that the release event was genuinely recorded before posting. The worker must not sign or approve on behalf of a Branch Manager.

The reported `wp stockland import-commit <job_id> --user=<id>` and s25 role/replay results remain **unverified at the reviewed workbench head** until the exact implementation and reproducible logs are linked. The acceptance policy records the associated functional, authority and audit gates as Unverified. This note does not promote those gates.

The three import workflows remain distinct:
- Daily third-party POS sales import;
- Product Master catalog import;
- Receiving/New Arrival import.

An agent must not merge them into one generic upload or use a successful staging response as proof of posting.

## 5. Agent capability and risk boundaries

The separate `work/agent-native-integration` branch contains an initial gateway/provider/panel slice. Its contract tests and architecture documents are useful references, but branch presence alone is not proof of a successful CI run, production deployment or full operational readiness.

The reviewed branch code currently limits operational capabilities to A0/A1 read/explain and draft/recommend patterns. The gateway's instructions and test contracts explicitly exclude Daily POS release/commit tools. The broader A0–A4 model in the architecture document is a target model, not evidence that A2–A4 are implemented.

Keep these planes separate:
- Operational agents receive only registered business capabilities and no repository-editing, deployment or arbitrary shell tools.
- The engineering/self-builder runner uses a separate isolated workspace, synthetic data, short-lived repository access and PR-only delivery. It has no production database, production credentials, HR/payroll vault or Docker socket.
- Do not copy or merge the in-product Admin Developer Agent or Configuration Room from `work/agent-native-integration` into the frozen 16.2.18 installer as part of this server-side upgrade note. Any decision to adopt that separate product direction requires its own isolated change, integration plan, tests and release lineage.

Risk tiers must be enforced by the ERP gateway, not selected by model output:
- **A0:** read and explain.
- **A1:** draft and recommend.
- **A2–A4:** not enabled by this note; when implemented, they must reuse the existing ERP confirmation, approval and maker-checker controls for the affected operation.

No agent may approve its own proposal, release Daily POS, change payroll/statutory rules, bypass warehouse/finance approvals, modify audit history or create unregistered capabilities. HR/payroll vault content remains excluded from agent memory and retrieval.

## 6. Deployment and operational hardening

Before the server stack is treated as operational:
1. Pin n8n and cloudflared images to tested versions or immutable digests. The current Compose file uses mutable `latest` tags; the acceptance policy records this as a supply-chain gap.
2. Validate Compose configuration and run fresh-install/upgrade tests on the actual target architecture and supported PHP/database versions.
3. Confirm `DISABLE_WP_CRON`, the cron container's shared WordPress volume and filesystem ownership; prove scheduler execution after container restart and after a missed interval.
4. Prove that health failures reach an alert destination, that an accountable responder receives them, and that backup/import failure alerts work.
5. Define numeric RPO/RTO, encrypt and copy backups off the VM, and complete a timed restore rehearsal. A local daily dump with 14 copies is not a restore test.
6. Test task claims, concurrent delivery, retries, dead-letter recovery, idempotency, provider outage, network interruption and queue backlog.
7. Run role/branch isolation tests, prompt-injection tests and stale-permission tests for all agent retrieval and tool paths.
8. Keep credentials in VM environment/secret storage and n8n credentials; never in source, workflow JSON, prompts, logs or chat. Rotate any credential previously exposed.
9. Keep sandbox egress allow-listed and pin its dependencies. Do not expose a Docker socket or production secrets to the builder.

The current `cron-loop.sh` is a small first scheduler. For higher workload, move from an in-process polling loop to a supervised scheduler plus a durable worker queue with explicit leases and metrics, without changing the ERP's business-authority boundary.

## 7. Acceptance and upgrade policy

The controlling acceptance record is `docs/ACCEPTANCE_POLICY_EVIDENCE_AND_ENGINEERING_GATES_2026-11-30.md`. This architecture note does not override it.

As recorded in that policy on 30 November 2026:
- Track A (the Owner-declared Ethiopian payroll/legal rule set and its synthetic test evidence) is closed under the Owner's recorded decision; no additional developer sign-off or independent opinion is introduced by this note.
- Track B remains not closed. The individual engineering-gate statuses and CAP actions in the acceptance policy remain controlling. In particular, missing exact-commit test/source evidence is Unverified, not Met; operations readiness, data protection, supply chain, backup/restore and other Partial/Open actions remain as recorded.
- Publishing a GitHub pre-release follows the release rule in that policy. This note does not add an approval ceremony or remove any runtime approval, audit or maker-checker control.

Upgrade isolation:
- Keep the 16.2.18 baseline installer and its existing runtime authority controls unchanged.
- Put server orchestration, memory services and any agent integration in this workbench/deployment layer or another separately versioned overlay.
- Package and test an additive upgrade with exact source commit, immutable dependencies, manifest, checksum, SBOM/provenance and rollback evidence before applying it to an installation.
- A documentation update is not a deployment, migration, activation or production acceptance.

## 8. Immediate implementation order

1. **Prove the scheduler and host:** deploy the Compose stack on a disposable VM, confirm the cron loop and hourly health execution, capture logs, restart the containers and prove recovery.
2. **Verify ERP worker contracts:** link the exact worker/API source and test artifacts; test role allow/deny, branch scope, release receipt, idempotent replay, audit integrity and stock/ledger effects on a disposable database.
3. **Harden the Gmail/POS trigger:** replace every placeholder, validate the actual CSV contract, authenticate the sender, test duplicates and errors, and prove that the workflow marks a message processed only after a durable staging acknowledgement.
4. **Implement durable event/task processing:** ERP transactional outbox, authenticated dispatcher, task/lease tables, idempotent consumers, bounded retries, dead-letter recovery and correlated audit.
5. **Implement memory as a separate feature:** provision the isolated pgvector database/schema, approved-source ingestion, metadata ACL filters, citations, retention/deletion and isolation tests. Begin only with approved SOPs and non-sensitive product/process knowledge.
6. **Add operational alerting and recovery evidence:** tested alert delivery, responder/runbook, encrypted off-host backup, restore rehearsal and explicit RPO/RTO.
7. **Re-evaluate the affected acceptance gates:** attach exact commit/run/artifact evidence to the acceptance record. Do not infer completion from this design note.

## 9. Files and branch references

- Scheduler: `deploy/oracle-free/docker-compose.yml`, `deploy/oracle-free/config/cron-loop.sh`.
- Backup loop: `deploy/oracle-free/config/backup-loop.sh`.
- External trigger template: `deploy/oracle-free/n8n/gmail-pos-export-to-erp-api.workflow.json`.
- Deployment instructions: `deploy/oracle-free/README.md`.
- Agent sandbox policy: `agent/SELF_BUILDER_SANDBOX_POLICY.md`.
- Acceptance/CAP status: `docs/ACCEPTANCE_POLICY_EVIDENCE_AND_ENGINEERING_GATES_2026-11-30.md`.
- Separate agent-native reference: [`work/agent-native-integration`](https://github.com/aistockland-web/stockland-erp-16.2.18-agent-workbench/tree/work/agent-native-integration), especially `docs/architecture/stockland-agent-native-integration.md`, `docs/architecture/technology-advancement-roadmap.md` and `integration/stockland-agent-bridge/`.

## 10. Change boundary

This revision changes this architecture note only. It does not change the ERP source, installer ZIP, scheduler code, n8n workflow, memory database, branch protection, deployment environment or production records. It does not close the CAP or claim any host-side test has passed.
