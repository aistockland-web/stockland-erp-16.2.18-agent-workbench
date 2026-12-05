#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

compose() {
  docker compose --project-directory "$ROOT/.devcontainer" -f "$ROOT/.devcontainer/docker-compose.yml" "$@"
}
SOURCE_CONFIG="$ROOT/config/codespaces-source.json"
SOURCE_PATH="$(python3 -c "import json; print(json.load(open('$SOURCE_CONFIG', encoding='utf-8'))['installer_path'])")"
SOURCE_ZIP="$ROOT/$SOURCE_PATH"
WPCLI_ZIP="/workbench/$SOURCE_PATH"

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
test -s "$SOURCE_ZIP" || {
  echo "The active repository's immutable ERP installer is missing: $SOURCE_PATH" >&2
  exit 3
}

echo "=== Verify the in-repository immutable master installer, committed sidecar, ZIP integrity and per-file manifest ==="
python3 scripts/qa/verify-codespaces-installer.py "$SOURCE_ZIP"

echo "=== Prepare the Node 22 device asset build ==="
npm install --ignore-scripts --no-audit --no-fund
npm audit --audit-level=high
npm run build:devices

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

echo "=== Install the active repository immutable 16.2.18 master installer into the disposable site ==="
wpq plugin install "$WPCLI_ZIP" --force --activate
wpq eval-file /workbench/scripts/qa/complete-baseline-disposable.php
wpq eval-file /workbench/scripts/qa/verify-baseline-disposable.php

echo "=== Build the integrated Agent Workbench overlay from the same immutable 16.2.18 source ==="
BASE_INSTALLER_SHA="$(python3 -c "import json; print(json.load(open('$ROOT/config/source-package.json', encoding='utf-8'))['expected_sha256'])")"
BASE_SOURCE_COMMIT="$(git log -1 --format=%H -- "$SOURCE_PATH")"
python3 scripts/build/build-integrated-agent-upgrade.py \
  --installer "$SOURCE_ZIP" \
  --expected-sha256 "$BASE_INSTALLER_SHA" \
  --source-repository-commit "$BASE_SOURCE_COMMIT" \
  --source-repository-branch main \
  --output "$ROOT/build/integrated-output"

INTEGRATED_NAME="STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
INTEGRATED_ZIP="$ROOT/build/integrated-output/$INTEGRATED_NAME"
WPCLI_INTEGRATED_ZIP="/workbench/build/integrated-output/$INTEGRATED_NAME"
test -s "$INTEGRATED_ZIP" || {
  echo "Integrated Agent Workbench installer output was not created." >&2
  exit 6
}
INTEGRATED_SHA="$(sha256sum "$INTEGRATED_ZIP" | awk '{print $1}')"
EXPECTED_INTEGRATED_SHA="$(awk '{print $1}' "$INTEGRATED_ZIP.sha256")"
test "$INTEGRATED_SHA" = "$EXPECTED_INTEGRATED_SHA" || {
  echo "Integrated Agent Workbench installer SHA-256 sidecar does not match the built ZIP." >&2
  exit 7
}
unzip -tq "$INTEGRATED_ZIP" >/dev/null

echo "=== Apply the integrated Agent Workbench upgrade over the same stockland-erp-app plugin ==="
wpq plugin install "$WPCLI_INTEGRATED_ZIP" --force --activate
wpq eval-file /workbench/scripts/qa/verify-agent-plugin-install.php
wpq eval-file /workbench/scripts/qa/test-agent-role-e2e.php
wpq eval-file /workbench/scripts/qa/test-agent-registry-v2-integration.php
wpq eval-file /workbench/scripts/qa/test-server-automation-queue-integration.php
wpq eval-file /workbench/scripts/qa/test-agent-conversation-store-integration.php
wpq eval-file /workbench/scripts/qa/test-agent-memory-mcp-observability-integration.php
wpq eval-file /workbench/scripts/qa/test-agent-document-library-integration.php
wpq eval-file /workbench/scripts/qa/test-agent-provider-settings-integration.php

echo "=== Integrated Agent Workbench upgrade and agent integration suite completed ==="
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

python3 - <<'PY'
import json
from pathlib import Path

root = Path.cwd()
source = json.loads((root / "config/codespaces-source.json").read_text(encoding="utf-8"))
receipt = {
    "status": "PASS",
    "purpose": "disposable_codespaces_preview_only",
    "application_version": source["application_version"],
    "source_repository": source["source_repository"],
    "source_branch": source["source_branch"],
    "source_commit": source["source_commit"],
    "installer_path": source["installer_path"],
    "installer_file": source["installer_file"],
    "installer_sha256": source["sha256"],
    "database": "MariaDB 10.11 disposable Docker volume",
    "wordpress_preview_port": 8080,
    "production_data_accessed": False,
    "production_credentials_used": False,
    "integrated_agent_upgrade_built": True,
    "integrated_upgrade_artifact": "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip",
    "integrated_upgrade_sha256": __import__("hashlib").sha256((root / "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip").read_bytes()).hexdigest(),
    "integrated_upgrade_bytes": (root / "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip").stat().st_size,
    "integrated_upgrade_build_receipt": json.loads((root / "build/integrated-output/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE_RECEIPT.json").read_text(encoding="utf-8")),
    "integrated_upgrade_installed_and_agent_tests_passed": True,
}
out = root / "build/verification/codespaces-setup.json"
out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
print("PASS disposable Codespaces preview receipt created:", out.relative_to(root))
PY

echo "PASS Stockland ERP 16.2.18 disposable Codespaces preview is installed."
echo "Open the private forwarded port 8080 in the Codespaces Ports panel."
echo "The login is stored locally in build/verification/wp-qa-login.txt (mode 0600)."
echo "This workspace does not connect to, migrate or deploy to the live production installation."
