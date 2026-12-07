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

if ! $WPCLI plugin is-installed stockland-erp-app 2>/dev/null; then
  $WPCLI plugin install /artifacts/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip --activate
fi
# Apply the integrated agent/technology layer over the already-installed plugin slug (additive upgrade).
$WPCLI plugin install /artifacts/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip --force --activate

$WPCLI rewrite structure '/%postname%/' --hard >/dev/null 2>&1 || true
chown -R www-data:www-data /var/www/html/wp-content
touch /var/www/html/.stockland-bootstrapped
echo "Stockland ERP is installed."
