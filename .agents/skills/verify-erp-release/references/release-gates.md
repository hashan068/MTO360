# Release gates

- Backend tests and PostgreSQL migration rehearsals pass with one Alembic head.
- Frontend lint, strict typecheck, unit/a11y/E2E/visual tests and production build pass.
- OpenAPI-generated TypeScript contracts have no drift.
- Core role journeys pass at 1440×900, 1024×768, and 390×844 in light and dark modes.
- Initial shell is at most 250 KB gzip; no route chunk exceeds its approved budget.
- Security verification covers auth, RBAC scope, idempotency, concurrency, secrets, CORS, headers, rate limits, and demo isolation.
- Readiness includes a database query; a failed release rolls back; backups restore into a clean PostgreSQL container.
