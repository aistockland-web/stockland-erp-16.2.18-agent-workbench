# Stockland ERP first-party background worker operations

**Product:** Stockland ERP 16.2.18  
**Runtime:** the existing WordPress/PHP plugin and MySQL/MariaDB database  
**Purpose:** execute the ERP-owned durable queue outside an interactive web request  
**Provider requirement:** none

## Runtime ownership

The queue, leases, idempotency keys, retry schedule, terminal states, audit references and business data remain inside the same Stockland ERP installation and its authoritative database. The worker is the ERP's own PHP CLI entry point. It loads the existing WordPress installation and the same plugin/domain services as the web application.

The worker does not connect directly to database tables to perform business transactions. Queue claiming uses the existing durable queue/lease implementation; registered handlers must re-read the current business record, re-check permissions/authority, and call the existing Stockland services. Agents and background workers cannot approve themselves, release Daily POS, post around the Branch Manager or bypass maker/checker.

No external scheduler, workflow SaaS, queue service, second ERP, browser tab or second business database is needed.

## Commands

From the WordPress installation root:

~~~bash
# Process currently due queue work once and exit.
wp stockland-automation-run

# Start the first-party ERP worker directly with PHP CLI (no WP-CLI package required).
php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=2

# A bounded maintenance/diagnostic run: stop after 15 minutes.
php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=2 --max-runtime=900

# Bounded test run: check the queue three times, then exit.
php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=1 --max-ticks=3

# WP-CLI is an optional diagnostic interface, not a worker runtime dependency.
wp stockland-automation-run
wp stockland-automation-worker --idle-sleep=2
~~~

The continuous worker is a first-party PHP CLI entry point bundled in the integrated installer. It locates and boots the same WordPress installation itself; it does not require WP-CLI to be installed. The operating system supervises this process on customer-controlled compute. The example unit file at deploy/systemd/stockland-erp-worker.service.example is a generic starting point, not a required hosting platform. Adapt the installation path, dedicated service account, filesystem permissions, PHP/CLI path, resource limits and restart policy to the actual environment.

The first-party CLI entry point accepts:
- --idle-sleep: seconds between empty/locked queue checks, 1–30, default 2;
- --max-runtime: maximum process life in seconds; 0 means no time limit, the normal supervised mode;
- --max-ticks: maximum queue checks; 0 means no count limit.

SIGTERM/SIGINT requests a graceful stop after the current bounded queue tick when the PHP CLI runtime supports pcntl. If signal handling is unavailable or the process is interrupted, the existing queue lease expires and the normal retry/recovery path can reclaim the job. A worker process never turns a non-idempotent business action into an unconditional retry.

## Resource and concurrency design

Every tick samples the actual PHP memory/execution environment and derives its own bounded time and memory budget. The worker has no application-wide full/standard/compact mode and does not impose a host-vendor ceiling on the ERP's imports or business features.

Run one worker initially, then measure:
- process RSS and CPU by job class;
- tick duration, queue depth and oldest queued-job age;
- active, completed, retried and dead-letter jobs;
- lease expiry, duplicate delivery and worker restart behavior;
- database connection count, lock wait, query latency and buffer/cache pressure;
- disk and upload growth, backup volume and restore duration.

Add worker processes only after confirming that job handlers are independently idempotent and the measured database/application budget supports parallel execution. The queue lease and transaction boundary remain authoritative; an additional worker is not permission to parallelize every business operation.

Long document/media processing must not starve POS, stock and finance request work. Work classes may be assigned separate process pools or concurrency budgets based on observed CPU, memory and I/O cost. Never tune away Branch Manager release, user/location checks, audit or maker/checker.

## Capacity benchmark acceptance

A numerical reference environment is not declared from one provider's VM catalogue. Benchmark the exact installer hash and overlay commit against a workload envelope that records concurrent sessions, branches, SKU/variant counts, daily transaction peaks, catalog import size, warehouse movements, report ranges, payroll batch size, document volume and retention.

Measure baseline, expected peak, burst, soak, DB contention, Product Master import, POS preview/reconciliation, physical count/transfer, finance close, payroll, agent retry/recovery, backup and restore. Report p50/p95/p99 latency, throughput, CPU, peak RSS, I/O, DB lock waits, queue age, disk use, RPO and RTO. Numeric server sizing is approved from those results plus explicit headroom. Until then, the environment architecture is defined, but a final numeric production capacity claim is not.

## Security and operations

- Use a dedicated non-root OS identity with only the file/database access required by the installed WordPress runtime.
- The worker reads configuration from the same protected WordPress installation. Never place secrets in the unit file, source repository, arguments or logs.
- Keep WordPress/PHP configuration, uploaded files, private HR documents, database storage and backup storage under their existing distinct access controls.
- Log job IDs, job class, result state, elapsed time and error class; never log employee/customer content, passwords, API keys, raw uploaded documents or model secrets.
- Monitor queue age, dead-letter count, worker restart loops, lease recoveries, database exhaustion, disk pressure and backup freshness.
- Back up the database and files together to a separate failure domain and prove restore. A running queue worker is not a backup.
- During an upgrade, stop or drain workers, install the exact signed/hashed package, run health and queue checks, then resume. Roll back to the recorded prior package if health checks fail.

## Availability boundary

Interactive ERP operations continue through the normal web/API path when the background worker is stopped. The worker is needed for continuous execution of queued asynchronous tasks, not for another copy of the ERP. When no worker is running, the existing request-driven due-work tick remains a fallback; autonomous queue processing requires that the customer starts and supervises the included first-party worker process.
