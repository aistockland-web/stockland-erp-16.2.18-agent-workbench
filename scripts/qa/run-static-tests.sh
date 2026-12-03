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
if [[ -f build/stockland-device-kit.min.js ]]; then
  node --check build/stockland-device-kit.min.js
fi

echo "== Shell/Python syntax =="
bash -n scripts/qa/*.sh
bash -n scripts/codex/*.sh
python3 -m py_compile scripts/developer-agent/run_task.py
python3 -m py_compile scripts/build/build-integrated-agent-upgrade.py
python3 -m py_compile scripts/build/verify-pinned-source.py
python3 -m py_compile scripts/qa/test-pinned-source-package.py
python3 scripts/qa/test-pinned-source-package.py
python3 -m py_compile scripts/qa/test-wholesale-precision-contract.py
python3 scripts/qa/test-wholesale-precision-contract.py
python3 -m py_compile scripts/qa/test-integrated-agent-upgrade-contract.py
python3 -m py_compile scripts/qa/test-management-intelligence-presentation.py
python3 -m py_compile scripts/build/white_label_overlay.py
python3 -m py_compile scripts/qa/test-white-label-overlay.py
python3 -m py_compile scripts/qa/test-first-party-php-worker.py

echo "== JSON syntax =="
python3 - <<'PY'
import json
import pathlib
for path in pathlib.Path("config").glob("*.json"):
    json.loads(path.read_text(encoding="utf-8"))
    print("PASS", path)
PY

echo "== Installation-local branding and white-label source contract =="
python3 scripts/qa/test-white-label-overlay.py
python3 scripts/qa/test-first-party-php-worker.py

echo "== Native PHP server automation and agent/installer contracts =="
python3 scripts/qa/validate-agent-contracts.py
php scripts/qa/test-capability-registry-runtime.php
python3 scripts/qa/test-operational-agent-platform.py
python3 scripts/qa/test-integrated-agent-upgrade-contract.py
python3 scripts/qa/test-management-intelligence-presentation.py
python3 scripts/qa/test-developer-agent-runner.py
php scripts/qa/test-server-automation-runtime.php

echo "STATIC SOURCE AND INTEGRATED UPGRADE CONTRACT TESTS PASS"
