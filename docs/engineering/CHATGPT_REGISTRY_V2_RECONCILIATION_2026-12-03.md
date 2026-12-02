# ChatGPT registry v2 and host-adaptive limits: reconciliation, 3 Dec 2026

Source branch: `fix/production-agent-runtime-quality-2026-12-01` (tip 09c782fb at review time), merged into `main` with the capacity profile.

What came in: replaceable operational-agent registry v2 (atomic replace, audit, rollback, Owner JSON import/preview/export UI), provider-neutral realtime voice, packaged durable automation queue, registry v2 E2E.

Defects found at the merge and fixed:
1. Gateway parse error: unescaped apostrophe in a single-quoted string (line 1287). The plugin would fail to load.
2. The builder checked `private function registered_capability_names()` while the Gateway, validators and Owner configuration use the public method, so every integrated build was blocked.
3. The upgrade-contract test still looked for the removed request-driven marker; it now asserts the WordPress-cron plus request-fallback plus durable MySQL queue markers.

Open item, not wired: `class-stockland-import-resource-limits.php` (host-adaptive upload, row and chunk limits derived from PHP memory) is not loaded by anything yet. The ERP importer already honours the capacity profile through the filters `stockland_import_max_rows`, `stockland_import_max_file_bytes`, `stockland_import_max_physical_rows` and the chunk filters. Policy decision recorded: the capacity profile is the authority for the standalone ERP (default `full`); host-derived memory limits may be used only as a safety ceiling and must never reintroduce the small fixed limits. Wire it as that ceiling or drop it in a later change.

Independence: the ERP depends on no external server, scheduler, app or AI service. The Oracle/n8n/Cloudflare material stays reference-only.
