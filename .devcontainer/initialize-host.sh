#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="$ROOT/.devcontainer/.env"
mkdir -p "$(dirname "$ENV_FILE")"
umask 077

python3 - "$ENV_FILE" <<'PY'
import os
import secrets
import sys
from pathlib import Path

path = Path(sys.argv[1])
required = {
    "STOCKLAND_QA_DB_PASSWORD": lambda: secrets.token_urlsafe(36),
    "STOCKLAND_QA_DB_ROOT_PASSWORD": lambda: secrets.token_urlsafe(36),
    "STOCKLAND_QA_WP_ADMIN_PASSWORD": lambda: secrets.token_urlsafe(36),
    "STOCKLAND_QA_WP_ADMIN_USER": lambda: "stockland_owner",
    "STOCKLAND_QA_AGENT_BRIDGE_SECRET": lambda: secrets.token_urlsafe(48),
    "STOCKLAND_QA_AGENT_DOCUMENT_KEY": lambda: secrets.token_hex(32),
}
existing = {}
lines = []
if path.exists():
    for line in path.read_text(encoding="utf-8").splitlines():
        lines.append(line)
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            existing[key.strip()] = value.strip()

added = []
for key, factory in required.items():
    if not existing.get(key):
        value = factory()
        lines.append(f"{key}={value}")
        added.append(key)

if added or not path.exists():
    content = "\n".join(lines).strip() + "\n"
    temp = path.with_name(".env.tmp")
    temp.write_text(content, encoding="utf-8")
    os.chmod(temp, 0o600)
    temp.replace(path)

os.chmod(path, 0o600)
missing = [key for key in required if not any(
    line.startswith(key + "=") and line.split("=", 1)[1].strip()
    for line in path.read_text(encoding="utf-8").splitlines()
)]
if missing:
    raise SystemExit("Unable to initialize all local Codespaces credentials.")
print("PASS local disposable Codespaces credentials are present and permission-restricted.")
print("Credential values are not printed and remain in the ignored .devcontainer/.env file.")
PY
