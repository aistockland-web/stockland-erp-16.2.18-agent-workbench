# Integration Execution Plan — First Stockland Agent Slice

**Branch:** `work/agent-native-integration`

## 0. Verify the package
Recompute SHA-256 of the exact uploaded ZIP; compare to `config/source-package.json`; inspect ZIP structure, plugin entry point, source file map, REST routes and manifest; extract to a disposable Codespace folder. Stop on mismatch. Never overwrite source bytes.

## 1. Preserve platform
Add the gateway as a module loaded by the existing plugin bootstrap through a deterministic overlay script. Keep agent orchestration routes separate at `stockland-agent/v1`; business tools use fixed existing `stockland/v16` routes. Reuse WP session, REST nonce, `Stockland_Authority`, `Stockland_Roles`, scope and audit.

## 2. Provider/task shell
Implement provider interface and JSON registry; OpenAI Responses adapter; disabled/degraded status when not configured; authenticated chat/capability/status routes; bounded per-user conversation history; minimal panel loaded after `stockland-app` only on ERP page. Keep API keys server-side.

## 3. Initial capabilities
- Product search: `GET /stockland/v16/products`, current Product Master capability.
- Stock lookup: `GET /stockland/v16/stock`, existing assigned-location resolver.
- Daily POS import job status: `GET /stockland/v16/import/daily-sales/jobs`, existing daily-import role gate.
- Management dashboard: `GET /stockland/v16/reports/dashboard`, only for users who pass the existing management/cost-report permission.
- Prepare a structured non-posting workflow brief in the user's agent workspace.

Only show tools currently authorized. Recheck permission during every dispatch.

## 4. Material action contract
Model proposal → typed validation → source-linked preview → separate human confirmation → existing ERP route/domain service → current role/record/approval checks → idempotent result → audit receipt. No hidden execute tool. POS release/commit remains Branch Manager's explicit existing UI action.

## 5. Device capability slice
Add camera feature detection and keyboard-scanner fallback; server-owned barcode/QR generation from Product Master identity; lookup through existing ERP APIs; label preview/browser print. Add voice, offline queue, RFID and peripheral integrations only as separately reviewed/tested adapters.

## 6. Engineering tests
PHP 8.3/8.4 lint and static gates; JS syntax/browser smoke; JSON schema; installer SHA/ZIP; overlay idempotency; disposable WP + MariaDB and MySQL; role/scope negative tests; prompt injection; malformed tool schema; provider timeout/outage; duplicate/concurrency; POS preview-to-Branch-Manager-release; mobile camera fallback.

## 7. Review/handover
Commit bounded slices, run CI, get independent read-only security/QA review, open draft PR to this repository's main. Publish artifact only after automated package tests. Record exact commit, workflow, hash and unrun tests. The user opens the browser Codespace; ChatGPT cannot directly instantiate or operate the remote terminal from this chat.

## Four-hour priority
Aim for verified package, workbench standards, devcontainer, first safe gateway/tools, proposal path, overlay build, CI and baseline tests in the initial timebox. Full device certification, all provider swaps, all roles and production acceptance are not presumed complete.
