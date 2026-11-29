# Server-side architecture and agent integration: upgrade note (16.2.18)

Status: working foundations plus a proposed design. ERP 16.2.18 behaviour is unchanged; nothing below weakens an approval gate.

## 1. Why the change
The earlier build assumed shared hosting (InfinityFree): request-bound imports, small chunks, no cron, no shell. An always-on VM removes those limits. What was actually shared-host-driven in the code was only import chunking and the absence of scheduled work; the plugin has no WordPress cron. Both are now handled server-side.

## 2. Implemented and tested (suite s25; 26 suites on a fresh install of the rebuilt installer)
| Capability | Where | Proof |
|---|---|---|
| Real scheduler (cron container, `DISABLE_WP_CRON`) | `deploy/oracle-free` | compose file runs `wp cron` and `wp stockland health` |
| Server-side import worker | `wp stockland import-commit` | s25 G1-G5: needs an acting user, Sales Employee refused (403), Branch Manager posts, replay is a no-op, stock 10 to 7 |
| Health command | `wp stockland health` | s25 G6, audit chain OK |
| Larger chunks on a server | filters `stockland_import_*_chunk` | clamped 10-2000 |
| API intake | `POST /import/daily-sales/api` | s25 C1-C7, D1-D9 |
| Bluetooth / WiFi / API patterns | POS Integrations registry and Daily POS cards | s25 B1-B4, E1-E2 |

## 3. Agent integration design (proposed, not built)
Four agents, all outside the ERP's authority boundary. They read and stage; humans release.

1. **Ingestion agent** (n8n): Gmail/Drive/schedule triggers, strips quoted replies, parses exports, calls the ERP Push API (staging only). A template is included.
2. **Data/memory agent** (n8n + pgvector): embeddings of SOPs, product notes and past exceptions for retrieval; explains why a row was rejected from the ERP's own validation messages. Read-only ERP access.
3. **Operations copilot**: summarises `wp stockland health`, stuck imports, low stock and unusual variances into a daily message. Cannot approve, release, post or edit.
4. **Self-builder**: proposes code or workflow changes inside the sandbox container, runs the e2e suites against a throwaway site, and opens a pull request. It has no production credentials, no Docker socket and no merge right; a human reviews and merges, and the CI gates must pass.

Guardrails: maker-checker stays in the ERP (Branch Manager release, Owner approvals); every agent authenticates as a named low-privilege ERP user and lands in the audit chain; agents get no payroll/HR vault access; the kill switch is revoking that user's Application Password.

## 4. Technology choices
- n8n (self-hosted) for triggers and glue: logic stays visible and exportable as JSON.
- Postgres + pgvector for memory: one free, self-hosted store.
- Gemini or Groq free API tiers for LLM calls: no GPU; treat rate limits as a design constraint and queue work.
- Cloudflare Tunnel for HTTPS and webhooks without open inbound ports.
- WP-CLI as the ERP's server-side interface: one audited code path (the REST handlers) for UI, API and worker.

## 5. Not done / owner actions
- Oracle account creation needs the owner's card identity check; Gmail account and OAuth consent must be done by the owner. Credentials are never pasted in chat; any token already shared should be rotated.
- The agents in section 3 are design only; build them once the VM is live and the worker has run on real data.
- Production-readiness gates (owner, legal, payroll, SOP, independent pen test) are unchanged and still open.
