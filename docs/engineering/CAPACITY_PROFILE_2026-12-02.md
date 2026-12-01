# Capacity profile and ERP independence — 2 December 2026

The 16.2.18 development target is a self-managed Linux WordPress/PHP/MySQL ERP, not the retired shared-host configuration. The default full profile raises the previous software ceilings and sizes work against the actual server. Hardware, OS/cgroup and database limits remain real boundaries.

| Setting | full (default) | standard | compact |
|---|---:|---:|---:|
| Scheduler fallback tick | 60 s | 300 s | 900 s |
| Daily POS chunk / Product Master chunk | 5,000 / 10,000 | 300 / 500 | 50 / 100 |
| Maximum import rows | 1,000,000 | 20,000 | 5,000 |
| Maximum upload | 512 MiB | 24 MiB | 8 MiB |
| Physical spreadsheet rows | 1,000,050 | 20,050 | 15,050 |
| Queue jobs per tick | 50 | 15 | 3 |
| PHP tick budget | 30,000 ms | 8,000 ms | 150 ms |
| WordPress Cron fallback | on | on | off |
| Same-host CLI worker | primary | primary | optional |

The full profile is the default. Standard and compact are administrator-selected compatibility profiles, not automatic caps inherited from the former host. Attachment intake still calculates real upload_max_filesize, post_max_size, WordPress upload size, PHP memory headroom and provider limits before accepting a file.

## Execution model

The PHP CLI worker runs on the same Linux host as the ERP and is supervised by systemd. It loads the existing WordPress bootstrap and drains the same MySQL queue. The queue supports idempotency, atomic claims, expiring leases, retries/backoff, dead-letter state and post-commit event dispatch. WordPress Cron and ordinary requests are fallbacks. Without the local worker, a quiet site cannot guarantee clock-time work.

The CLI worker requests memory_limit=-1 by default and no PHP execution timeout. This remains subject to OS/cgroup memory and CPU, physical server resources, DB connection capacity and disk. PHP-FPM is configured separately; the included pool example starts with a 1 GiB request memory limit and 512 MiB upload allowance. Adjust concurrent FPM workers to actual RAM.

## Source implementation

- Stockland_Capacity: full/standard/compact import and queue budgets.
- Stockland_Server_Automation: MySQL durable job store, signed-trigger replay protection, worker leases, queue execution and WP-Cron/request fallbacks.
- includes/cli/stockland-worker.php: same-host PHP CLI worker installed through the included systemd service scripts.
- Four post-commit ERP events: Daily POS staged, Daily POS released only after verified POSTED, Product Master staged and Product Master imported only after POSTED.

## Limits deliberately retained

These are business, security or physical-integrity controls, not old hosting ceilings: Stockland role/location scope, lock/idempotency, source validation, audit chain, maker/checker, Branch Manager's final POS release, transaction integrity, PHP runtime safety reserve, and actual server resources.

Detailed server setup is in docs/operations/SERVER_CAPACITY_AND_WORKER_DEPLOYMENT_2026-12-01.md.
