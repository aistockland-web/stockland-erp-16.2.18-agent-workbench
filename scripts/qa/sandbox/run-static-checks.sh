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

echo "== Restore and verify the locked esbuild executable in the offline tmpfs snapshot =="
python3 - <<'PY'
from pathlib import Path
import os
import stat

root = Path("node_modules/@esbuild")
if not root.is_dir():
    raise SystemExit("The locked @esbuild package directory is missing from the offline source snapshot.")

binaries = sorted(root.glob("*/bin/esbuild"))
if not binaries:
    packages = sorted(path.name for path in root.iterdir() if path.is_dir())
    raise SystemExit(f"No platform esbuild executable was found. Present @esbuild packages: {packages!r}")

for binary in binaries:
    before = stat.S_IMODE(binary.stat().st_mode)
    os.chmod(binary, before | 0o111)
    after = stat.S_IMODE(binary.stat().st_mode)
    if not os.access(binary, os.X_OK):
        raise SystemExit(f"Could not restore execute permission for {binary}: mode {after:o}")
    print(f"PASS esbuild executable: {binary} mode {before:o} -> {after:o}")

linux_binary = root / "linux-x64/bin/esbuild"
if not linux_binary.is_file() or not os.access(linux_binary, os.X_OK):
    raise SystemExit("The locked Linux x64 esbuild executable is missing or non-executable.")
PY

echo "== Rebuild device assets inside offline sandbox =="
npm run build:devices
echo "== Recursive syntax, source contracts and worker tests inside offline sandbox =="
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core
echo "SANDBOX SOURCE, SYNTAX, BUILDER CONTRACT AND WORKER TESTS PASS"
