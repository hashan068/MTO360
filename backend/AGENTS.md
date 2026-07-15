# Backend contract

- Keep API, application, domain, and infrastructure concerns separated within each bounded context.
- Use `Decimal`/`NUMERIC` for money, quantities, rates, and measurements; use aware UTC timestamps.
- Posted journals, stock/cost movements, payroll postings, approvals, and traceability events are immutable. Correct through reversal or compensating events.
- Enforce permissions and organization/site/work-center/self scope in backend queries.
- Require idempotency for irreversible commands and `row_version`/ETag concurrency for editable records.
- Emit audit and outbox records in the same database transaction as the business change.
- Never use `create_all`, `stamp`, destructive data repair, swallowed migration exceptions, or SQLite as release authority.
- Return stable problem responses and do not expose SQL, secrets, stack traces, or internal identifiers.

Run before handoff:

```text
python -m compileall -q app
pytest -q
alembic heads
python scripts/export_openapi.py
```
