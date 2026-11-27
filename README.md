# Stockland ERP 16.2.18 — Agent-Native Workbench

Private engineering workbench for adding an operational agent, provider adapters, device capabilities and future-ready extension points to the existing Stockland Ethiopia ERP.

**Not a replacement ERP.** Target platform remains the existing WordPress/PHP plugin, PHP 8.3/8.4, WordPress 6.8+, MySQL 8 or MariaDB, and the current `stockland/v16` domain/REST contracts.

## Source package uploaded

- File: `STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER (7).zip`
- GitHub-reported size: 2,251,794 bytes
- SHA sidecar value: `de7b087906e82185de1782af1125f3194c6904785afb5338e0c828c743d38a08`

The sidecar filename omits GitHub's upload suffix `(7)`, while the digest is the previously recorded 16.2.18 installer hash. The Codespace build MUST recompute the uploaded ZIP's bytes and stop if the hash differs. This workbench has not silently substituted the package.

## Boundaries

- No edits to the original ERP source repository or production installer.
- All changes in `work/agent-native-integration`; main remains untouched.
- Existing WordPress/PHP platform, MySQL/MariaDB, business routes, role scope, stock and financial ledgers stay authoritative.
- No Laravel, PostgreSQL, Redis, Angular migration; no second ledger.
- Greenfield manufacturing functions from the attached project are not represented as existing Stockland functions.

## Two agent planes

1. **Operational ERP Agent:** runs in the authenticated Stockland session, retrieves permitted data, processes permitted files, prepares workflow drafts and invokes only registered capabilities through existing ERP services.
2. **ERP Evolution / Codex Agents:** run only in the isolated developer workspace to inspect, implement, test and review code. They are not runtime business users and receive no production secrets.

Copilot/Codex/OpenAI/custom services are not interchangeable by configuration label alone. Every runtime provider needs a real supported endpoint, authentication contract, adapter and tests. Codex remains a developer-plane tool. A Copilot adapter is not “connected” until a callable service endpoint and permissions are verified.

## Workbench map

- `docs/WORK_AGREEMENT.md`
- `docs/architecture/stockland-agent-native-integration.md`
- `docs/architecture/technology-advancement-roadmap.md`
- `docs/plan/integration-execution-plan.md`
- `docs/acceptance/functional-test-matrix.md`
- `config/providers.json`, `config/capabilities.json`, `config/devices.json`
- `.devcontainer/`, `.github/workflows/`, `.codex/agents/`
- `integration/stockland-agent-bridge/`, `scripts/build/`, `scripts/qa/`

## Open browser Codespace

[Create Codespace on the integration branch](https://github.com/codespaces/new?repo=1474918924&ref=work%2Fagent-native-integration). Choose `work/agent-native-integration`. Desktop VS Code is not required.

After the environment starts, the post-create script verifies the exact installer hash, builds the integrated plugin, installs it in the disposable WordPress service, activates the plugin and creates the `[stockland_app]` QA page. Open port 8080 from the Codespaces **Ports** panel. The disposable WordPress administrator credentials are stored in the gitignored file `build/verification/wp-qa-login.txt`. Inspect `build/verification/installer-check.json` and run `bash scripts/qa/run-static-tests.sh` for a repeatable check.

All testing uses disposable local WordPress/MariaDB services. Never put production credentials, employee/payroll data, customer records, real POS files or live database backups into this repository.

## First delivery scope

The first vertical slice provides source verification, provider/capability configuration, a safe runtime gateway, authorized read tools, non-posting workflow briefs, camera scanning, exact Product Master code resolution, Code 128/QR labels and browser print/PDF. Voice and other peripheral adapters remain progressive extensions with device/browser acceptance. The initial four-hour session is a delivery target, not a claim that every device and future provider can be fully production-accepted within that time.

Evidence labels: PASS, FAIL, NOT RUN, BLOCKED, NOT APPLICABLE, PENDING OWNER INPUT.
