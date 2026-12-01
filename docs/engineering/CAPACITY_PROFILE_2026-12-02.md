# Capacity profile and ERP independence, 2 Dec 2026

Owner instruction: forget the host memory constraint; the ERP must stand alone at full capacity, with no dependence on any external host, app or AI.

| Setting | full (default) | standard | compact |
|---|---|---|---|
| Internal scheduler tick | 60 s | 300 s | 900 s |
| Daily POS chunk / Product Master chunk | 1000 / 2000 | 300 / 500 | 50 / 100 |
| Max rows per import | 100,000 | 20,000 | 5,000 |
| Max upload | 64 MB | 24 MB | 8 MB |
| Sheet row nodes | 100,050 | 20,050 | 15,050 |
| Own WordPress cron event | on | on | off |
| Tick memory guard | 95% | 90% | 82% |

The memory guard only defers one maintenance tick to avoid a fatal out-of-memory error. It never blocks business work.

Implementation: ERP importer and parsers expose `max_import_rows()`, `max_file_bytes()`, `max_physical_rows()` (filters `stockland_import_max_rows`, `stockland_import_max_file_bytes`, `stockland_import_max_physical_rows`; the old constants are floors). The overlay class `Stockland_Capacity` registers the active profile on those filters. Tests: ERP suite s26 and the runtime harness.

Next engineering steps (not done yet): a durable in-ERP job queue table through the HR/schema governance path, background commit of very large imports, load test (gate E14), and the same profile for report exports.
