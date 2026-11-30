#!/bin/sh
# Daily compressed dump, 14 copies kept on the backups volume. Push off-site (Drive/Object Storage) from n8n or rclone.
while true; do
  f="/backups/stockland-$(date -u +%Y%m%dT%H%M%SZ).sql.gz"
  if mysqldump -h db -uroot --single-transaction --routines --triggers --all-databases | gzip > "$f"; then echo "backup ok $f"; else echo "BACKUP FAILED"; rm -f "$f"; fi
  ls -1t /backups/stockland-*.sql.gz 2>/dev/null | tail -n +15 | xargs -r rm -f
  sleep 86400
done
