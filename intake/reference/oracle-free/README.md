# Oracle / Docker / n8n scenario reference — not the InfinityFree installer runtime

The files in this folder are preserved from `aistockland-web/Erp-version-16.1.89` branch `delivery/stockland-full-erp-completion-2026-11-11` for comparison and historical design provenance.

They describe an always-on Oracle VM scenario with Docker containers, a resident cron loop, a daily backup shell loop and n8n Gmail polling. That model depends on facilities that are not present in the target InfinityFree free shared-host plan. These files are not copied to the ERP plugin ZIP, are not invoked by PHP, and are not required for normal Stockland ERP use.

Their intent is translated selectively:

- periodic server checks: PHP request-driven due-tick inside a real ERP/WordPress request;
- business triggers: internal PHP hooks emitted only after the corresponding ERP transaction commits;
- backup: no automated unattended database dump is claimed on the InfinityFree plan; use the Owner-approved hosting backup/export and tested restore procedure;
- Gmail POS intake: not enabled by this package; Daily POS remains the existing ERP upload/stage/reconcile/Branch Manager release process.

A request-driven tick is server-side, but it is not an autonomous cron daemon. A quiet site cannot execute scheduled work until a real request reaches the server.