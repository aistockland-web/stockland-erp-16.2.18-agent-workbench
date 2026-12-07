#!/usr/bin/env bash
set -euo pipefail

ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

compose() {
  docker compose --project-directory "$ROOT/.devcontainer" -f "$ROOT/.devcontainer/docker-compose.yml" "$@"
}
SOURCE_CONFIG="$ROOT/config/codespaces-source.json"
SOURCE_NAME="$(python3 -c "import json; print(json.load(open('$SOURCE_CONFIG', encoding='utf-8'))['installer_file'])")"
SOURCE_URL="$(python3 -c "import json; print(json.load(open('$SOURCE_CONFIG', encoding='utf-8'))['download_url'])")"
SOURCE_ZIP="$ROOT/build/source/$SOURCE_NAME"
WPCLI_ZIP="/workbench/build/source/$SOURCE_NAME"
OVERLAY_NAME="STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
OVERLAY_ZIP="$ROOT/dist/$OVERLAY_NAME"
OVERLAY_CHECKSUM="$ROOT/dist/$OVERLAY_NAME.sha256"
WPCLI_OVERLAY_ZIP="/workbench/dist/$OVERLAY_NAME"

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

mkdir -p "$ROOT/build/source" "$ROOT/build/verification"
if [[ ! -s "$SOURCE_ZIP" ]]; then
  echo "Downloading the exact canonical Stockland ERP 16.2.18 release installer."
  curl --fail --silent --show-error --location --retry 3 "$SOURCE_URL" --output "$SOURCE_ZIP.tmp"
  mv "$SOURCE_ZIP.tmp" "$SOURCE_ZIP"
fi

echo "=== Verify canonical master installer hash, ZIP integrity and per-file manifest ==="
python3 scripts/qa/verify-codespaces-installer.py "$SOURCE_ZIP"

echo "=== Prepare the Node 22 device asset build ==="
test -s "$ROOT/package-lock.json"
npm ci --ignore-scripts --no-audit --no-fund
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

echo "=== Install the exact canonical 16.2.18 master installer into the disposable site ==="
wpq plugin install "$WPCLI_ZIP" --force --activate
wpq eval-file /workbench/scripts/qa/complete-baseline-disposable.php
wpq eval-file /workbench/scripts/qa/verify-baseline-disposable.php

echo "=== Verify and install the integrated Stockland ERP 16.2.18 Agent Workbench upgrade ==="
test -s "$OVERLAY_ZIP" || {
  echo "The committed integrated Agent Workbench installer is missing: $OVERLAY_ZIP" >&2
  exit 6
}
test -s "$OVERLAY_CHECKSUM" || {
  echo "The integrated Agent Workbench checksum file is missing: $OVERLAY_CHECKSUM" >&2
  exit 6
}
(
  cd "$ROOT/dist"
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
import hashlib
import json
import os
from pathlib import Path

root = Path.cwd()
source = json.loads((root / "config/codespaces-source.json").read_text(encoding="utf-8"))
overlay_receipt_path = root / "dist/STOCKLAND_ERP_16.2.18_RELEASE_TEST_RECEIPT.json"
if not overlay_receipt_path.is_file():
    raise SystemExit("FAIL: published integrated release receipt is missing")
overlay_receipt_bytes = overlay_receipt_path.read_bytes()
overlay_receipt = json.loads(overlay_receipt_bytes)
if overlay_receipt.get("distribution_sha256") != os.environ["OVERLAY_SHA256"]:
    raise SystemExit("FAIL: published integrated installer SHA does not match its release receipt")
if not overlay_receipt.get("workbench_tested_commit") or not overlay_receipt.get("ci_run_url"):
    raise SystemExit("FAIL: published release receipt does not identify the tested commit and CI run")
receipt = {
    "status": "PASS",
    "purpose": "disposable_codespaces_preview_only",
    "application_version": source["application_version"],
    "source_repository": source["source_repository"],
    "source_commit": source["source_commit"],
    "release_tag": source["release_tag"],
    "installer_file": source["installer_file"],
    "installer_sha256": source["sha256"],
    "master_installer_sha256": source["sha256"],
    "integrated_agent_upgrade_tested_commit": overlay_receipt["workbench_tested_commit"],
    "integrated_agent_upgrade_build_run_id": overlay_receipt["ci_run_id"],
    "integrated_agent_upgrade_build_run_url": overlay_receipt["ci_run_url"],
    "integrated_agent_upgrade_release_receipt_sha256": hashlib.sha256(overlay_receipt_bytes).hexdigest(),
    "database": "MariaDB 10.11 disposable Docker volume",
    "wordpress_preview_port": 8080,
    "production_data_accessed": False,
    "production_credentials_used": False,
    "integrated_agent_upgrade_built": False,
    "integrated_agent_upgrade_installed": True,
    "integrated_agent_upgrade_file": "STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip",
    "integrated_agent_upgrade_sha256": os.environ["OVERLAY_SHA256"],
    "integrated_agent_install_smoke_test": "PASS",
}
out = root / "build/verification/codespaces-setup.json"
out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
print("PASS disposable Codespaces preview receipt created:", out.relative_to(root))
PY

echo "PASS Stockland ERP 16.2.18 disposable Codespaces preview is installed."
echo "Open the private forwarded port 8080 in the Codespaces Ports panel."
echo "The login is stored locally in build/verification/wp-qa-login.txt (mode 0600)."
echo "This workspace does not connect to, migrate or deploy to the live production installation."
