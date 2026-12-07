#!/usr/bin/env bash
# First-party ERP durable-queue worker plus WordPress scheduled events. Waits until the installer has finished.
set -uo pipefail
cd /var/www/html
until [ -f /var/www/html/.stockland-bootstrapped ] && [ -f wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php ]; do sleep 5; done
( while true; do wp --path=/var/www/html --allow-root cron event run --due-now >/dev/null 2>&1; sleep 60; done ) &
export STOCKLAND_WP_PATH=/var/www/html
while true; do
  php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=2 --max-runtime=3600 || sleep 3
done
