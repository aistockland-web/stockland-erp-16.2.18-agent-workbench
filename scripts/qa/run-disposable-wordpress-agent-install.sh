#!/usr/bin/env bash
set -euo pipefail

: "${INTEGRATED_UPGRADE_ZIP:?Set INTEGRATED_UPGRADE_ZIP to the built integrated upgrade ZIP}"
: "${WP_DB_NAME:?Set WP_DB_NAME}"
: "${WP_DB_USER:?Set WP_DB_USER}"
: "${WP_DB_PASSWORD:?Set WP_DB_PASSWORD}"
: "${WP_DB_HOST:?Set WP_DB_HOST}"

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
wp core install \
  --path="$WP_PATH" \
  --url="http://stockland-disposable.test" \
  --title="Stockland ERP disposable install" \
  --admin_user="stockland_qa_owner" \
  --admin_password="Stockland-Disposable-QA-Only-16.2.18" \
  --admin_email="stockland-qa@example.invalid" \
  --skip-email

wp plugin install "$INTEGRATED_UPGRADE_ZIP" --path="$WP_PATH" --activate
wp eval-file "$GITHUB_WORKSPACE/scripts/qa/verify-agent-plugin-install.php" --path="$WP_PATH"
wp plugin list --path="$WP_PATH" --status=active --format=table
