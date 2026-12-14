#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

# Interactive browser Codespaces always build from the current canonical main branch.
# Preserve any tracked or untracked user work rather than forcing a destructive checkout.
if [[ "${STOCKLAND_CODESPACES_CI:-0}" != "1" ]]; then
  if [[ -n "$(git status --porcelain --untracked-files=all)" ]]; then
    echo "The Codespaces worktree contains user changes; preserving them and stopping before branch switching." >&2
    exit 3
  fi
  CURRENT_BRANCH="$(git branch --show-current)"
  if [[ "$CURRENT_BRANCH" != "main" ]]; then
    if [[ -n "$(git status --porcelain --untracked-files=all)" ]]; then
      echo "The Codespaces checkout is not main and contains workspace changes; preserving them." >&2
      echo "Commit or safely move those changes before rerunning the bootstrap on main." >&2
      exit 3
    fi
    echo "Switching the clean Codespaces checkout from $CURRENT_BRANCH to origin/main."
    git fetch origin main --quiet
    if git show-ref --verify --quiet refs/heads/main; then
      git switch main
    else
      git switch --create main --track origin/main
    fi
  fi
  git fetch origin main --quiet
  git pull --ff-only origin main --quiet
fi

compose() {
  docker compose --project-directory "$ROOT/.devcontainer" -f "$ROOT/.devcontainer/docker-compose.yml" "$@"
}
SOURCE_PACKAGE_CONFIG="$ROOT/config/source-package.json"
REPOSITORY_SOURCE_INSTALLER="installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"
SOURCE_ZIP="$ROOT/$REPOSITORY_SOURCE_INSTALLER"
WPCLI_ZIP="/workbench/$REPOSITORY_SOURCE_INSTALLER"
OVERLAY_NAME="STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
OVERLAY_ZIP="$ROOT/build/integrated-output/$OVERLAY_NAME"
OVERLAY_CHECKSUM="$OVERLAY_ZIP.sha256"
OVERLAY_RECEIPT="$ROOT/build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json"
WPCLI_OVERLAY_ZIP="/workbench/build/integrated-output/$OVERLAY_NAME"

echo "=== Stockland ERP 16.2.18 Agent Workbench Codespaces setup ==="
test -f "$ROOT/.devcontainer/.env" || {
  echo "Local .devcontainer/.env is missing. Run .devcontainer/initialize-host.sh first." >&2
  exit 2
}
chmod 600 "$ROOT/.devcontainer/.env"

echo "=== Select the existing isolated Compose services ==="
if [[ "$(printenv STOCKLAND_CODESPACES_COMPOSE || true)" == "yes" ]]; then
  echo "Using the Dev Container-managed Compose stack; no duplicate project will be started."
else
  compose config --quiet
  compose up -d --build
  compose ps
fi

mkdir -p "$ROOT/build/verification"

echo "=== Verify the immutable in-repository ERP 16.2.18 installer ==="
(
  cd "$ROOT/$(dirname "$REPOSITORY_SOURCE_INSTALLER")"
  sha256sum -c "$(basename "$REPOSITORY_SOURCE_INSTALLER").sha256"
)
python3 scripts/qa/verify-codespaces-installer.py "$SOURCE_ZIP"

echo "=== Prepare the Node 22 device asset build ==="
npm install --ignore-scripts --no-audit --no-fund
npm audit --audit-level=high
npm run build:devices

echo "=== Build the exact integrated ERP 16.2.18 candidate from the immutable in-repository source ==="
python3 - "$SOURCE_PACKAGE_CONFIG" "$REPOSITORY_SOURCE_INSTALLER" <<'PY'
import json
import sys
from pathlib import Path
config_path, installer_path = map(Path, sys.argv[1:])
config = json.loads(config_path.read_text(encoding="utf-8"))
installer = installer_path.resolve()
expected = str(config["expected_sha256"]).lower()
if str(config.get("input_branch")) != "main":
    raise SystemExit("Integrated ERP source must be pinned to the repository main branch.")
if str(config.get("repository_path")) != "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip":
    raise SystemExit("Integrated ERP source package path differs from the immutable repository input.")
if not installer.is_file():
    raise SystemExit(f"Immutable in-repository installer is missing: {installer}")
if installer.stat().st_size != int(config["recorded_size_bytes"]):
    raise SystemExit("In-repository immutable installer byte size differs from source-package.json.")
import hashlib
digest = hashlib.sha256(installer.read_bytes()).hexdigest()
if digest != expected:
    raise SystemExit(f"In-repository immutable installer SHA mismatch: {digest}")
print(f"PASS builder input: {installer.name} sha256={digest} bytes={installer.stat().st_size}")
PY
BASE_INSTALLER_SHA="$(python3 -c 'import json; print(json.load(open("config/source-package.json", encoding="utf-8"))["expected_sha256"])')"
BASE_SOURCE_BRANCH="main"
BASE_SOURCE_COMMIT="$(git log -1 --format=%H -- installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip)"
[[ "$BASE_SOURCE_COMMIT" =~ ^[a-f0-9]{40}$ ]]
python3 scripts/build/build-integrated-agent-upgrade.py \
  --installer "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip" \
  --expected-sha256 "$BASE_INSTALLER_SHA" \
  --source-build-id "repository-installer-$BASE_INSTALLER_SHA" \
  --source-repository-commit "$BASE_SOURCE_COMMIT" \
  --source-repository-branch "$BASE_SOURCE_BRANCH" \
  --output "build/integrated-output"

echo "=== Verify builder exact-anchor and packaged MCP protocol receipts before preview installation ==="
python3 - "$OVERLAY_RECEIPT" "$OVERLAY_ZIP" <<'PY'
import hashlib
import json
import sys
from pathlib import Path
receipt_path, package_path = map(Path, sys.argv[1:])
if not receipt_path.is_file() or not package_path.is_file():
    raise SystemExit("Fresh integrated Agent Workbench builder output or receipt is missing.")
receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
anchor = receipt.get("exact_anchor_build_validation", {})
mcp = receipt.get("mcp_protocol_validation", {})
if anchor.get("status") != "PASS":
    raise SystemExit(f"Exact-anchor build validation did not pass: {anchor!r}")
if mcp.get("status") != "PASS" or mcp.get("protocol_version") != "2026-07-28":
    raise SystemExit(f"Packaged MCP 2026-07-28 validation did not pass: {mcp!r}")
sidecar = Path(str(package_path) + ".sha256")
if not sidecar.is_file():
    raise SystemExit("Fresh integrated candidate SHA-256 sidecar is missing.")
expected = sidecar.read_text(encoding="utf-8").strip().split()[0].lower()
actual = hashlib.sha256(package_path.read_bytes()).hexdigest()
if actual != expected:
    raise SystemExit("Fresh integrated candidate differs from its builder SHA-256 sidecar.")
print(f"PASS fresh integrated build: sha256={actual} bytes={package_path.stat().st_size}")
print(f"PASS exact-anchor build validation: {anchor.get('checks_passed')} checks")
print(f"PASS packaged MCP protocol: {mcp.get('protocol_version')} / A0 authorization")
PY

echo "=== Materialize one clean app folder from the verified integrated build ==="
if [[ "${STOCKLAND_CODESPACES_CI:-0}" == "1" ]]; then
  python3 scripts/qa/materialize-codespaces-app.py
else
  python3 scripts/qa/materialize-codespaces-app.py --require-main
fi

echo "=== Run the isolated offline agent sandbox before ERP preview installation ==="
bash scripts/qa/run-codespaces-sandbox-smoke.sh

echo "=== Run workbench source, agent and security contracts ==="
bash scripts/qa/run-static-tests.sh
npm test --prefix runtime/core

echo "=== Install optional local Codex CLI ==="
if [[ "$(printenv STOCKLAND_CODESPACES_CI || true)" == "1" ]]; then
  echo "Codex CLI installation is skipped on the disposable CI runner; Codespaces can install it locally."
elif bash scripts/codex/install.sh; then
  echo "PASS Codex CLI is installed. User sign-in remains an explicit local account action."
else
  echo "Codex CLI installation was not completed; the PHP/Node/WordPress QA environment remains usable."
fi

wpcli_container() {
  docker ps --filter "label=com.docker.compose.service=wpcli" --filter "label=com.stockland.agent-workbench=16.2.18-codespaces-qa" --format '{{.ID}}' | head -n 1
}

echo "=== Wait for the disposable WordPress volume ==="
ready=false
for attempt in $(seq 1 90); do
  WPCLI_CONTAINER="$(wpcli_container)"
  if [[ -n "$WPCLI_CONTAINER" ]] && docker exec "$WPCLI_CONTAINER" sh -lc 'test -f /var/www/html/wp-config.php && test -f /var/www/html/wp-load.php' >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 2
done
if [[ "$ready" != "true" ]]; then
  echo "WordPress files/configuration did not become ready in the isolated Compose volume." >&2
  exit 5
fi

wpq() {
  local container
  container="$(wpcli_container)"
  if [[ -z "$container" ]]; then
    echo "The isolated wpcli Compose service container is not running." >&2
    return 2
  fi
  docker exec -i "$container" wp --path=/var/www/html "$@"
}

SITE_URL="http://localhost:8080"
CODESPACE_NAME="$(printenv CODESPACE_NAME || true)"
CODESPACES_DOMAIN="$(printenv GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN || true)"
if [[ -n "$CODESPACE_NAME" && -n "$CODESPACES_DOMAIN" ]]; then
  SITE_URL="https://$CODESPACE_NAME-8080.$CODESPACES_DOMAIN"
fi

echo "=== Initialize the disposable WordPress QA site ==="
if ! wpq core is-installed --skip-plugins --skip-themes >/dev/null 2>&1; then
  wpq core install \
    --url="$SITE_URL" \
    --title="Stockland ERP 16.2.18 Agent Workbench QA" \
    --admin_user="$STOCKLAND_QA_WP_ADMIN_USER" \
    --admin_password="$STOCKLAND_QA_WP_ADMIN_PASSWORD" \
    --admin_email="qa@stockland.example.test" \
    --skip-email
else
  wpq option update home "$SITE_URL"
  wpq option update siteurl "$SITE_URL"
fi

echo "=== Install the exact canonical 16.2.18 master installer into the disposable site ==="
wpq plugin install "$WPCLI_ZIP" --force --activate
wpq eval-file /workbench/scripts/qa/complete-baseline-disposable.php
wpq eval-file /workbench/scripts/qa/verify-baseline-disposable.php

echo "=== Verify and install the freshly built Stockland ERP 16.2.18 Agent Workbench candidate ==="
test -s "$OVERLAY_ZIP" || {
  echo "Fresh integrated Agent Workbench candidate is missing: $OVERLAY_ZIP" >&2
  exit 6
}
test -s "$OVERLAY_CHECKSUM" || {
  echo "Fresh integrated Agent Workbench SHA-256 sidecar is missing: $OVERLAY_CHECKSUM" >&2
  exit 6
}
test -s "$OVERLAY_RECEIPT" || {
  echo "Fresh integrated Agent Workbench builder receipt is missing: $OVERLAY_RECEIPT" >&2
  exit 6
}
(
  cd "$(dirname "$OVERLAY_ZIP")"
  sha256sum -c "$OVERLAY_NAME.sha256"
  unzip -tq "$OVERLAY_NAME"
)
OVERLAY_SHA256="$(sha256sum "$OVERLAY_ZIP" | awk '{print $1}')"
wpq plugin install "$WPCLI_OVERLAY_ZIP" --force --activate
wpq eval-file /workbench/scripts/qa/verify-agent-plugin-install.php
wpq option update permalink_structure '/%postname%/'
wpq rewrite flush

PAGE_ID="$(wpq post list --post_type=page --name=stockland-erp --field=ID --format=ids)"
if [[ -z "$PAGE_ID" ]]; then
  PAGE_ID="$(wpq post create \
    --post_type=page \
    --post_name=stockland-erp \
    --post_title="Stockland ERP" \
    --post_status=publish \
    --post_content='[stockland_app]' \
    --porcelain)"
fi
wpq option update stockland_app_page_id "$PAGE_ID"

cat > "$ROOT/build/verification/wp-qa-login.txt" <<EOF
Disposable Stockland ERP 16.2.18 QA login
URL: $SITE_URL
Username: $STOCKLAND_QA_WP_ADMIN_USER
Password: $STOCKLAND_QA_WP_ADMIN_PASSWORD

This credential belongs only to this isolated Codespaces QA WordPress volume.
It is not a Stockland production account or credential.
EOF
chmod 600 "$ROOT/build/verification/wp-qa-login.txt"

OVERLAY_SHA256="$OVERLAY_SHA256" python3 - <<'PY'
import json
import os
from pathlib import Path

root = Path.cwd()
source = json.loads((root / "config/source-package.json").read_text(encoding="utf-8"))
source_path = root / source["repository_path"]
source_commit = __import__("subprocess").check_output(
    ["git", "log", "-1", "--format=%H", "--", source["repository_path"]],
    text=True,
).strip()
with __import__("zipfile").ZipFile(source_path) as archive:
    manifest = json.loads(archive.read("stockland-erp-app/RELEASE_MANIFEST.json"))
receipt = {
    "status": "PASS",
    "purpose": "disposable_codespaces_preview_only",
    "application_version": source["target_plugin_version"],
    "source_repository": source["input_repository"],
    "source_branch": source["input_branch"],
    "source_commit": source_commit,
    "embedded_canonical_source_commit": manifest.get("source_lineage", {}).get("canonical_source_commit"),
    "installer_file": source_path.name,
    "installer_repository_path": source["repository_path"],
    "installer_sha256": source["expected_sha256"],
    "installer_size_bytes": source["recorded_size_bytes"],
    "database": "MariaDB 10.11 disposable Docker volume",
    "wordpress_preview_port": 8080,
    "production_data_accessed": False,
    "production_credentials_used": False,
    "integrated_agent_upgrade_built": True,
    "integrated_agent_upgrade_installed": True,
    "integrated_agent_upgrade_file": "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip",
    "integrated_agent_upgrade_sha256": os.environ["OVERLAY_SHA256"],
    "integrated_agent_exact_anchor_validation": json.loads((root / "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json").read_text(encoding="utf-8"))["exact_anchor_build_validation"]["status"],
    "integrated_agent_mcp_protocol_validation": json.loads((root / "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json").read_text(encoding="utf-8"))["mcp_protocol_validation"]["status"],
    "integrated_agent_build_receipt_sha256": __import__("hashlib").sha256((root / "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json").read_bytes()).hexdigest(),
    "integrated_agent_install_smoke_test": "PASS",
}
out = root / "build/verification/codespaces-setup.json"
out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
print("PASS disposable Codespaces preview receipt created:", out.relative_to(root))
PY

echo "PASS Stockland ERP 16.2.18 disposable Codespaces preview is installed."
echo "The private Stockland ERP browser preview opens automatically when the Codespace services are ready."
echo "Disposable QA credentials are saved in the Codespaces workspace file build/verification/wp-qa-login.txt (mode 0600)."
echo "This workspace does not connect to, migrate or deploy to the live production installation."
