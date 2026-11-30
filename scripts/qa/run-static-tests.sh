#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

echo "== PHP syntax =="
find integration scripts/build scripts/qa -name '*.php' -print0 | xargs -0 -n1 php -l

echo "== JavaScript syntax =="
node --check integration/stockland-agent-bridge/assets/agent-panel.js
node --check integration/stockland-agent-bridge/assets/admin-agent.js
node --check integration/stockland-agent-bridge/device-vendor-entry.js
node --check runtime/cloudflare/stockland-agent-runtime/src/index.js
node --check runtime/cloudflare/stockland-agent-runtime/src/security.js
node --check runtime/cloudflare/stockland-agent-runtime/src/retention.js
node --check runtime/cloudflare/stockland-agent-runtime/src/workflow.js
if [[ -f build/stockland-device-kit.min.js ]]; then
  node --check build/stockland-device-kit.min.js
fi

echo "== Shell/Python syntax =="
bash -n scripts/qa/*.sh
python3 -m py_compile scripts/developer-agent/run_task.py
python3 -m py_compile scripts/build/build-integrated-agent-upgrade.py
python3 -m py_compile scripts/qa/test-integrated-agent-upgrade-contract.py

echo "== JSON syntax =="
python3 - <<'PY'
import json
import pathlib
for path in pathlib.Path("config").glob("*.json"):
    json.loads(path.read_text(encoding="utf-8"))
    print("PASS", path)
PY

echo "== Agent and installer contracts =="
python3 scripts/qa/validate-agent-contracts.py
python3 scripts/qa/test-operational-agent-platform.py
python3 scripts/qa/test-integrated-agent-upgrade-contract.py
node --test runtime/cloudflare/stockland-agent-runtime/test/*.test.js

echo "STATIC SOURCE AND INTEGRATED UPGRADE CONTRACT TESTS PASS"
