#!/usr/bin/env bash
set -euo pipefail

: "${BASELINE_ERP_INSTALLER_ZIP:?Set BASELINE_ERP_INSTALLER_ZIP to the exact immutable 16.2.18 source installer ZIP}"
: "${INTEGRATED_UPGRADE_ZIP:?Set INTEGRATED_UPGRADE_ZIP to the built integrated upgrade ZIP}"
: "${WP_DB_NAME:?Set WP_DB_NAME}"
: "${WP_DB_USER:?Set WP_DB_USER}"
: "${WP_DB_PASSWORD:?Set WP_DB_PASSWORD}"
: "${WP_DB_HOST:?Set WP_DB_HOST}"

if [[ ! -f "$BASELINE_ERP_INSTALLER_ZIP" ]]; then
  echo "Immutable baseline installer ZIP not found: $BASELINE_ERP_INSTALLER_ZIP" >&2
  exit 2
fi
if [[ ! -f "$INTEGRATED_UPGRADE_ZIP" ]]; then
  echo "Integrated upgrade ZIP not found: $INTEGRATED_UPGRADE_ZIP" >&2
  exit 2
fi

if ! command -v wp >/dev/null 2>&1; then
  WP_CLI_PHAR="$RUNNER_TEMP/wp-cli.phar"
  curl --fail --silent --show-error --location \
    https://raw.githubusercontent.com/wp-cli/builds/gh-pages/phar/wp-cli.phar \
    --output "$WP_CLI_PHAR"
  chmod +x "$WP_CLI_PHAR"
  sudo mv "$WP_CLI_PHAR" /usr/local/bin/wp
fi

DB_SUFFIX="$(printf "%s" "$WP_DB_HOST-$WP_DB_NAME" | tr -c "A-Za-z0-9" "-")"
WP_PATH="$RUNNER_TEMP/stockland-wp-$DB_SUFFIX"
mkdir -p "$WP_PATH"
wp core download --path="$WP_PATH" --skip-content --force
wp config create \
  --path="$WP_PATH" \
  --dbname="$WP_DB_NAME" \
  --dbuser="$WP_DB_USER" \
  --dbpass="$WP_DB_PASSWORD" \
  --dbhost="$WP_DB_HOST" \
  --skip-check \
  --force
wp config set WP_ENVIRONMENT_TYPE local --path="$WP_PATH"
wp core install \
  --path="$WP_PATH" \
  --url="http://127.0.0.1:8080" \
  --title="Stockland ERP disposable install" \
  --admin_user="stockland_qa_owner" \
  --admin_password="Stockland-Disposable-QA-Only-16.2.18" \
  --admin_email="stockland-qa@example.invalid" \
  --skip-email

export STOCKLAND_DISPOSABLE_SITE=yes
export STOCKLAND_AGENT_BRIDGE_SECRET="stockland-disposable-bridge-secret-32-characters"
# Isolated random key for document-library tests; never reused outside this disposable CI job.
export STOCKLAND_AGENT_DOCUMENT_KEY="$(php -r 'echo bin2hex(random_bytes(32));')"

# Install and initialize the exact repository-pinned 16.2.18 plugin before upgrading it.
wp plugin install "$BASELINE_ERP_INSTALLER_ZIP" --path="$WP_PATH" --activate

# Complete the original 16.2.18 schema only in this disposable database.
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/complete-baseline-disposable.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-baseline-disposable.php" --path="$WP_PATH"

# Apply the additive agent/technology update over the already-installed plugin slug.
wp plugin install "$INTEGRATED_UPGRADE_ZIP" --path="$WP_PATH" --force --activate

# Configure real WordPress rewrite rules for the REST API. The built-in
# PHP server router below forwards requests to index.php but does not emulate
# Apache/Nginx rewrite configuration by itself.
wp option update permalink_structure '/%postname%/' --path="$WP_PATH"
wp rewrite flush --path="$WP_PATH"

cat > "$WP_PATH/router.php" <<'PHP'
<?php
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$content_type = isset($_SERVER['CONTENT_TYPE']) ? (string) $_SERVER['CONTENT_TYPE'] : '';
$content_length = isset($_SERVER['CONTENT_LENGTH']) ? (string) $_SERVER['CONTENT_LENGTH'] : '';
$auth_present = isset($_SERVER['HTTP_AUTHORIZATION']) || isset($_SERVER['PHP_AUTH_USER']);
error_log(
    'STOCKLAND_E2E_HTTP method=' . ( $_SERVER['REQUEST_METHOD'] ?? 'UNKNOWN' ) .
    ' path=' . ( is_string( $path ) ? $path : '/' ) .
    ' content_type=' . substr( $content_type, 0, 100 ) .
    ' content_length=' . substr( $content_length, 0, 20 ) .
    ' auth_present=' . ( $auth_present ? 'yes' : 'no' )
);
$file = __DIR__ . $path;
if ('/' !== $path && is_file($file)) {
    return false;
}
require __DIR__ . '/index.php';
PHP

export STOCKLAND_QA_HTTP_BASE_URL="http://127.0.0.1:8080"
php -S 127.0.0.1:8080 -t "$WP_PATH" "$WP_PATH/router.php" > "$WP_PATH/http-server.log" 2>&1 &
SERVER_PID=$!
cleanup() {
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
  if [[ -f "$WP_PATH/http-server.log" ]]; then
    tail -n 150 "$WP_PATH/http-server.log"
  fi
}
trap cleanup EXIT

REST_ROOT_FILE="$WP_PATH/rest-root.json"
REST_ROOT_READY=false
for attempt in $(seq 1 30); do
  if curl --fail --silent --show-error http://127.0.0.1:8080/wp-json/ --output "$REST_ROOT_FILE"; then
    if php -r '
      $root = json_decode( file_get_contents( $argv[1] ), true );
      exit(
        is_array( $root ) &&
        isset( $root["namespaces"] ) &&
        is_array( $root["namespaces"] ) &&
        in_array( "stockland/v16", $root["namespaces"], true )
          ? 0
          : 1
      );
    ' "$REST_ROOT_FILE"; then
      REST_ROOT_READY=true
      break
    fi
  fi
  if [[ "$attempt" -eq 30 ]]; then
    echo "WordPress REST API did not return a valid JSON index containing stockland/v16."
    if [[ -f "$REST_ROOT_FILE" ]]; then
      head -c 1200 "$REST_ROOT_FILE" || true
      echo
    fi
    cat "$WP_PATH/http-server.log"
    exit 1
  fi
  sleep 1
done
[[ "$REST_ROOT_READY" == true ]] || { echo "REST API readiness was not established." >&2; exit 1; }
rm -f "$REST_ROOT_FILE"

wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-agent-plugin-install.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-role-e2e.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-registry-v2-integration.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-server-automation-queue-integration.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-conversation-store-integration.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-memory-mcp-observability-integration.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-document-library-integration.php" --path="$WP_PATH"

# Run the canonical 16.2.18 business regression suite against the integrated plugin.
# This is the exact delivery-source E2E suite, with a workbench-pinned port-compatible
# payroll scenario; it runs only after all agent integration tests on this disposable DB.
STOCKLAND_SOURCE_E2E_DIR="${STOCKLAND_SOURCE_E2E_DIR:-$GITHUB_WORKSPACE/product-source/scripts/release/e2e}"
STOCKLAND_ERP_OVERLAY_E2E_DIR="${STOCKLAND_ERP_OVERLAY_E2E_DIR:-$GITHUB_WORKSPACE/product-overlay-source/scripts/release/e2e}"
if [[ ! -f "$STOCKLAND_SOURCE_E2E_DIR/lib.php" ]]; then
  echo "FAIL: canonical Stockland business E2E source is not available." >&2
  exit 2
fi
STOCKLAND_SOURCE_E2E_DIR="$STOCKLAND_SOURCE_E2E_DIR" \
STOCKLAND_ERP_OVERLAY_E2E_DIR="$STOCKLAND_ERP_OVERLAY_E2E_DIR" \
WP_PATH="$WP_PATH" \
WP_DB_NAME="$WP_DB_NAME" \
bash "$GITHUB_WORKSPACE/scripts/qa/run-stockland-business-e2e.sh"

wp plugin list --path="$WP_PATH" --status=active --format=table
