# Migration contract

- PostgreSQL is authoritative; SQLite tests are supplementary.
- One revision and one schema responsibility per migration where practical.
- Backfills must be deterministic, restartable, bounded, and followed by explicit validation queries.
- Do not add a non-null column without a safe default/backfill sequence.
- Do not rewrite large tables during normal request traffic without a measured lock plan.
- Data conversions must preserve entity counts, document totals, stock/cost balances, journal balance, and traceability links.
- A production release takes a verified backup before migration and runs migrations once.
