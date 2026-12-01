# Optional reference deployment: Oracle Cloud Always Free (Ampere A1)

> **Reference example only — not a Stockland provider requirement.** This directory documents one provider-specific way to host server-side services. Oracle Cloud is not required by the ERP, this workbench, the installer or the provider-neutral architecture. No Oracle account, VM, API or source server is connected by this repository. Do not provision Oracle resources as a prerequisite to development or ERP operation.
>
> The canonical architecture is provider-neutral: see docs/PROVIDER_NEUTRAL_SERVER_SIDE_EXECUTION_ARCHITECTURE_2026-11-30.md. Another compatible server, managed runtime or worker provider may implement the same contracts through a separate adapter. Keep provider SDKs, resource IDs and deployment credentials out of the ERP core.

This example illustrates a possible always-on VM topology with a scheduler and background services. It is not deployment evidence and has not been verified against the user's approximately 510 MB shared-host budget. In particular, the sample 512 MB PHP memory setting and sandbox resource limits are specific to this VM example and must not be copied into a constrained shared-host deployment.

## What runs
| Container | Role |
|---|---|
| `db` | MySQL 8 (WordPress + ERP tables) |
| `wordpress` | WordPress + the Stockland ERP plugin (PHP 8.3, 512 MB, 300 s, 64 MB uploads) |
| `cron` | Real scheduler: `wp cron event run --due-now` every minute; `wp stockland health` every hour |
| `n8n` + `n8n_db` | Triggers (Gmail, schedules, Drive), agent routing; Postgres with pgvector for agent memory |
| `sandbox` | Self-builder workspace: no Docker socket, no host mounts, no production secrets, capped CPU/RAM |
| `cloudflared` | HTTPS for the ERP and n8n without opening ports |
| `backup` | Daily dump, 14 copies |

## Server-side operations added to the plugin
- `wp stockland import-commit <job_id> --user=<id> [--type=daily|product]` commits a staged job to completion with no browser/HTTP limit. It runs as that ERP user, so Branch Manager release, branch scope, locks and audit apply exactly as in the UI.
- `wp stockland health` verifies the audit chain and reports stuck/partial imports (exit code 1 = attention).
- Filters `stockland_import_daily_chunk` and `stockland_import_product_chunk` (10-2000) raise chunk size on a server; shared hosting keeps 50/100.
- `POST /wp-json/stockland/v16/import/daily-sales/api`: authenticated JSON push (staging only). Used by n8n, POS middleware or branch services.

## Set-up (about 1 hour)
1. Oracle Cloud Free Tier account (a card is needed for the identity check; stay on Always Free, do not upgrade). Create a `VM.Standard.A1.Flex` instance, Ubuntu 24.04, 4 OCPU / 24 GB, 200 GB boot volume. If capacity is full, retry later or choose another availability domain.
2. On the VM, install Docker and the Compose plugin from Ubuntu's packages, then add your user to the `docker` group and log in again.
3. Copy this folder to the VM, run `cp .env.example .env` and fill every value (`openssl rand -base64 32`). Keep the n8n encryption key somewhere offline.
4. Cloudflare Zero Trust: create a tunnel, put its token in `CLOUDFLARE_TUNNEL_TOKEN`, add two public hostnames: ERP -> `http://wordpress:80`, n8n -> `http://n8n:5678`. Protect n8n with a Cloudflare Access policy.
5. `docker compose up -d`. Open the ERP hostname, finish the WordPress setup, then upload `STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip` (Plugins > Add New > Upload).
6. Import `n8n/gmail-pos-export-to-erp-api.workflow.json` into n8n, create the Gmail OAuth credential and an HTTP Basic credential (a Sales Employee's Application Password), set the registered POS device id and branch, then activate.
7. Weekly: `docker compose exec cron wp stockland health`; monthly: restore-test a backup.

## Free-tier realities
- Oracle can reclaim an Always Free VM idle below 20% CPU/network/memory for 7 days; the cron loop and n8n keep it active.
- Gmail push (Pub/Sub) needs `users.watch()` renewed within 7 days; the template uses polling, which needs nothing extra.
- Tokens and passwords live only in `.env` and n8n credentials. Never commit them; rotate anything pasted into a chat or ticket.
