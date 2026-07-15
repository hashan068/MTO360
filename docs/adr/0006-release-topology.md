# ADR 0006: Private, versioned VPS releases

Status: Accepted — 2026-07-14

## Decision

The single-VPS stack runs application PostgreSQL, Keycloak PostgreSQL, Keycloak, MinIO, FastAPI, the outbox worker and nginx on a private Docker network. Only nginx binds to `127.0.0.1:8080`; an SSH tunnel is sufficient during pre-production and persistent Tailscale Serve supplies private HTTPS when authorized. PostgreSQL, Keycloak, MinIO, FastAPI and docs have no host listener.

Manual PowerShell/SSH deployment uploads a Git archive to `/opt/mto360/releases/<sha>`, builds SHA-tagged images, backs up, migrates once, health-checks and atomically advances `/opt/mto360/current`. Failure restarts the previous release. Docker logs rotate. Backups retain 7 daily, 4 weekly and 6 monthly local copies plus encrypted restic/S3 copies.

## Consequences

No container registry or GitHub Actions is required yet. Operators need SSH and tailnet access. A custom domain is a separate decision and is mandatory before the demo is made public.
