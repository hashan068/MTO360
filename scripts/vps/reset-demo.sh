#!/usr/bin/env bash
set -Eeuo pipefail

ROOT=/opt/mto360/current
ENV_FILE=/etc/mto360/demo.env
COMPOSE="$ROOT/docker-compose.demo.yml"

[[ $EUID -eq 0 ]] || { echo "reset-demo.sh must run as root" >&2; exit 1; }
[[ -f "$ENV_FILE" && -f "$COMPOSE" ]] || { echo "Demo configuration or release is missing" >&2; exit 1; }
cd "$ROOT"

user=$(sed -n 's/^POSTGRES_USER=//p' "$ENV_FILE")
database=$(sed -n 's/^POSTGRES_DB=//p' "$ENV_FILE")
[[ -n "$user" && -n "$database" ]] || { echo "Demo database settings are incomplete" >&2; exit 1; }

docker compose --env-file "$ENV_FILE" -f "$COMPOSE" stop backend frontend
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" up -d postgres
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" exec -T postgres \
  psql -v ON_ERROR_STOP=1 -U "$user" -d postgres \
  -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$database' AND pid <> pg_backend_pid();" \
  -c "DROP DATABASE IF EXISTS \"$database\";" \
  -c "CREATE DATABASE \"$database\" OWNER \"$user\";"
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" run --rm backend alembic upgrade head
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" run --rm backend python -m scripts.seed
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" up -d backend frontend
docker compose --env-file "$ENV_FILE" -f "$COMPOSE" ps
