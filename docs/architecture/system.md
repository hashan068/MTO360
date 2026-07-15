# MTO360 system architecture

## Runtime

```mermaid
flowchart LR
  Browser["React 19 / Ant Design 6 PWA"] -->|HTTPS| Nginx["Single frontend entrypoint"]
  Nginx -->|/api| API["FastAPI modular monolith"]
  Nginx -->|/auth| Keycloak["Keycloak 26.7.0"]
  Keycloak --> KeycloakDB[(Identity PostgreSQL)]
  API --> DB[(PostgreSQL)]
  API -->|same transaction| Outbox[(Outbox table)]
  Worker["Outbox and scheduled-job worker"] -->|SKIP LOCKED claims| Outbox
  API --> Object["Private MinIO documents"]
  Worker --> Object
  Worker --> Integrations["Email, webhooks, reports"]
```

The current deployment is pre-production. Only the loopback-bound frontend is reachable; an SSH tunnel or later Tailscale Serve supplies access. FastAPI, both PostgreSQL databases, Keycloak and MinIO remain on the Docker network. A future production/demo split must use different containers, databases, volumes, secrets, buckets, users, and backup policies.

## Bounded contexts

- Platform owns organization/site, master data, identity scopes, approvals, files, audit, idempotency, outbox, numbering, and integrations.
- CRM and Sales own parties-in-role, opportunities, RFQs, quotations, customer commitments, pricing, and returns.
- Planning, Inventory, Procurement, Manufacturing, Quality, Logistics, and Maintenance own operational execution and evidence.
- Finance owns periods, accounts, journals, AR/AP, assets, cost and variance postings. Workforce owns people, skills, time, leave, and payroll preparation.
- Reporting reads governed projections and never bypasses permission scopes.

Cross-context commands call application contracts. Side effects are emitted to the outbox in the committing transaction. Posted ledgers are corrected by reversal, never update/delete.
