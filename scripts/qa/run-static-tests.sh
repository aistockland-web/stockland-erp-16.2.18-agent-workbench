#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
echo "== PHP syntax =="
find integration scripts/build -name '*.php' -print0 | xargs -0 -n1 php -l
echo "== JavaScript syntax =="
node --check integration/stockland-agent-bridge/assets/agent-panel.js
node --check integration/stockland-agent-bridge/assets/admin-agent.js
node --check integration/stockland-agent-bridge/assets/admin-agent.js
node --check integration/stockland-agent-bridge/device-vendor-entry.js
node --check build/stockland-device-kit.min.js
bash -n scripts/qa/*.sh
python3 -m py_compile scripts/developer-agent/run_task.py
echo "== JSON syntax =="
python3 - <<'PY'
import json, pathlib
for p in pathlib.Path("config").glob("*.json"):
    json.loads(p.read_text())
    print("PASS", p)
PY
echo "== Agent contracts =="
python3 scripts/qa/validate-agent-contracts.py
python3 scripts/qa/test-operational-agent-platform.py
echo "== Build package =="
test -f build/output/STOCKLAND_ERP_16.2.18_AGENT_WORKBENCH.zip
unzip -tq build/output/STOCKLAND_ERP_16.2.18_AGENT_WORKBENCH.zip
test -f build/output/stockland-erp-agent/includes/class-stockland-developer-agent-admin.php
test -f build/output/stockland-erp-agent/assets/admin-agent.js
test -f build/output/stockland-erp-agent/assets/admin-agent.css
grep -q "stockland_erp_frontend_footer" build/output/stockland-erp-agent/includes/class-stockland-frontend.php
test -f build/output/stockland-erp-agent/assets/admin-agent.js
test -f build/output/stockland-erp-agent/includes/operational-agent.schema.json
grep -q "class-stockland-developer-agent-admin.php" build/output/stockland-erp-agent/stockland-inventory.php
echo "STATIC AND CONTRACT TESTS PASS"
