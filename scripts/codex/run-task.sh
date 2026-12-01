#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

if [[ $# -lt 1 ]]; then
  echo "Usage: scripts/codex/run-task.sh 'Describe the Stockland engineering task'" >&2
  exit 2
fi

TASK="$*"
BRANCH="$(git branch --show-current)"
EXPECTED_BASE="upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30"

case "$BRANCH" in
  "$EXPECTED_BASE"|main)
    echo "Run Codex on an isolated task branch, never on main or the immutable integration base." >&2
    exit 3
    ;;
esac

if [[ -n "$(git status --porcelain)" ]]; then
  echo "Working tree must be clean before Codex starts. Commit or stash existing changes first." >&2
  git status --short
  exit 4
fi

if ! command -v codex >/dev/null 2>&1; then
  echo "Codex CLI is missing. Run scripts/codex/install.sh first." >&2
  exit 5
fi

if ! codex login status >/dev/null 2>&1; then
  echo "Sign in to Codex with your ChatGPT account first: codex login (or codex login --device-auth)." >&2
  exit 6
fi

SOURCE_PATH="$(python3 - <<'PY'
import json
from pathlib import Path
config=json.loads(Path("config/source-package.json").read_text(encoding="utf-8"))
print(config["repository_path"])
PY
)"
EXPECTED_HASH="$(python3 - <<'PY'
import json
from pathlib import Path
print(json.loads(Path("config/source-package.json").read_text(encoding="utf-8"))["expected_sha256"])
PY
)"
test -f "$SOURCE_PATH" || { echo "Pinned 16.2.18 source installer is missing: $SOURCE_PATH" >&2; exit 7; }
ACTUAL_HASH="$(sha256sum "$SOURCE_PATH" | awk '{print $1}')"
[[ "$ACTUAL_HASH" == "$EXPECTED_HASH" ]] || {
  echo "Pinned source installer SHA-256 mismatch. Refusing to start the Developer Agent." >&2
  exit 8
}
unzip -tq "$SOURCE_PATH"

mkdir -p build/codex
RUN_ID="$(date -u +%Y%m%dT%H%M%SZ)"
LAST_MESSAGE="build/codex/${RUN_ID}-last-message.md"
JSONL_LOG="build/codex/${RUN_ID}-events.jsonl"
TASK_FILE="build/codex/${RUN_ID}-task.md"

cat > "$TASK_FILE" <<TASK_EOF
# Stockland ERP 16.2.18 engineering task

Task:
$TASK

Mandatory source:
- Exact existing Stockland 16.2.18 plugin and in-repo installer.
- The pinned installer hash was independently verified by run-task.sh.
- Do not substitute another repository/version or alter the pinned source ZIP.

Execution:
- Use configured project agents in .codex/config.toml to divide architecture, PHP/domain, integration, frontend/device, security and QA work.
- Inspect actual route/domain code before changing anything.
- Implement complete executable changes, not a visual mockup or placeholder.
- Preserve role, company and branch scope from Stockland_Authority.
- Preserve the assigned Branch Manager as the final and sole Daily POS release approver.
- Keep Product Master import, Receiving/New Arrival and Daily POS imports separate.
- Keep all business mutations inside existing ERP domain services and their transactions.
- Add positive, negative, cross-role, cross-location, duplicate, concurrency and provider-outage tests.
- Run the full static and integrated-upgrade checks. Repair failures and rerun.
- Do not fabricate provider credentials or claim real provider/device acceptance without a configured endpoint and actual test evidence.
- Do not deploy, install to production or change the immutable 16.2.18 source.
TASK_EOF

echo "Codex local account session:"
codex login status
echo
echo "Starting local Codex on isolated branch: $BRANCH"
echo "Project instructions: AGENTS.md"
echo "Specialist team: .codex/agents/*.toml"
echo "Task file: $TASK_FILE"

# ChatGPT-account Codex CLI authentication is used. No API key or OAuth token
# is passed through this script or stored in this repository.
codex exec \
  --sandbox workspace-write \
  --ask-for-approval on-request \
  --json \
  --output-last-message "$LAST_MESSAGE" \
  "$(<"$TASK_FILE")" | tee "$JSONL_LOG"

echo
echo "Codex turn complete. Review the source diff and tests before committing:"
git status --short
git diff --check
