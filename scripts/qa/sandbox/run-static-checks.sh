#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT"

# The offline tmpfs snapshot has no Git metadata or credentials. Create local-only
# metadata because existing QA helpers deliberately require a Git repository root.
git init --quiet --initial-branch=main
git config user.name "Stockland Disposable Sandbox"
git config user.email "sandbox@stockland.example.test"
git add -A
git commit --quiet -m "Disposable Stockland source snapshot"

echo "== Rebuild device assets inside offline sandbox =="
npm run build:devices
echo "== Recursive syntax, source contracts and worker tests inside offline sandbox =="
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core
echo "SANDBOX SOURCE, SYNTAX, BUILDER CONTRACT AND WORKER TESTS PASS"
