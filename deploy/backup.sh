#!/bin/sh
# Nightly database dump. Kept 14 days. Restores have never been tested
# (BACKLOG.md item 5).
set -eu
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
DEST=/var/backups/billing
mkdir -p "$DEST"
docker compose -f /opt/billing/docker-compose.yml exec -T db pg_dump -U billing -Fc billing > "$DEST/billing-$STAMP.dump"
find "$DEST" -name 'billing-*.dump' -mtime +14 -delete
