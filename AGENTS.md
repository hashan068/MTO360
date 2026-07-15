# MTO360 engineering contract

MTO360 is a production ERP. Preserve auditability, financial balance, stock traceability, and user data before optimizing delivery speed.

## Required workflow

1. Read the nearest scoped `AGENTS.md` and the relevant domain requirements before editing.
2. Search for an existing model, service, permission, component, or migration before creating one.
3. Keep bounded contexts explicit. Cross-module writes go through application services and domain/outbox events.
4. Treat PostgreSQL and backend domain services as authoritative. Frontend visibility never replaces authorization.
5. Never package secrets, local databases, caches, backups, generated reports, or production data.
6. Use additive, reversible Alembic migrations. Rehearse empty-database and production-snapshot upgrades for releases.
7. Update requirements, architecture/data documentation, `task.md`, and `walkthrough.md` when behavior or operations change.

## Definition of done

- Backend: tests, migration checks, generated OpenAPI, authorization denial cases, audit/outbox behavior, and domain invariants pass.
- Frontend: lint, strict typecheck, unit/accessibility/E2E tests, production build, responsive layouts, both themes, and bundle budgets pass.
- High-impact commands require permission, reason where applicable, concurrency control, idempotency, audit evidence, and a non-optimistic UI.
- No placeholder/random/simplified production calculation, silent exception, destructive schema shortcut, or untracked contract drift remains.

## Repository skills

- Use `$build-ant-erp-ui` for frontend workflows.
- Use `$evolve-erp-domain` for schema and business-rule work.
- Use `$write-safe-migration` for Alembic changes.
- Use `$verify-erp-release` for release acceptance.
