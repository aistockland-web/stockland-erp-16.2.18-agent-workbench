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

QA_EVIDENCE_DIR="${STOCKLAND_QA_EVIDENCE_DIR:-}"
if [[ -n "$QA_EVIDENCE_DIR" ]]; then
  mkdir -p "$QA_EVIDENCE_DIR"
  cat > "$QA_EVIDENCE_DIR/README.txt" <<'EOF'
Stockland ERP 16.2.18 disposable installer E2E evidence.
This directory is separated by PHP version and database engine.
agent-assistant/ contains browser screenshots and the machine-readable browser results.json.
*.log files contain the exact test command output for role, load, realtime and business E2E.
Provider responses in CI are deterministic local fixtures; they do not verify a live external AI account.
EOF
fi
run_with_evidence_log() {
  local logfile="$1"
  shift
  if [[ -n "$QA_EVIDENCE_DIR" ]]; then
    "$@" 2>&1 | tee "$QA_EVIDENCE_DIR/$logfile"
  else
    "$@"
  fi
}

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
run_with_evidence_log wordpress-core-install.log wp core install \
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
# Enable the disposable Ollama vision capability so the browser fixture can exercise camera/image intake.
export STOCKLAND_OLLAMA_VISION_ENABLED=1

# Install and initialize the exact Owner-verified 16.2.18 plugin before upgrading it.
run_with_evidence_log immutable-baseline-plugin-install.log wp plugin install "$BASELINE_ERP_INSTALLER_ZIP" --path="$WP_PATH" --activate

# Complete the original 16.2.18 schema only in this disposable database.
run_with_evidence_log baseline-schema-completion.log wp eval-file "$GITHUB_WORKSPACE/scripts/qa/complete-baseline-disposable.php" --path="$WP_PATH"
run_with_evidence_log baseline-schema-verification.log wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-baseline-disposable.php" --path="$WP_PATH"

# Apply the additive agent/technology update over the already-installed plugin slug.
run_with_evidence_log integrated-upgrade-install-activation.log wp plugin install "$INTEGRATED_UPGRADE_ZIP" --path="$WP_PATH" --force --activate

cat > "$WP_PATH/router.php" <<'PHP'
<?php
$request_uri = (string) ( $_SERVER['REQUEST_URI'] ?? '/' );
$path = parse_url( $request_uri, PHP_URL_PATH );
$path = is_string( $path ) && '' !== $path ? $path : '/';

// PHP's built-in server does not apply Apache rewrite rules. Explicitly dispatch
// WordPress REST paths via rest_route so the E2E calls reach WP_REST_Server.
if ( preg_match( '#^/wp-json(?:/(.*))?$#D', $path, $matches ) ) {
    $rest_route = isset( $matches[1] ) && '' !== $matches[1] ? '/' . rawurldecode( $matches[1] ) : '/';
    $_GET['rest_route'] = $rest_route;
    $_REQUEST['rest_route'] = $rest_route;
}

$file = __DIR__ . $path;
if ( '/' !== $path && is_file( $file ) ) {
    return false;
}
require __DIR__ . '/index.php';
PHP

export STOCKLAND_QA_HTTP_BASE_URL="http://127.0.0.1:8080"
PHP_CLI_SERVER_WORKERS="${PHP_CLI_SERVER_WORKERS:-4}" php -S 127.0.0.1:8080 -t "$WP_PATH" "$WP_PATH/router.php" > "$WP_PATH/http-server.log" 2>&1 &
SERVER_PID=$!
cleanup() {
  if [[ -n "${PLAYWRIGHT_DIR:-}" && -d "$PLAYWRIGHT_DIR" ]]; then rm -rf "$PLAYWRIGHT_DIR"; fi
  kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
  if [[ -f "$WP_PATH/http-server.log" ]]; then
    tail -n 150 "$WP_PATH/http-server.log"
  fi
}
trap cleanup EXIT

for attempt in $(seq 1 30); do
  REST_INDEX="$(curl --fail --silent --show-error http://127.0.0.1:8080/wp-json/ 2>/dev/null || true)"
  if [[ -n "$REST_INDEX" ]] && printf '%s' "$REST_INDEX" | php -r '
    $data = json_decode( stream_get_contents( STDIN ), true );
    if ( ! is_array( $data ) || ! in_array( "stockland/v16", (array) ( $data["namespaces"] ?? array() ), true ) ) {
      fwrite( STDERR, "WordPress REST index is not JSON or the Stockland v16 namespace is missing.\\n" );
      exit( 1 );
    }
  '; then
    break
  fi
  if [[ "$attempt" -eq 30 ]]; then
    cat "$WP_PATH/http-server.log"
    exit 1
  fi
  sleep 1
done

run_with_evidence_log integrated-plugin-install-smoke.log wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-agent-plugin-install.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-role-e2e.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-role-e2e.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-registry-v2-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-registry-v2-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-server-automation-queue-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-server-automation-queue-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-conversation-store-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-conversation-store-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-memory-mcp-observability-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-memory-mcp-observability-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-document-library-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-document-library-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-provider-settings-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-provider-settings-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-agent-provider-routes-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-provider-routes-integration.php" --path="$WP_PATH"
run_with_evidence_log "test-stock-lock-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-stock-lock-integration.php" --path="$WP_PATH"

# The registry integration suite deliberately ends with a synthetic warehouse-e2e profile.
# Restore the five shipped specialists before exercising the browser against the default Owner inbox.
wp eval '
delete_option( Stockland_Agent_Registry_Store::REGISTRY_OPTION );
delete_option( Stockland_Agent_Registry_Store::HISTORY_OPTION );
$gateway = new Stockland_Agent_Gateway();
$registry = Stockland_Agent_Registry_Store::load( $gateway->get_registered_capability_names() );
$expected = array( "product-master", "warehouse-inventory", "retail-pos", "procurement-receiving", "management-intelligence" );
$actual = is_array( $registry ) ? array_map( static function ( $profile ) { return (string) ( $profile["id"] ?? "" ); }, (array) ( $registry["profiles"] ?? array() ) ) : array();
sort( $expected );
sort( $actual );
if ( is_wp_error( $registry ) || $actual !== $expected ) {
    fwrite( STDERR, "FAIL: could not restore the five default Stockland specialists for browser acceptance\\n" );
    exit( 1 );
}
echo "PASS: restored five default Stockland specialists for browser acceptance\\n";
' --path="$WP_PATH"

# Browser and audio E2E: route OpenAI provider calls to a deterministic local fixture.
# This mu-plugin is installed only in the disposable WordPress site.
mkdir -p "$WP_PATH/wp-content/mu-plugins"
cat > "$WP_PATH/wp-content/mu-plugins/stockland-qa-provider-mock.php" <<'PHP'
<?php
if ( ! defined( 'ABSPATH' ) ) { exit; }
add_filter(
    'pre_http_request',
    static function ( $pre, $args, $url ) {
        $host = strtolower( (string) wp_parse_url( (string) $url, PHP_URL_HOST ) );
        $path = (string) wp_parse_url( (string) $url, PHP_URL_PATH );
        if ( 'api.openai.com' !== $host ) {
            return $pre;
        }
        $response = static function ( $body, $status = 200 ) {
            return array(
                'headers' => array( 'content-type' => 'application/json' ),
                'body' => wp_json_encode( $body ),
                'response' => array( 'code' => $status, 'message' => 200 === $status ? 'OK' : 'Created' ),
                'cookies' => array(),
                'filename' => null,
            );
        };
        if ( '/v1/audio/transcriptions' === $path ) {
            return $response( array( 'text' => 'QA_AUDIO_TRANSCRIPT' ) );
        }
        if ( '/v1/realtime/calls' === $path ) {
            return array(
                'headers' => array( 'content-type' => 'application/sdp' ),
                'body' => "v=0\r\no=stockland-qa 1 1 IN IP4 127.0.0.1\r\ns=Stockland QA Answer\r\nt=0 0\r\n",
                'response' => array( 'code' => 201, 'message' => 'Created' ),
                'cookies' => array(),
                'filename' => null,
            );
        }
        if ( '/v1/responses' === $path ) {
            $forward_args = is_array( $args ) ? $args : array();
            unset( $forward_args['reject_unsafe_urls'] );
            $forward_args['redirection'] = 0;
            return wp_remote_post( 'http://127.0.0.1:11434/v1/responses', $forward_args );
        }
        return $pre;
    },
    10,
    3
);
PHP

wp eval '
delete_option( Stockland_Agent_Provider_Config::OPTION );
$r = Stockland_Agent_Provider_Config::save_settings( array(
    "adapter" => "openai_responses",
    "endpoint" => "https://api.openai.com/v1/responses",
    "allowed_hosts" => "api.openai.com",
    "model" => "qa-responses-model",
    "transcription_model" => "gpt-transcribe",
    "realtime_model" => "gpt-realtime-2.1",
    "api_key" => "sk-test-stockland-browser-e2e-only-not-a-real-key",
    "enabled" => true,
    "data_handling_acknowledged" => true
) );
if ( is_wp_error( $r ) || ! Stockland_Agent_Provider_Config::ready() || ! Stockland_Agent_Provider_Config::realtime_ready() ) {
    fwrite( STDERR, "FAIL: " . ( is_wp_error( $r ) ? $r->get_error_message() : "multimodal mock provider did not become ready" ) . PHP_EOL );
    exit( 1 );
}
echo "PASS: isolated OpenAI Responses, recorded-audio and Realtime provider fixture configured\\n";
' --path="$WP_PATH"
run_with_evidence_log realtime-voice-integration.log run_with_evidence_log "test-agent-realtime-voice-integration.log" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/test-agent-realtime-voice-integration.php" --path="$WP_PATH"
# Playwright 1.57 lacks a native build for the newest runner image; use its closest supported platform.
export PLAYWRIGHT_HOST_PLATFORM_OVERRIDE="${PLAYWRIGHT_HOST_PLATFORM_OVERRIDE:-ubuntu24.04-x64}"
PLAYWRIGHT_DIR="$(mktemp -d "${RUNNER_TEMP:-/tmp}/stockland-playwright.XXXXXX")"
npm install --prefix "$PLAYWRIGHT_DIR" --no-save --no-audit --no-fund --ignore-scripts playwright@1.57.0
"$PLAYWRIGHT_DIR/node_modules/.bin/playwright" install --with-deps chromium
run_with_evidence_log agent-assistant-e2e.log env NODE_PATH="$PLAYWRIGHT_DIR/node_modules" node "$GITHUB_WORKSPACE/scripts/qa/browser/agent-assistant-e2e.js"

# Every ERP role: sign in, open every navigation view, check controls; then a measured load run.
ROLE_USERS_FILE="$(mktemp "${RUNNER_TEMP:-/tmp}/stockland-role-users.XXXXXX")"
STOCKLAND_QA_ROLE_USERS_FILE="$ROLE_USERS_FILE" wp eval-file "$GITHUB_WORKSPACE/scripts/qa/seed-browser-role-users.php" --path="$WP_PATH"
run_with_evidence_log load-test.log env NODE_PATH="$PLAYWRIGHT_DIR/node_modules" node "$GITHUB_WORKSPACE/scripts/qa/browser/load-test.js"
run_with_evidence_log role-crawl-e2e.log env NODE_PATH="$PLAYWRIGHT_DIR/node_modules" STOCKLAND_QA_ROLE_USERS_FILE="$ROLE_USERS_FILE" node "$GITHUB_WORKSPACE/scripts/qa/browser/role-crawl-e2e.js"
# Five specialist example agents, each with an assigned job, run as every ERP role against a scripted agent brain.
run_with_evidence_log agent-role-jobs-e2e.log env NODE_PATH="$PLAYWRIGHT_DIR/node_modules" STOCKLAND_QA_ROLE_USERS_FILE="$ROLE_USERS_FILE" node "$GITHUB_WORKSPACE/scripts/qa/browser/agent-role-jobs-e2e.js"

# Run the canonical 16.2.18 business regression suite against the integrated plugin.
# This is the exact delivery-source E2E suite, with a workbench-pinned port-compatible
# payroll scenario; it runs only after all agent integration tests on this disposable DB.
STOCKLAND_SOURCE_E2E_DIR="${STOCKLAND_SOURCE_E2E_DIR:-$GITHUB_WORKSPACE/product-source/scripts/release/e2e}"
if [[ ! -f "$STOCKLAND_SOURCE_E2E_DIR/lib.php" ]]; then
  echo "FAIL: canonical Stockland business E2E source is not available." >&2
  exit 2
fi
run_with_evidence_log stockland-business-e2e.log env STOCKLAND_SOURCE_E2E_DIR="$STOCKLAND_SOURCE_E2E_DIR" WP_PATH="$WP_PATH" WP_DB_NAME="$WP_DB_NAME" bash "$GITHUB_WORKSPACE/scripts/qa/run-stockland-business-e2e.sh"

wp plugin list --path="$WP_PATH" --status=active --format=table
