#!/usr/bin/env bash
#
# Back up the trading database to a Hetzner Storage Box.
#
#   daily/trading_YYYYMMDD.dump    kept 14 days
#   monthly/trading_YYYYMM.dump    the month's first successful backup, kept 12 months
#
# Any failing step fails the run. Old copies are deleted last, so a run that could not store a
# new backup never removes an old one.
#
# Run by turtle-backup.service; setup is in turtle-backup.timer, restore steps in
# docs/implementation.md (Phase 6).

set -euo pipefail

REMOTE=${REMOTE:-hetzner:turtle-backups}
# alembic owns every table; app_user can't read alembic_version, so its dump would fail
export PGPASSWORD=${DB_ALEMBIC_PASSWORD:?DB_ALEMBIC_PASSWORD must be set}

dump=$(mktemp /var/tmp/trading_XXXXXX.dump)
trap 'rm -f "$dump"' EXIT

# Dump to a file first: piping into the upload could store a partial dump as a finished backup
pg_dump -h localhost -U alembic -d trading --format=custom > "$dump"

daily="$REMOTE/daily/trading_$(date +%Y%m%d).dump"
rclone copyto "$dump" "$daily"
rclone copyto --ignore-existing "$dump" "$REMOTE/monthly/trading_$(date +%Y%m).dump"

rclone delete --min-age 14d --include 'trading_*.dump' "$REMOTE/daily"
rclone delete --min-age 365d --include 'trading_*.dump' "$REMOTE/monthly"

echo "Stored $daily ($(du -h "$dump" | cut -f1))"
