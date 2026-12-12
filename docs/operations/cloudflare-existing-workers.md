# Existing Cloudflare Workers — deployment boundary review

**Observed against the Stockland Cloudflare account on 13 December 2026.** This is a configuration snapshot, not a permanent entitlement or deployment guarantee. Re-check the account before future infrastructure changes.

## Keep the two Worker identities separate

Stockland has two distinct deployed Workers:

- **`erp`** — the existing `https://erp.aistockland.workers.dev` service. The observed deployed script name is `erp`; its active version and workers.dev hostname are already in use. The Cloudflare API read for this snapshot reported compatibility date `2026-11-13`, no compatibility flags, no resource bindings, no Durable Object bindings and no Worker secrets. Do not rename, delete, or replace this Worker.
- **`stockland-agent-router`** — a separate, optional Workers AI inference endpoint at `https://stockland-agent-router.aistockland.workers.dev`. It has the Workers AI `AI` binding and serves the OpenAI Chat Completions contract used by the five operational specialist provider routes. Its bearer secret binding name is `STOCKLAND_ROUTER_API_KEY`; Cloudflare does not disclose the value, so a metadata listing cannot prove that it matches the key saved in the ERP.

The operational agents do not run inside the `erp` Worker. The WordPress/PHP ERP remains the business system of record. The five agent routes use the separate `stockland-agent-router` endpoint when the Owner selects and successfully tests that provider.

## Why the supplied Agents SDK example must not be deployed to `erp`

The sample configuration that changes the Worker to `main: src/index.ts`, imports the `agents` package, adds `Assistant` as a Durable Object, and introduces a `new_sqlite_classes` migration is a different application architecture. The current Stockland workbench is a WordPress/PHP/MySQL ERP; it does not contain that proposed `src/index.ts` entry point or an `Assistant` class. Deploying that sample to the existing Worker name `erp` would replace the currently deployed script rather than attach the ERP to it.

Therefore:

- Keep `name: "erp"` and the existing deployed script untouched.
- Do not add a Durable Object binding or migration merely because the sample includes one.
- Do not replace the existing entry point with `src/index.ts`.
- Do not run `wrangler deploy` from the reference Worker folders in this repository. They are source references, not a production deployment package.
- Do not move the ERP database, authorization, POS, inventory, finance, payroll or business posting authority into a Cloudflare Worker.

The repository folders `runtime/adapters/cloudflare-worker-reference/` and `intake/reference/cloudflare-worker/stockland-agent-runtime/` are explicitly retained as optional reference source. They describe a separate, narrowly scoped authenticated read-only report bridge with prerequisites that are not currently provisioned. They do not provide the five-agent operational runtime and are not instructions to deploy over `erp`.

## The supported operational-agent connection

Use the Owner Agent Configuration Room's guided Cloudflare setup. It connects the five specialist routes to the existing `stockland-agent-router` Chat Completions endpoint, stores each route key encrypted on the ERP server, and runs a harmless live function-calling probe for each specialist. Only routes that pass should be enabled.

The Developer Agent's isolated GitHub Actions runner and the floating inbox's OpenAI Responses/Realtime multimodal provider remain separate provider connections. A Cloudflare Chat Completions route is not a replacement for either.

## Secret safety

A bearer key that has been shared in chat, source, issue comments or logs must be treated as exposed and rotated. Generate a fresh key in the ERP Owner screen, add that same value as the Cloudflare `STOCKLAND_ROUTER_API_KEY` secret, deploy the router Worker, and then use the same value in the ERP guided connection screen. Never put the secret in Wrangler files, installer archives, the Git repository or release receipts.
