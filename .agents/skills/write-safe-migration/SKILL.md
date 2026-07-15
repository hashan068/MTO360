---
name: write-safe-migration
description: Create, review, and rehearse MTO360 Alembic migrations for PostgreSQL schema or data changes. Use when adding tables, constraints, indexes, enums, data conversions, public identifiers, or changing nullability and relationships.
---

# Write Safe Migration

1. Read `backend/AGENTS.md` and [migration-contract.md](references/migration-contract.md).
2. Confirm one Alembic head and inspect production data shapes before writing operations.
3. Use expand → backfill → validate → constrain → contract. Preserve rollback or document PITR-only boundaries.
4. Name constraints and indexes deterministically; use concurrent indexes in a separately managed non-transactional step when required.
5. Never swallow exceptions, delete invalid rows, fabricate foreign keys, or invoke ORM `create_all`/Alembic `stamp`.
6. Rehearse empty PostgreSQL, production-snapshot upgrade, downgrade/PITR, and metadata drift.
7. Record counts, reconciliation queries, duration, locks, disk requirements, and rollback evidence.
