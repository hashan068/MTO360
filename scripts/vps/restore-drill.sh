#!/usr/bin/env bash
set -Eeuo pipefail

DUMP="${1:?Usage: restore-drill.sh /path/to/backup.dump}"
ENV_FILE=/etc/mto360/.env
[[ -f "$DUMP" ]] || { echo "Backup not found" >&2; exit 1; }
set -a; source "$ENV_FILE"; set +a
name="mto360-restore-drill-$$"
trap 'docker rm -f "$name" >/dev/null 2>&1 || true' EXIT

docker run -d --name "$name" -e POSTGRES_PASSWORD=drill -e POSTGRES_DB=restore_drill postgres:13-alpine >/dev/null
for _ in $(seq 1 20); do docker exec "$name" pg_isready -U postgres >/dev/null 2>&1 && break; sleep 1; done
docker cp "$DUMP" "$name:/tmp/backup.dump"
docker exec "$name" pg_restore --exit-on-error --clean --if-exists -U postgres -d restore_drill /tmp/backup.dump
tables=$(docker exec "$name" psql -U postgres -d restore_drill -Atc "select count(*) from pg_tables where schemaname='public'")
(( tables > 0 )) || { echo "Restore produced no public tables" >&2; exit 1; }
echo "Restore drill passed: $tables public tables restored from $DUMP"
