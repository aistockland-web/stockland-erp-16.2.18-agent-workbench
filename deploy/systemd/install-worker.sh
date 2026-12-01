#!/usr/bin/env bash
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
  echo "Run as root: sudo $0 /absolute/path/to/wordpress [service-user]" >&2
  exit 2
fi
WP_ROOT="${1:-}"
SERVICE_USER="${2:-www-data}"
if [[ -z "$WP_ROOT" || "$WP_ROOT" != /* || ! "$WP_ROOT" =~ ^/[A-Za-z0-9._/-]+$ ]]; then
  echo "Provide an absolute WordPress root path containing only safe path characters." >&2
  exit 2
fi
WP_ROOT="$(realpath "$WP_ROOT")"
if [[ ! "$WP_ROOT" =~ ^/[A-Za-z0-9._/-]+$ || ! -d "$WP_ROOT" ]]; then
  echo "Resolved WordPress root must be a directory with a safe absolute path." >&2
  exit 2
fi
if [[ ! "$SERVICE_USER" =~ ^[a-z_][a-z0-9_-]*\$?$ ]]; then
  echo "Service user must be a valid lowercase Linux account name." >&2
  exit 2
fi
WORKER="$WP_ROOT/wp-content/plugins/stockland-erp-app/includes/cli/stockland-worker.php"
if [[ ! -r "$WP_ROOT/wp-load.php" || ! -r "$WORKER" ]]; then
  echo "Expected wp-load.php and the integrated Stockland CLI worker under stockland-erp-app." >&2
  exit 3
fi
if ! command -v php >/dev/null 2>&1 || ! command -v systemctl >/dev/null 2>&1; then
  echo "PHP CLI and systemd are required for this same-host worker service." >&2
  exit 4
fi
if ! php -r 'exit(extension_loaded("pcntl") && function_exists("pcntl_async_signals") && function_exists("pcntl_signal") ? 0 : 1);'; then
  echo "PHP CLI must provide PCNTL signal support for graceful worker shutdown." >&2
  exit 4
fi
if ! id "$SERVICE_USER" >/dev/null 2>&1; then
  echo "Service account does not exist: $SERVICE_USER" >&2
  exit 5
fi
install -d -m 0750 -o root -g "$SERVICE_USER" /etc/stockland
cat > /etc/stockland/erp-worker.env <<EOF
STOCKLAND_WP_ROOT=$WP_ROOT
STOCKLAND_WORKER_SCRIPT=$WORKER
STOCKLAND_WORKER_MEMORY_LIMIT=-1
STOCKLAND_WORKER_POLL_SECONDS=5
EOF
chmod 0640 /etc/stockland/erp-worker.env
chown root:"$SERVICE_USER" /etc/stockland/erp-worker.env
sed "s/@@SERVICE_USER@@/$SERVICE_USER/g" "$(dirname "$0")/stockland-erp-worker.service" > /etc/systemd/system/stockland-erp-worker.service
systemctl daemon-reload
systemctl enable --now stockland-erp-worker.service
systemctl --no-pager --full status stockland-erp-worker.service
echo "Stockland ERP supervised worker installed and started."
