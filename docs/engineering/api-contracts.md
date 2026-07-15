# API and error contract

New APIs live below `/api/v1`. Collections accept `page`, `page_size`, `search`, `sort_by`, `sort_order`, and resource filters and return `{ items, total, page, page_size }`.

Failures use `application/problem+json` with `type`, `title`, `status`, `detail`, `code`, `field_errors`, `request_id`, and `retryable`. Validation paths use dot notation such as `items.0.quantity`.

Irreversible commands require `Idempotency-Key`; reuse with a different canonical request hash returns 409. Editable resources return ETags derived from row version and require `If-Match` for conflicting updates. New external references use public UUIDs.

The frontend TypeScript schema is generated from FastAPI OpenAPI and CI fails on drift. Production does not expose OpenAPI or interactive docs.
