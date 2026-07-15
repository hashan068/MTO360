# ADR 0005: Alembic-only releases with a legacy empty-database bridge

Status: Accepted — 2026-07-14

## Context

The prototype used SQLAlchemy `create_all` and stamped the Alembic head. Historical migrations therefore start with ALTER operations and cannot initialize an empty database.

## Decision

All runtime bootstrapping now uses `alembic upgrade head`. The first historical migration detects a truly empty database and creates the current mapped baseline once on that Alembic connection; remaining historical revisions then no-op for that one bootstrap. Existing databases execute the incremental chain normally. Every future schema change must be a conventional, reviewable Alembic migration.

Release validation rehearses both an empty database and an upgraded production snapshot. PostgreSQL, not SQLite alone, is the release authority.

## Consequences

The bridge is compatibility debt retained for the stamped prototype lineage; it must not be copied into future migrations. Snapshot upgrade and restore drills are release gates.
