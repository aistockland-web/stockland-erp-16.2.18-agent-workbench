# Capacity profile and ERP independence, 2 Dec 2026

Owner instruction: forget the host memory constraint; the ERP must stand alone at full capacity, with no dependence on any external host, app or AI.

The scheduler is the native WordPress-cron worker with request fallback, and the durable MySQL job queue (tables `stockland_agent_jobs`, `stockland_agent_trigger_nonces`) is in `class-stockland-server-automation.php`. The capacity profile sizes the work through that class's filters.

| Setting | full (default) | standard | compact |
|---|---|---|---|
| Worker time budget per tick | 15 s | 8 s | 4 s |
| Jobs per tick | 50 | 25 | 10 |
| Daily POS chunk / Product Master chunk | 1000 / 2000 | 300 / 500 | 50 / 100 |
| Max rows per import | 100,000 | 20,000 | 5,000 |
| Max upload | 64 MB | 24 MB | 8 MB |
| Sheet row nodes | 100,050 | 20,050 | 15,050 |
| PHP memory raised to the admin limit | yes | yes | no |

The worker still derives its budget from the host's PHP execution window and leaves a memory reserve, so a tick defers rather than dying with a fatal error. Business work is never blocked by these guards.

Implementation: the ERP importer and parsers expose `max_import_rows()`, `max_file_bytes()`, `max_physical_rows()` (filters `stockland_import_max_rows`, `stockland_import_max_file_bytes`, `stockland_import_max_physical_rows`; the old constants are floors). The overlay class `Stockland_Capacity` registers the active profile on those filters and on `stockland_server_automation_budget_ms` and `stockland_server_automation_max_jobs_per_tick`. Tests: ERP suite s26 and the automation runtime harness.

Still open: load test (gate E14); background commit of very large imports through the queue; the same profile for report exports.
