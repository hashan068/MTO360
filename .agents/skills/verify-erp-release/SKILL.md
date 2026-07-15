---
name: verify-erp-release
description: Verify MTO360 release readiness across backend, frontend, migrations, security, accessibility, performance, backups, demo isolation, deployment health, and rollback. Use before cutover, after material changes, and for production acceptance evidence.
---

# Verify ERP Release

1. Read [release-gates.md](references/release-gates.md) and `walkthrough.md`.
2. Verify repository inputs contain no secrets, local databases, caches, backups, or generated reports.
3. Run backend, frontend, contract, migration, E2E, accessibility, bundle, and load gates.
4. Rehearse production-snapshot migration, backup restore, failed-readiness rollback, and demo reset.
5. Verify public scans cannot reach PostgreSQL, FastAPI, docs, or private production UI.
6. Reconcile stock, cost, journals, payroll postings, document counts, permissions, and audit/outbox state.
7. Update `task.md` and `walkthrough.md` with exact commands, versions, counts, timings, and unresolved blockers.
