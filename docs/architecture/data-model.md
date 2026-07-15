# Canonical ERP data model

Identity is attached to `users` through `(identity_provider, external_subject)`. Existing accounts are deterministically `local`; Keycloak subjects use `oidc:mto360`. The pair is unique and email collisions are never automatically linked.

`attachments` owns immutable object metadata: linked entity type/public UUID, opaque MinIO key, original filename, content type, byte length, SHA-256, uploader, row version and archival state. Business tables never store MinIO credentials or public object URLs.

## Shared hierarchy

Organization → Site → Area/Work Center and Site → Warehouse → Bin. Permissions may scope a user to organization, site, warehouse, work center, or self.

Party represents a person or organization and may carry customer, supplier, employee, carrier, or contact roles. Item represents purchased, manufactured, service, non-stock, asset, or expense items. Item revisions hold effective-dated configurable specifications; legacy inverter attributes migrate into revision specifications.

## Data rules

- Internal keys are bigint; public API/integration/offline identifiers are UUID.
- Money and quantity use `NUMERIC(20,6)` or a documented stricter precision.
- Mutable master/document records carry `row_version` and archive state.
- Posted journal entries, stock movements, cost variances, payroll postings, audit events, and traceability events are append-only.
- Item/BOM/route/specification/quality-plan/employment revisions are effective-dated.
- Lot/serial transformations retain source, location, actor, time, reason, and parent-child lineage.

## Finance invariants

Journals require two or more lines, equal positive debit and credit totals, an open fiscal period containing the journal date, posting-enabled accounts, and a single currency/rate contract. Standard cost operations record actual material, labor, overhead, purchase-price, usage, and efficiency variances. External inventory reporting reconciles to permissible actual cost and lower-of-cost/NRV adjustments.
