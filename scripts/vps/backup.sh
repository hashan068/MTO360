#!/usr/bin/env bash
set -Eeuo pipefail

ROOT=/opt/mto360
ENV_FILE=/etc/mto360/.env
COMPOSE="$ROOT/current/docker-compose.prod.yml"
[[ -f "$ENV_FILE" && -f "$COMPOSE" ]] || { echo "MTO360 release or environment missing" >&2; exit 1; }
set -a; source "$ENV_FILE"; set +a

stamp=$(date -u +%Y%m%dT%H%M%SZ)
day=$(date -u +%u)
month_day=$(date -u +%d)
mkdir -p "$ROOT/backups"/{daily,weekly,monthly}

dump="$ROOT/backups/daily/mto360-$stamp.dump"
cd "$ROOT/current"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" exec -T postgres \
  pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB" > "$dump"
pg_restore --list "$dump" >/dev/null

[[ "$day" == "7" ]] && cp --reflink=auto "$dump" "$ROOT/backups/weekly/"
[[ "$month_day" == "01" ]] && cp --reflink=auto "$dump" "$ROOT/backups/monthly/"
find "$ROOT/backups/daily" -type f -name '*.dump' -mtime +7 -delete
find "$ROOT/backups/weekly" -type f -name '*.dump' -mtime +28 -delete
find "$ROOT/backups/monthly" -type f -name '*.dump' -mtime +186 -delete

if [[ -n "${RESTIC_REPOSITORY:-}" && -n "${RESTIC_PASSWORD:-}" ]]; then
  restic backup "$ROOT/backups"
  restic forget --prune --keep-daily 7 --keep-weekly 4 --keep-monthly 6
  restic check
fi

echo "Verified backup: $dump"
