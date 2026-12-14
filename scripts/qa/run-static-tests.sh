#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

echo "== PHP syntax =="
find integration scripts/build scripts/qa tests -name '*.php' -print0 | xargs -0 -n1 php -l

echo "== JavaScript syntax: complete application, tooling, runtime and tests =="
find integration scripts runtime tests .devcontainer -type f -name '*.js' -not -path '*/node_modules/*' -print0 | xargs -0 -r -n1 node --check

echo "== Shell and Python syntax: complete engineering source tree =="
find scripts .devcontainer tests -type f -name '*.sh' -print0 | xargs -0 -r -n1 bash -n
find scripts .devcontainer tests -type f -name '*.py' -print0 | xargs -0 -r python3 -m py_compile

echo "== JSON syntax: application, toolchain, Dev Container and configuration manifests =="
python3 - <<'PY'
import json
from pathlib import Path
paths = [Path("package.json"), Path("package-lock.json"), Path(".devcontainer/devcontainer.json"), Path("runtime/core/package.json")]
paths.extend(Path("config").glob("*.json"))
for path in paths:
    if path.is_file():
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
python3 scripts/qa/test-codespaces-contract.py
python3 scripts/qa/test-codespaces-app-materialization.py
python3 -m unittest discover -s tests -p 'test_*.py'
php scripts/qa/test-server-automation-runtime.php
php tests/test_agent_capability_guard_runtime.php
php tests/test_agent_provider_runtime.php

echo "STATIC SOURCE AND INTEGRATED UPGRADE CONTRACT TESTS PASS"
