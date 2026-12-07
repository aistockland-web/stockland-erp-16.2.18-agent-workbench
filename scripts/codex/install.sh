#!/usr/bin/env bash
set -euo pipefail

if command -v codex >/dev/null 2>&1; then
  codex --version
  exit 0
fi

# Install the official local Codex CLI. Pin the installer source to the
# immutable upstream commit for rust-v0.174.0; its release-asset verifier checks
# downloaded binary digests. User authentication stays in the private Codex home.
CODEX_INSTALLER_COMMIT="2d42293d1d32079068f1e4ed8aa70fdbf146ec01"
CODEX_INSTALLER_URL="https://raw.githubusercontent.com/openai/codex/${CODEX_INSTALLER_COMMIT}/scripts/install/install.sh"
CODEX_INSTALLER_FILE="$(mktemp)"
trap 'rm -f "$CODEX_INSTALLER_FILE"' EXIT
curl --fail --silent --show-error --location "$CODEX_INSTALLER_URL" --output "$CODEX_INSTALLER_FILE"
sh "$CODEX_INSTALLER_FILE"

export PATH="$HOME/.local/bin:$HOME/bin:$PATH"
command -v codex >/dev/null 2>&1 || {
  echo "Codex installation completed but its executable is not on PATH." >&2
  exit 2
}
codex --version
