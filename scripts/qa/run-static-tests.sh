#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
echo "== PHP syntax =="
find integration scripts/build -name '*.php' -print0 | xargs -0 -n1 php -l
echo "== JavaScript syntax =="
node --check integration/stockland-agent-bridge/assets/agent-panel.js
node --check integration/stockland-agent-bridge/device-vendor-entry.js
node --check build/stockland-device-kit.min.js
bash -n scripts/qa/*.sh
echo "== JSON syntax =="
python3 - <<'PY'
import json, pathlib
for p in pathlib.Path("config").glob("*.json"):
    json.loads(p.read_text())
    print("PASS", p)
PY
echo "== Agent contracts =="
python3 scripts/qa/validate-agent-contracts.py
echo "== Build package =="
test -f build/output/STOCKLAND_ERP_16.2.18_AGENT_WORKBENCH.zip
unzip -tq build/output/STOCKLAND_ERP_16.2.18_AGENT_WORKBENCH.zip
echo "STATIC AND CONTRACT TESTS PASS"
