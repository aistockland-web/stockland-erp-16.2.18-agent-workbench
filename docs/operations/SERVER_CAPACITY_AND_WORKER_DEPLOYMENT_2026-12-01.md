# Stockland ERP 16.2.18 — Server capacity and worker deployment

This guide configures the integrated ERP on a self-managed Linux host. It is not intended for InfinityFree or other restricted shared hosting. The certified 16.2.18 master installer remains immutable; install the separately built additive agent/runtime upgrade over the matching 16.2.18 plugin.

## Tested software baseline

The integrated source pipeline targets PHP 8.3 and 8.4, MariaDB 10.11 and MySQL 8.0. The PHP build uses mysqli, pdo_mysql, zip, xmlreader and intl. Attachment inspection uses fileinfo; safe Office Open XML inspection also needs ZipArchive. A dedicated Linux host with PHP CLI, PHP-FPM and systemd is required for the unattended local worker. PHP CLI must also provide the PCNTL signal functions used for graceful SIGTERM/SIGINT shutdown.

## Capacity profile

The default full profile uses 5,000 Daily POS rows and 10,000 Product Master rows per chunk, 1,000,000 rows and 512 MiB per import, 1,000,050 physical spreadsheet rows, 50 queued jobs and a 30-second request tick budget. Standard and compact are administrator-selected compatibility profiles.

Configure `STOCKLAND_CAPACITY_PROFILE=full` in the PHP environment or `define('STOCKLAND_CAPACITY_PROFILE','full');` in wp-config.php. A saved `stockland_capacity_profile` option takes precedence.

## Same-host worker deployment

1. Install and activate the integrated 16.2.18 plugin upgrade in the existing WordPress installation.
2. Confirm the plugin folder is `wp-content/plugins/stockland-erp-app` and `includes/cli/stockland-worker.php` exists.
3. Confirm PHP CLI can load the same WordPress `wp-config.php` and connect to the existing MySQL/MariaDB database. Confirm PCNTL is available with `php -r 'exit(extension_loaded("pcntl") && function_exists("pcntl_async_signals") && function_exists("pcntl_signal") ? 0 : 1);'`.
4. Run the included installer as root, passing the absolute WordPress root and service account:

   `sudo bash wp-content/plugins/stockland-erp-app/deployment/systemd/install-worker.sh /var/www/stockland www-data`

5. Check the service with `sudo systemctl status stockland-erp-worker.service` and logs with `sudo journalctl -u stockland-erp-worker.service -f`.
6. The service polls every five seconds by default. It calls the durable queue directly through PHP CLI; no HTTP request, remote scheduler, n8n, Docker or second database is required. `systemctl stop` and `systemctl restart` send SIGTERM; the worker completes its current bounded tick, emits a structured STOPPED event and exits cleanly.
7. The service environment file is `/etc/stockland/erp-worker.env`. It sets `STOCKLAND_WP_ROOT`, `STOCKLAND_WORKER_SCRIPT`, `STOCKLAND_WORKER_MEMORY_LIMIT=-1` and `STOCKLAND_WORKER_POLL_SECONDS=5`. It contains no model key or DB password; WordPress reads the existing `wp-config.php`.

Stop/remove the service with `sudo bash wp-content/plugins/stockland-erp-app/deployment/systemd/uninstall-worker.sh`. Removing the service does not delete queued jobs. WordPress Cron and ordinary requests remain fallback paths.

## PHP-FPM pool example

Review `deployment/php/stockland-fpm-pool.conf.example` and apply the values to the correct PHP-FPM pool. The example uses a 1 GiB PHP request memory limit, 512 MiB upload limit and 520 MiB POST limit. Size these per-process values against physical RAM and the number of concurrent FPM workers. The CLI worker has a separate memory limit and execution-time configuration.

Attachment intake intersects the product profile with actual `upload_max_filesize`, `post_max_size`, WordPress upload size, PHP memory headroom and provider limits. It rejects uploads larger than the host can safely receive; a product profile cannot override php.ini or a physical server limit.

## Optional local model — no cloud API key

Ollama is an optional same-host model runner. The provider adapter connects only to `http://127.0.0.1:11434/v1/responses` and refuses non-loopback destinations. Configure these values in the PHP-FPM environment or wp-config.php:

- `STOCKLAND_AGENT_ENABLED=1`
- `STOCKLAND_AGENT_PROVIDER_ADAPTER=ollama_local`
- `STOCKLAND_AGENT_MODEL=<installed-model-name>`
- `STOCKLAND_AGENT_ENDPOINT=http://127.0.0.1:11434/v1/responses`
- `STOCKLAND_OLLAMA_VISION_ENABLED=1` only after verifying the selected model has vision support.

No cloud API key is required for local inference. The Ollama engine repository is MIT-licensed, but each model has its own license and download terms. The built-in local adapter declares text/function calling; image input is opt-in. It does not advertise document, spreadsheet, audio, realtime voice or video processing.

## Optional external provider

The OpenAI Responses adapter remains optional. Configure `STOCKLAND_AGENT_ENABLED=1`, `STOCKLAND_AGENT_PROVIDER_ADAPTER=openai_responses`, `STOCKLAND_AGENT_API_KEY`, `STOCKLAND_AGENT_MODEL` and an HTTPS endpoint allowed by `STOCKLAND_AGENT_PROVIDER_ALLOWED_HOSTS`. Keep credentials in server-side environment/configuration only. API usage is separately billed; it is not bundled or assumed by the ERP.

Other adapters can be registered through `Stockland_Agent_Provider_Interface` and the `stockland_agent_provider_adapters` filter. Replacement adapters must pass the same Stockland role/location, typed tool, modality and security contracts.

## Developer agent and Codespaces

Codex CLI is a development tool used from a private local development workstation or private development VM (not Codespaces and not the production host); it does not run operational Stockland transactions or replace the ERP worker. ChatGPT-based sign-in depends on the connected account's plan/workspace entitlements. API-key authentication is separate and usage-billed. Do not put Codex/GitHub credentials in the ERP plugin, operational agent registry or provider settings.

## Database, security and recovery

The worker uses the same ERP MySQL/MariaDB database. It has no separate database or remote queue. Maintain encrypted database and plugin backups and verify restore procedures. Before updating the plugin, stop the worker and back up the application/database. After installation, verify queue schema, worker heartbeat, status endpoint, role/location E2E, POS Branch Manager release rules and importer separation.

The worker is not a general SQL executor. Queue handlers must be registered in trusted PHP source and use existing Stockland domain services. It dispatches post-commit events but cannot approve or post POS, receiving, inventory transfers, journals, payroll or payments.
