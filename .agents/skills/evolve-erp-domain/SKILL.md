---
name: evolve-erp-domain
description: Evolve MTO360 ERP domains, services, schemas, permissions, ledgers, state machines, APIs, and cross-module events. Use for CRM, sales, planning, manufacturing, inventory, procurement, quality, logistics, maintenance, finance, HR/payroll, reporting, administration, or audit changes.
---

# Evolve ERP Domain

1. Read `backend/AGENTS.md`, the relevant requirements, and [domain-invariants.md](references/domain-invariants.md).
2. Identify aggregate ownership, state transitions, permissions/scopes, accounting and stock effects, audit evidence, and external side effects.
3. Put invariants in the domain/application service, not the router or UI.
4. Use explicit module contracts and transactional outbox events for cross-context effects.
5. Use Decimal, UTC, public UUIDs, row versions, archival/reversal, and stable problem codes.
6. Add denial, duplicate/idempotency, concurrency, invalid-transition, ledger-reconciliation, and event tests.
7. Update API/schema/domain documentation and route migrations through `$write-safe-migration`.
