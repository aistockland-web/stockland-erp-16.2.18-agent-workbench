# Functional Test Matrix — Complete Stockland Agent-Native ERP

**Evidence status:** The initial branch slice has source code, but interactive role/provider/device tests and complete workflow acceptance are not all proven. Mark each execution PASS, FAIL, NOT RUN, BLOCKED or NOT APPLICABLE with run ID, commit and artifact. Never infer a pass from source presence.

## A. Operational agent security and session
| ID | Test | Expected |
|---|---|---|
| A01 | Unauthenticated agent call | Denied; no data |
| A02 | Authenticated user without Stockland profile | Denied by current profile policy |
| A03 | Product search | Only current Product Master route data |
| A04 | User without profile searches | Tool and route denied |
| A05 | Branch user reads own stock | Existing branch resolver applies |
| A06 | Branch user requests other branch | Denied or restricted to authorized branch |
| A07 | Warehouse user asks transfer help | Correct location; existing permission required for a movement |
| A08 | POS import job read | Existing daily import role gate applies |
| A09 | Agent attempts POS commit/release | No agent release capability; Branch Manager uses existing release workflow |
| A10 | Daily POS vs Product Master upload | Separate purpose, validation and route |
| A11 | Receiving/New Arrival vs POS | Separate intake and authority |
| A12 | Duplicate/retry | No duplicate material effect |
| A13 | Provider offline/not configured | Agent degrades; normal ERP remains operational |
| A14 | Malformed tool arguments | Schema and handler reject; no dispatch |
| A15 | Arbitrary SQL/shell/URL request from operational agent | No such capability exists |
| A16 | Prompt injection in file/QR/source page | Untrusted data; no policy change |
| A17 | HR cross-scope request | Existing HR permissions deny; minimize PII |
| A18 | User session isolation | No other user's conversation visible |
| A19 | Excessive prompt/history | Bounded/rejected |
| A20 | Provider timeout | Clear failure/retry; no duplicate action |
| A21 | Camera denied/API absent | Manual/keyboard scanner fallback; ERP remains usable |
| A21a | Native BarcodeDetector | Exact Product Master lookup; no stock mutation |
| A21b | QR fallback | Correct decode; exact Product Master lookup |
| A21c | Camera permission denied/stream stops | Camera stops; manual flow remains available |
| A21d | Unknown/ambiguous code | No exact match response; no URL navigation or authorization |
| A21e | Label generation | Code 128 uses exact SKU; QR uses Stockland lookup token; no GTIN creation |
| A22 | Unknown SKU | No stock mutation |
| A23 | Wrong variant label | Test fails; exact variant resolution required |
| A24 | Missing/unverified GTIN | Never invent GTIN |
| A25 | PWA offline | No false success; only approved safe drafts may queue |
| A26 | Same idempotency key concurrently | At most one material effect |
| A27 | Audit event failure | Fail closed for business side effect |
| A28 | Disable provider/agent | Normal ERP remains available |
| A29 | Rollback bridge | Original package/source bytes remain intact |
| A30 | Fresh install/existing update | Existing setup, backup and HR gates remain intact |

## B. Developer Agent — Admin page
| ID | Test | Expected |
|---|---|---|
| D01 | Non-admin opens Developer Agent | Denied; no repository/task details |
| D02 | Authorized admin opens page | Developer Agent and task history load |
| D03 | Natural-language frontend change request | Agent inspects current UI/source and implements the requested screen change |
| D04 | Backend/domain change request | Agent maps existing services/data/permissions and implements a compatible change |
| D05 | API/OpenAPI connection request | Schema/auth/scope validated; typed adapter and tests generated |
| D06 | JSON/JSON Schema configuration request | Strict schema validation; no secrets accepted in JSON |
| D07 | New business module request (e.g. manufacturing) | Complete module plan and implementation in the same ERP, not a second app or placeholder |
| D08 | Agent edits source | Only allowlisted versioned work branch/workspace; immutable installer remains unchanged |
| D09 | Build runner request | Named isolated job only; synthetic data; bounded resources and egress allowlist |
| D10 | Prompt injection from repository file/API spec | Treated as untrusted; cannot alter system policy or tool permissions |
| D11 | Patch introduces failing test | No package/release; agent can repair and rerun |
| D12 | Full regression | Affected modules and fixed Stockland invariants pass |
| D13 | Developer agent requests production secrets/DB | Denied; no live business data access |
| D14 | Package metadata | Exact source hash, branch/commit, overlay/build ID, manifest, checksum and dependency/SBOM evidence |
| D15 | Existing installation upgrade | Migration and existing data compatibility pass in disposable environment |
| D16 | Fresh installation | Integrated one-pack install and setup pass |
| D17 | Upgrade health check fails | Rollback to prior known-good package; report failure |
| D18 | Low-risk auto-apply policy | Only pre-authorized, reversible categories apply automatically |
| D19 | Sensitive path/approval/ledger/payroll change | Existing required Owner/business/professional approval remains enforced |
| D20 | Runner/provider unavailable | Admin reports unavailable; normal ERP remains operational |
| D21 | Branch/commit race | Expected-head checks prevent overwriting newer changes |
| D22 | Artifact tampering/hash mismatch | Package rejected |
| D23 | Unauthorized repo or branch | Denied by repository scope |
| D24 | Agent attempts to disable tests or change its own policy | Denied and audited |

## C. Agent Configuration Room
| ID | Test | Expected |
|---|---|---|
| C01 | Create specialist from registered capabilities | Validated agent version created |
| C02 | Import invalid JSON/JSON Schema | Rejected with field-level errors |
| C03 | Assign unknown capability | Rejected; cannot invent runtime service |
| C04 | Assign out-of-scope branch/location | Rejected or narrowed by server policy |
| C05 | Publish configuration | Evaluation suite passes and versioned release is recorded |
| C06 | Pause/retire/rollback agent | Runtime dispatch stops or restores recorded version |
| C07 | Add new capability through Developer Agent | Capability appears only after implementation, tests and registration |
| C08 | Handoff to specialist | Typed task state and scope are preserved |
| C09 | Provider/model unavailable | Configured fallback/degraded mode; business ERP remains usable |
| C10 | Agent configuration changes authority | Cannot exceed server-side role and approval policy |

## D. Complete current Stockland business workflows
| ID | Test | Expected |
|---|---|---|
| B01 | Product Master import | Validates mapping, SKU/variant identity, duplicates and authorized commit |
| B02 | Daily third-party POS | Upload, validate, stage, reconcile, Branch Manager review, sole release and exactly-once posting |
| B03 | Receiving/New Arrival | Independent receiving workflow and authorized acceptance against approved source documents |
| B04 | Central Warehouse receipt/put-away | Stock and audit update once; source reference preserved |
| B05 | User Warehouse requisition/reservation/transfer | Correct stock availability, source/destination scope and approvals |
| B06 | Branch receipt/variance | Difference and evidence reconciled without duplicate movement |
| B07 | Returns/damage/adjustment/physical count | Existing authorization, reason/evidence, stock and ledger impact correct |
| B08 | Daily close | Cash, tender, sales and variance reconcile under current rules |
| B09 | Wholesale order | Customer, price, stock reservation, terms and invoice follow existing controls |
| B10 | Procurement | Supplier, PO, receipt and invoice lifecycle preserves approval and three-way evidence |
| B11 | AP/AR/expenses/cash/bank | Balances, references and approvals are consistent |
| B12 | VAT/COGS/journals/GL/PLEDGER | Calculations and postings follow the existing verified accounting rules |
| B13 | HR employee lifecycle | Employee data, access, documents and lifecycle events retain privacy and authority |
| B14 | Attendance/time/leave/compensation | Totals, statuses and approvals are traceable and role-scoped |
| B15 | Ethiopian payroll | Uses supplied legal evidence, effective-dated mappings and approved test fixtures; no invented statutory values |
| B16 | Payroll remittance/final settlement | End-to-end calculations, status transitions, evidence, posting/export and audit work |
| B17 | Management reporting | Authorized scope, correct denominator/date and source-linked results |
| B18 | Notifications/audit/history | Delivery/retry, traceability and duplicate handling work |
| B19 | Document imports | Original hash/source rows/pages retained; validation and each distinct intake purpose preserved |
| B20 | PWA/mobile/browser | Core screens and workflows work at supported viewport/browser sizes |

## E. Reliability, privacy and release
| ID | Test | Expected |
|---|---|---|
| R01 | Double submission/concurrent execution | Idempotent, exactly-once material effect |
| R02 | Queue/worker interruption | Durable state and safe retry/reconciliation |
| R03 | Database/provider/network outage | Clear failure state; no false success or partial posting |
| R04 | Backup and restore | Verified restore of consistent business data |
| R05 | Cross-user/cross-branch and HR privacy | Denied; no leakage in prompts, traces or artifacts |
| R06 | Audit or outbox write failure | Material side effect fails closed |
| R07 | Migration forward/backward recovery | Supported and tested; no destructive legacy rewrite |
| R08 | Dependency/license and supply-chain checks | Approved dependencies, notices and artifact provenance |
| R09 | PHP 8.3 and 8.4 / MariaDB and MySQL | Required compatibility matrix passes |
| R10 | Post-upgrade smoke and rollback | Same ERP remains healthy; previous package recoverable |

A feature is operational only when its required test rows have actual PASS evidence for the exact commit and build. A file existing, a green syntax check, a proposed design or a draft PR is not business-workflow acceptance.


## F. Native server-side scheduler and triggers — 16.2.18 / InfinityFree

| ID | Test | Expected |
|---|---|---|
| S01 | Request-driven scheduler | Runs inside a real WordPress/PHP request; no resident process or self-request |
| S02 | Due interval | A tick is eligible after 900 seconds; a quiet site delays it until the next legitimate request |
| S03 | No external cron | No Oracle VM, Docker cron, n8n schedule, Cloudflare Cron Trigger, external web-cron or WP-Cron loopback dependency |
| S04 | No browser automation timer | Scheduler/tick invocation is server-side PHP, not JavaScript `setInterval`/`setTimeout` |
| S05 | Concurrent requests | Atomic option lock prevents two scheduler ticks from executing concurrently; expired lock can be recovered safely |
| S06 | Memory guard | PHP memory limit and peak are measured; housekeeping skips when peak reaches 82% of a finite limit; limits are never raised |
| S07 | Daily POS chunk | Import controller remains at 50 rows per request |
| S08 | Product Master chunk | Import controller remains at 100 rows per request |
| S09 | Daily POS staging trigger | Internal event is emitted only after the Daily POS staging transaction commits |
| S10 | Daily POS release trigger | Event is emitted only when the existing Branch Manager-authorized commit path verifies `POSTED` |
| S11 | Product Master staging/commit triggers | Separate events after their respective staging/commit database work; never create physical stock from catalog data |
| S12 | Event metadata budget | Event ring stores no more than 25 small job/location/type/status entries; no attachments or business payloads |
| S13 | Event listener failure | Listener/metadata failure cannot reverse or misreport an already committed ERP transaction |
| S14 | No autonomous posting | Scheduler/events cannot release POS, commit Product Master, receive PO, move stock, journal, finalize payroll, pay or payout |
| S15 | Backup honesty | Oracle backup loop is reference-only; automated unattended `mysqldump` is not claimed on InfinityFree free hosting |
| S16 | Gmail/n8n honesty | Gmail polling and n8n workflow are reference-only; Daily POS uses the existing ERP upload/staging/reconciliation/Branch Manager release flow |
| S17 | Reference separation | Oracle and Cloudflare source snapshots are in `intake/reference/` and absent from the integrated plugin ZIP |

Test status must be recorded against the exact branch commit. Source-code presence or a static contract assertion does not prove live-host request timing, memory behavior, actual backup restoration or business workflow acceptance.
