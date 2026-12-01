# Same-host Stockland ERP worker service

The systemd unit supervises the PHP CLI worker included in the integrated 16.2.18 plugin.

## Install

As root, run:

`bash install-worker.sh /absolute/path/to/wordpress www-data`

The installer writes the worker environment file to `/etc/stockland/erp-worker.env`, installs the unit and enables it. It does not copy credentials or create a new database. The service account must read the existing WordPress bootstrap and plugin files and connect to the configured MySQL/MariaDB database.

## Check

`systemctl status stockland-erp-worker.service`

`journalctl -u stockland-erp-worker.service -f`

The process polls the ERP's own durable queue every five seconds by default. systemd restarts the worker if the process exits unexpectedly.

## Remove

As root, run:

`bash uninstall-worker.sh`

This stops/removes the service and environment file without deleting the ERP's queued jobs or business data.

Do not run two manually managed daemon copies alongside the systemd service. A one-shot CLI run for diagnostics is supported by the worker's `--once` mode.
