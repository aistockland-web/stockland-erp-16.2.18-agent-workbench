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

echo "== Restore executable mode for the locked esbuild package in the disposable tmpfs snapshot =="
if [[ -d node_modules/@esbuild ]]; then
  find node_modules/@esbuild -type f -path "*/bin/esbuild" -exec chmod 755 {} +
fi
if [[ -f node_modules/@esbuild/linux-x64/bin/esbuild ]]; then
  test -x node_modules/@esbuild/linux-x64/bin/esbuild
else
  echo "The locked Linux esbuild binary is missing from the source snapshot." >&2
  exit 1
fi

echo "== Rebuild device assets inside offline sandbox =="
npm run build:devices
echo "== Recursive syntax, source contracts and worker tests inside offline sandbox =="
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core
echo "SANDBOX SOURCE, SYNTAX, BUILDER CONTRACT AND WORKER TESTS PASS"
