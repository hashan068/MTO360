#!/usr/bin/env bash
set -Eeuo pipefail
umask 077

SHA="${1:?git SHA is required}"
ARCHIVE="${2:?archive path is required}"
ROOT=/opt/mto360
ENV_FILE=/etc/mto360/.env
RELEASE="$ROOT/releases/$SHA"
CURRENT="$ROOT/current"
PREVIOUS=""

[[ "$SHA" =~ ^[0-9a-f]{7,40}$ ]] || { echo "Invalid git SHA" >&2; exit 1; }

if [[ $EUID -ne 0 ]]; then echo "release.sh must run as root" >&2; exit 1; fi
command -v docker >/dev/null || { echo "Docker is required" >&2; exit 1; }
docker compose version >/dev/null
[[ -f "$ENV_FILE" ]] || { echo "$ENV_FILE is missing" >&2; exit 1; }
MODE=$(stat -c '%a' "$ENV_FILE")
(( 10#$MODE <= 600 )) || { echo "$ENV_FILE permissions must be 600 or stricter" >&2; exit 1; }
[[ -f "$ARCHIVE" ]] || { echo "Release archive is missing" >&2; exit 1; }
(( $(df -Pk /opt | awk 'NR==2 {print $4}') > 2097152 )) || { echo "At least 2 GiB free disk is required" >&2; exit 1; }

mkdir -p "$ROOT/releases" "$ROOT/backups/daily"
if [[ -L "$CURRENT" ]]; then PREVIOUS=$(readlink -f "$CURRENT"); fi

rollback() {
  exit_code=$?
  echo "Release failed; restoring ${PREVIOUS:-no previous release}" >&2
  if [[ -n "$PREVIOUS" && -d "$PREVIOUS" ]]; then
    cd "$PREVIOUS"
    export MTO360_IMAGE_TAG=$(basename "$PREVIOUS")
    docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml up -d --remove-orphans || true
    ln -sfn "$PREVIOUS" "$CURRENT"
  fi
  exit "$exit_code"
}
trap rollback ERR

rm -rf "$RELEASE"
mkdir -p "$RELEASE"
tar -xzf "$ARCHIVE" -C "$RELEASE"
rm -f "$ARCHIVE"
cd "$RELEASE"
export MTO360_IMAGE_TAG="$SHA"
BIND_PORT=$(sed -n 's/^MTO360_BIND_PORT=//p' "$ENV_FILE")
BIND_PORT=${BIND_PORT:-8080}

docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml config --quiet
docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml up -d postgres

if docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml exec -T postgres \
  pg_isready -U "$(sed -n 's/^POSTGRES_USER=//p' "$ENV_FILE")" \
  -d "$(sed -n 's/^POSTGRES_DB=//p' "$ENV_FILE")" >/dev/null 2>&1; then
  stamp=$(date -u +%Y%m%dT%H%M%SZ)
  backup_file="$ROOT/backups/daily/pre-release-$stamp.dump"
  docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml exec -T postgres \
    pg_dump -Fc -U "$(sed -n 's/^POSTGRES_USER=//p' "$ENV_FILE")" "$(sed -n 's/^POSTGRES_DB=//p' "$ENV_FILE")" \
    > "$backup_file"
  chmod 600 "$backup_file"
  docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml exec -T postgres \
    pg_restore -l < "$backup_file" >/dev/null
fi

docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml build --pull backend frontend
docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml run --rm backend alembic upgrade head
docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml run --rm backend python -m app.scripts.seed_auth_catalog
docker compose --env-file "$ENV_FILE" -f docker-compose.prod.yml up -d --remove-orphans

for _ in $(seq 1 30); do
  if curl --fail --silent "http://127.0.0.1:${BIND_PORT}/healthz" >/dev/null \
    && curl --fail --silent "http://127.0.0.1:${BIND_PORT}/health/ready" >/dev/null; then
    ln -sfn "$RELEASE" "$CURRENT"
    trap - ERR
    echo "Release $SHA is ready"
    exit 0
  fi
  sleep 3
done
echo "Readiness timeout" >&2
exit 1
