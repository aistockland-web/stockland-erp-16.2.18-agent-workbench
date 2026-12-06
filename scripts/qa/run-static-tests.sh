#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

echo "== PHP syntax =="
find integration scripts/build scripts/qa tests -name '*.php' -print0 | xargs -0 -n1 php -l

echo "== JavaScript syntax =="
node --check integration/stockland-agent-bridge/assets/agent-panel.js
node --check integration/stockland-agent-bridge/assets/admin-agent.js
node --check integration/stockland-agent-bridge/device-vendor-entry.js
node --check scripts/qa/browser/agent-assistant-e2e.js
if [[ -f build/stockland-device-kit.min.js ]]; then
  node --check build/stockland-device-kit.min.js
fi

echo "== Shell/Python syntax =="
bash -n scripts/qa/*.sh
bash -n scripts/codex/*.sh
python3 -m py_compile scripts/developer-agent/run_task.py
python3 -m py_compile scripts/build/build-integrated-agent-upgrade.py
python3 -m py_compile scripts/qa/test-integrated-agent-upgrade-contract.py
python3 -m py_compile scripts/qa/test-standalone-agent-mount.py
python3 -m py_compile scripts/qa/test-release-runtime-hardening.py
python3 -m py_compile scripts/qa/test-management-intelligence-presentation.py
python3 -m py_compile scripts/qa/test-first-party-php-worker.py
python3 -m py_compile scripts/qa/test-developer-agent-runner.py
python3 -m py_compile scripts/qa/test-provider-connection-contract.py
python3 -m py_compile tests/test_agent_provider_workbench.py

echo "== JSON syntax =="
python3 - <<'PY'
import json
import pathlib
for path in pathlib.Path("config").glob("*.json"):
    json.loads(path.read_text(encoding="utf-8"))
    print("PASS", path)
PY

python3 scripts/qa/test-first-party-php-worker.py

echo "== Native PHP server automation and agent/installer contracts =="
python3 scripts/qa/validate-agent-contracts.py
php scripts/qa/test-capability-registry-runtime.php
python3 scripts/qa/test-operational-agent-platform.py
python3 scripts/qa/test-integrated-agent-upgrade-contract.py
python3 scripts/qa/test-standalone-agent-mount.py
python3 scripts/qa/test-release-runtime-hardening.py
python3 scripts/qa/test-management-intelligence-presentation.py
python3 scripts/qa/test-developer-agent-runner.py
python3 scripts/qa/test-provider-connection-contract.py
python3 -m unittest discover -s tests -p 'test_*.py'
php scripts/qa/test-server-automation-runtime.php
php tests/test_agent_capability_guard_runtime.php
php tests/test_agent_provider_runtime.php

echo "STATIC SOURCE AND INTEGRATED UPGRADE CONTRACT TESTS PASS"
