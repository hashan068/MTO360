# ADR 0004: Physically isolated, constrained demo mode

Status: Accepted — 2026-07-14

## Decision

Demo behavior requires `APP_MODE=demo` and a dedicated compose project, database, volume, secret, user and origin. Five fixed persona keys issue constrained sessions without revealing passwords. A middleware boundary rejects DELETE, administration, invitation, secret and export paths. Production returns 404 for the demo-session endpoint.

The demo database is rebuilt nightly through Alembic and the deterministic seed (`SEED=42`, fixed timeline anchor).

## Consequences

Demo data is disposable and never backed up as production data. A public domain and trusted TLS are prerequisites for internet exposure; production remains private through Tailscale.
