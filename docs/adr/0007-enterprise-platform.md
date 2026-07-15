# ADR 0007: Multi-site modular ERP platform

Status: Accepted — 2026-07-15

## Decision

Build one legal organization with multiple sites, warehouses, bins, work centers, departments, and cost centers as a FastAPI/PostgreSQL modular monolith. Bounded contexts own their tables and application services. Cross-context effects use explicit contracts and transactional outbox events handled by a separate worker container.

New externally referenced ERP records use immutable UUID public identifiers while internal joins retain integer/bigint keys. Mutable records use row versions; transactional ledgers are append-only. Money, quantity, rates, and measurements use `NUMERIC`/`Decimal`; timestamps are UTC.

## Consequences

Direct cross-module writes, public integer IDs in new APIs, binary floats, naive timestamps, and side effects before commit are prohibited. PostgreSQL full-text/trigram search remains sufficient for the selected scale.
