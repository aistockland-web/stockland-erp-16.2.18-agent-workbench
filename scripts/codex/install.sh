#!/usr/bin/env bash
set -euo pipefail

if command -v codex >/dev/null 2>&1; then
  codex --version
  exit 0
fi

# Install the official local Codex CLI. User authentication stays in the
# private Codex home directory and is never copied into the repository.
curl -fsSL https://chatgpt.com/codex/install.sh | sh

export PATH="$HOME/.local/bin:$HOME/bin:$PATH"
command -v codex >/dev/null 2>&1 || {
  echo "Codex installation completed but its executable is not on PATH." >&2
  exit 2
}
codex --version
