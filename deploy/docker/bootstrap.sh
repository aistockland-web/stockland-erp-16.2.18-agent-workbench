#!/usr/bin/env bash
# Idempotent first-run setup: WordPress core, the verified base ERP installer, then the integrated agent upgrade.
set -euo pipefail
cd /var/www/html
WPCLI="wp --path=/var/www/html --allow-root"
DBHOST="${WORDPRESS_DB_HOST%%:*}"

echo "Waiting for the database..."
for _ in $(seq 1 60); do
  if mysqladmin ping --silent -h"$DBHOST" -u"$WORDPRESS_DB_USER" -p"$WORDPRESS_DB_PASSWORD" >/dev/null 2>&1; then break; fi
  sleep 2
done
mysqladmin ping --silent -h"$DBHOST" -u"$WORDPRESS_DB_USER" -p"$WORDPRESS_DB_PASSWORD" >/dev/null

for _ in $(seq 1 60); do
  [ -f wp-config.php ] && break
  sleep 2
done
[ -f wp-config.php ] || { echo "WordPress files are not ready." >&2; exit 1; }

if ! $WPCLI core is-installed 2>/dev/null; then
  $WPCLI core install --url="$SITE_URL" --title="$SITE_TITLE" \
    --admin_user="$OWNER_USER" --admin_password="$OWNER_PASSWORD" --admin_email="$OWNER_EMAIL" --skip-email
fi

INTEGRATED_ZIP="/artifacts/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"
INTEGRATED_SHA="$(sha256sum "$INTEGRATED_ZIP" | awk '{print $1}')"

if ! $WPCLI plugin is-installed stockland-erp-app 2>/dev/null; then
  $WPCLI plugin install /artifacts/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip --activate
  # A missing plugin means the base is being restored; its previous integrated receipt is stale.
  $WPCLI option delete stockland_integrated_upgrade_sha256 >/dev/null 2>&1 || true
fi

# Apply the integrated technology layer once per exact artifact checksum. A restart must not
# overwrite a newer plugin version uploaded and activated through WordPress administration.
APPLIED_SHA="$( $WPCLI option get stockland_integrated_upgrade_sha256 2>/dev/null || true )"
if [ "$APPLIED_SHA" != "$INTEGRATED_SHA" ]; then
  echo "Applying integrated Stockland ERP technology layer ($INTEGRATED_SHA)..."
  $WPCLI plugin install "$INTEGRATED_ZIP" --force --activate
  if $WPCLI option get stockland_integrated_upgrade_sha256 >/dev/null 2>&1; then
    $WPCLI option update stockland_integrated_upgrade_sha256 "$INTEGRATED_SHA" --autoload=no >/dev/null
  else
    $WPCLI option add stockland_integrated_upgrade_sha256 "$INTEGRATED_SHA" --autoload=no >/dev/null
  fi
else
  echo "The bundled integrated upgrade is already recorded; preserving the currently installed WordPress-managed plugin."
fi

if ! $WPCLI plugin is-active stockland-erp-app 2>/dev/null; then
  $WPCLI plugin activate stockland-erp-app
fi

$WPCLI rewrite structure '/%postname%/' --hard >/dev/null 2>&1 || true
chown -R www-data:www-data /var/www/html/wp-content
touch /var/www/html/.stockland-bootstrapped
echo "Stockland ERP is installed."
