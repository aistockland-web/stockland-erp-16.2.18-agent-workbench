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

# Install and initialize the exact Owner-verified 16.2.18 plugin before upgrading it.
wp plugin install "$BASELINE_ERP_INSTALLER_ZIP" --path="$WP_PATH" --activate

# Complete the original 16.2.18 schema only in this disposable database.
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/complete-baseline-disposable.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-baseline-disposable.php" --path="$WP_PATH"

# Apply the additive agent/technology update over the already-installed plugin slug.
wp plugin install "$INTEGRATED_UPGRADE_ZIP" --path="$WP_PATH" --force --activate

# Verify the standalone PHP CLI worker before HTTP smoke requests can invoke the
# ordinary request-fallback tick and contend for the same MySQL worker lock.
STOCKLAND_WP_ROOT="$WP_PATH" STOCKLAND_WORKER_MEMORY_LIMIT=256M php \
  "$WP_PATH/wp-content/plugins/stockland-erp-app/includes/cli/stockland-worker.php" --once
wp eval '
$state = get_option( "stockland_server_automation_state_v1", array() );
if ( ! is_array( $state ) || "supervised_php_cli_worker" !== ( $state["trigger"] ?? "" ) ) {
	fwrite( STDERR, "FAIL: supervised PHP CLI worker did not persist its execution heartbeat." . PHP_EOL );
	exit( 1 );
}
$response = Stockland_Server_Automation::read_status();
$data = is_object( $response ) && method_exists( $response, "get_data" ) ? $response->get_data() : array();
$scheduler = is_array( $data ) && is_array( $data["scheduler"] ?? null ) ? $data["scheduler"] : array();
if ( empty( $scheduler["supervised_worker_active"] )
	|| empty( $scheduler["autonomous_without_any_request_or_trigger"] )
	|| ! empty( $scheduler["external_scheduler_required_for_quiet_site"] ) ) {
	fwrite( STDERR, "FAIL: ERP worker health endpoint does not recognize the active supervised CLI worker." . PHP_EOL );
	exit( 1 );
}
echo "PASS: same-host supervised PHP CLI worker and ERP health endpoint report an active autonomous worker." . PHP_EOL;
' --path="$WP_PATH"

WORKER_PID=""
SERVER_PID=""
cleanup() {
  if [[ -n "$WORKER_PID" ]] && kill -0 "$WORKER_PID" 2>/dev/null; then
    kill -TERM "$WORKER_PID" 2>/dev/null || true
    wait "$WORKER_PID" 2>/dev/null || true
  fi
  if [[ -n "$SERVER_PID" ]]; then
    kill "$SERVER_PID" 2>/dev/null || true
    wait "$SERVER_PID" 2>/dev/null || true
  fi
  if [[ -f "$WP_PATH/worker-daemon.log" ]]; then
    tail -n 80 "$WP_PATH/worker-daemon.log"
  fi
  if [[ -f "$WP_PATH/http-server.log" ]]; then
    tail -n 150 "$WP_PATH/http-server.log"
  fi
}
trap cleanup EXIT

# Exercise the actual long-running daemon and its systemd SIGTERM contract.
STOCKLAND_WP_ROOT="$WP_PATH" STOCKLAND_WORKER_MEMORY_LIMIT=256M STOCKLAND_WORKER_POLL_SECONDS=1 php \
  "$WP_PATH/wp-content/plugins/stockland-erp-app/includes/cli/stockland-worker.php" --daemon \
  > "$WP_PATH/worker-daemon.log" 2>&1 &
WORKER_PID=$!
sleep 1
if ! kill -0 "$WORKER_PID" 2>/dev/null; then
  cat "$WP_PATH/worker-daemon.log"
  echo "FAIL: supervised PHP CLI daemon exited before it could be stopped." >&2
  exit 1
fi
kill -TERM "$WORKER_PID"
set +e
wait "$WORKER_PID"
WORKER_EXIT=$?
set -e
WORKER_PID=""
if [[ "$WORKER_EXIT" -ne 0 ]] || ! grep -F '"status":"STOPPED"' "$WP_PATH/worker-daemon.log" >/dev/null; then
  cat "$WP_PATH/worker-daemon.log"
  echo "FAIL: supervised PHP CLI daemon did not complete a graceful SIGTERM shutdown." >&2
  exit 1
fi
echo "PASS: supervised PHP CLI daemon handles SIGTERM and exits cleanly."

cat > "$WP_PATH/router.php" <<'PHP'
<?php
$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
$file = __DIR__ . $path;
if ('/' !== $path && is_file($file)) {
    return false;
}
require __DIR__ . '/index.php';
PHP

export STOCKLAND_QA_HTTP_BASE_URL="http://127.0.0.1:8080"
php -S 127.0.0.1:8080 -t "$WP_PATH" "$WP_PATH/router.php" > "$WP_PATH/http-server.log" 2>&1 &
SERVER_PID=$!

for attempt in $(seq 1 30); do
  if curl --fail --silent http://127.0.0.1:8080/wp-json/ >/dev/null; then
    break
  fi
  if [[ "$attempt" -eq 30 ]]; then
    cat "$WP_PATH/http-server.log"
    exit 1
  fi
  sleep 1
done


wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-agent-plugin-install.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-role-e2e.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-registry-v2-integration.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-server-automation-queue-integration.php" --path="$WP_PATH"
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-conversation-store-integration.php" --path="$WP_PATH"
wp plugin list --path="$WP_PATH" --status=active --format=table
