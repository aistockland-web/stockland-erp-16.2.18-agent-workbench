#!/bin/sh
# Real scheduler. Runs inside the cron container as www-data against the shared WordPress volume.
cd /var/www/html || exit 1
until wp core is-installed >/dev/null 2>&1; do echo "waiting for WordPress install"; sleep 30; done
m=0
while true; do
  wp cron event run --due-now >/dev/null 2>&1                      # WordPress events due now
  if [ $((m % 60)) -eq 0 ]; then wp stockland health || echo "STOCKLAND HEALTH ATTENTION $(date -u +%FT%TZ)"; fi   # hourly: audit chain + stuck imports
  m=$((m + 1)); sleep 60
done
