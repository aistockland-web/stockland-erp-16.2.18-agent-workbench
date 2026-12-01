# Cloudflare companion runtime — included with Stockland ERP 16.2.18

This source component is bundled inside the same Stockland ERP 16.2.18 integrated
agent/technology upgrade. It is an optional remote execution adapter, not a
second ERP and not a WordPress plugin subsystem. WordPress/PHP/MySQL remains the
only business system of record.

## Scope shipped in this package

- HMAC-SHA256 authenticated ingress, timestamp window, one-use nonce, idempotency
  conflict checks, body hashing and request-size/schema limits.
- Durable Cloudflare Workflow source with bounded read retries and terminal
  handling for permanent 401/403/rejection responses.
- D1 schema for opaque execution identifiers, idempotency hashes, status and
  timestamps only; bounded nonce/workflow-metadata retention.
- One connected business operation only: `ERP_REPORT_READ`, through the
  aggregate-only WordPress route
  `GET /wp-json/stockland/v16/agent/insights/`.
- The Worker validates the response contract and rejects individual sale rows,
  personal fields, unknown keys and unbounded values.
- `INTAKE_VALIDATE`, `RECONCILIATION_SCAN` and `ERP_INVENTORY_SUMMARY_READ` are rejected by both ingress and Workflow.
  Document intake is contract-only and disabled. Daily POS, Product Master and
  Receiving destinations remain separate; no source document bytes are sent to
  the Worker, D1, model prompts or logs.

The source branch used for this companion is
`aistockland-web/Erp-version-16.1.89` /
`infra/stockland-intelligent-technology-layer-2026-11-29` at PR #164 head
`0b9303493db1e83b112de88cbfd9fc408515c99d`. The current product PR also
contains a later inventory-summary path. That path is deliberately **not
included as an enabled operation** here: the ingress allowlist rejects
`ERP_INVENTORY_SUMMARY_READ`, the Workflow only dispatches
`ERP_REPORT_READ`, and migration `0003_inventory_summary_read.sql` is not
bundled.

## Owner-controlled runtime prerequisites

The package does not provision or deploy any resource. Before any future
activation, the Owner must re-check current Cloudflare documentation and account
inventory, create a separate D1 database and Workflow binding, set the actual
database identifier, and provision the following secrets independently:
`AUTH_SECRET`, `ERP_BRIDGE_HMAC_SECRET`, and the WordPress Application
Password for a dedicated service user. The service user also needs an active,
explicitly branch/location-scoped Stockland ERP profile and the custom bridge
capability assigned to that user only. The matching WordPress HMAC secret must
be separately configured in `wp-config.php`/environment.

No secrets, service account, capability assignment, D1 resource, Workflow
resource or deployment are included. The pre-existing asset-only Worker named
`erp` is not modified. If the hosting provider blocks inbound authenticated
REST calls, do not bypass that control; the bridge remains inactive.

## Local validation

Use Node.js 22.12 or later. Run `npm ci` then `npm test`. Local Wrangler/D1
simulation is permitted only with synthetic test data and local secrets. Never
run `wrangler deploy` as part of this package build. The installable WordPress
plugin remains independently usable with its provider and remote runner
disabled until the Owner configures them.

## Business authority

This Worker has no direct MySQL access and no generic SQL/CRUD, file-system,
arbitrary HTTP or business-posting tool. It cannot approve or post POS,
receiving, inventory movement, transfer, adjustment, journal, payroll, payment
or payout. The assigned Branch Manager remains the final and sole Daily POS
release approver.
