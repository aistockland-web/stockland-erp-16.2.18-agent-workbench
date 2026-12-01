#!/usr/bin/env bash
set -euo pipefail
if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
  echo "Run as root: sudo $0" >&2
  exit 2
fi
systemctl disable --now stockland-erp-worker.service 2>/dev/null || true
rm -f /etc/systemd/system/stockland-erp-worker.service /etc/stockland/erp-worker.env
systemctl daemon-reload
systemctl reset-failed stockland-erp-worker.service 2>/dev/null || true
echo "Stockland ERP supervised worker stopped and removed. The ERP plugin and its durable queue remain intact."
