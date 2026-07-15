# MTO360 Ant Design 6 ERP Release Checklist

Updated: 2026-07-15

This checklist is the authoritative delivery status for the coordinated Ant Design 6 ERP cutover. A checked item means implemented and locally verified; it does not mean deployed unless the item explicitly says so. The production incident history remains documented in `walkthrough.md`.

## Gate 1 — Safeguard and green baselines

- [x] Preserve the existing dirty worktree and create the recoverable `codex/ant-erp-major` branch without resetting user changes.
- [x] Pin `antd@6.5.1` and `@ant-design/icons@6.3.2`.
- [x] Restore zero-warning ESLint 9, strict TypeScript, Vitest, accessibility and production-build commands.
- [x] Verify 68 backend tests, 44 frontend tests, ESLint, TypeScript, deterministic OpenAPI drift detection and the budget-enforced Vite production build locally.
- [x] Keep Nginx `index.html` uncached and return 404—not SPA HTML—for missing hashed assets.
- [x] Record and deploy immutable private pre-production revisions through `d5cded49f9e6`; preserve `0c0823cb16b8`, `a1008f04ba1f`, `25fdd8e6647a` and the legacy `/root/mto360` release as rollback targets.
- [x] Remove 179 tracked caches/local-database artifacts from the Git index without deleting the user's local copies; ignore and export-ignore them, and make deployment fail closed if any return.

## Gate 2 — Requirements and repository governance

- [x] Add root, frontend and backend `AGENTS.md` policies for protected data, module boundaries, migrations, transactions, UI patterns and required checks.
- [x] Add and officially validate repository skills: `build-ant-erp-ui`, `evolve-erp-domain`, `write-safe-migration`, and `verify-erp-release`.
- [x] Add system architecture, data model, frontend/API engineering standards and full-suite requirements documents.
- [x] Supersede the shadcn design ADR with the Ant Design 6 ADR while retaining history.
- [x] Add an ADR for the enterprise platform, immutable ledgers and transactional outbox.
- [ ] Complete per-domain state machines, permission matrix, reporting catalogue, failure modes and field-level data dictionary.
- [ ] Add current and target ERDs plus a production-field migration/reconciliation map.

## Gate 3 — Shared ERP backend foundation

- [x] Add canonical organization, site, warehouse/bin, cost center, party, UOM, item/revision, currency/rate, approval, audit, outbox and idempotency models.
- [x] Add UUID public identifiers, `row_version`, archival state, Decimal columns and UTC-aware timestamps to the new enterprise records.
- [x] Add fiscal periods, ledger accounts, balanced journals/entries, immutable stock movements and cost variances.
- [x] Enforce append-only audit/stock/cost ledgers and posted-journal immutability with PostgreSQL triggers; prove direct audit tampering is rejected.
- [x] Enforce balanced journal posting, open-period checks, posting-account checks, audit capture and transactional outbox creation in the application service.
- [x] Add request-scoped `application/problem+json` errors with stable codes and nested field errors.
- [x] Add `/api/v1/platform` and `/api/v1/finance` contracts plus canonical permissions.
- [x] Add a dedicated outbox worker to development, production and demo Compose topologies using `FOR UPDATE SKIP LOCKED` and retry/backoff.
- [x] Add and verify an explicit `enterprise_foundation` Alembic revision; one migration head is present.
- [x] Add finance and idempotency service tests.
- [x] Remove the legacy runtime `create_all + stamp` bridge; install a frozen, hash-checked 132-statement PostgreSQL baseline from the first Alembic revision.
- [ ] Rehearse production-clone, seeded-demo and PITR/rollback migrations and reconcile counts, balances and links. (Empty PostgreSQL 13 and the deployed 48-table snapshot upgrade are proven at `identity_attachments`, 72 tables, 149 foreign keys and active immutability guards; seeded-demo and PITR remain.)
- [x] Implement private S3-compatible document upload/list/download/archive contracts with content validation, SHA-256 evidence, entity permission checks, audit/outbox records and MinIO readiness.
- [ ] Complete approval execution, governed reporting datasets, webhook delivery, scheduled jobs and integration credential references end to end.

## Gate 4 — Ant Design frontend foundation

- [x] Replace the fake compatibility implementation with real Ant Design 6 components and icons, then remove the pass-through Ant compatibility barrels in favor of direct package imports.
- [x] Add `ConfigProvider` semantic tokens, light/dark/system themes and compact/comfortable density preferences.
- [x] Rebuild login, application shell, header, responsive navigation and account controls with Ant components and CSS Modules.
- [x] Make the Keycloak organization login and separate local break-glass login unmistakable; cover the distinction with an accessibility test and verify the corrected login chunk live.
- [x] Keep TanStack Query for server state, Zod for validation and Zustand for durable UI preferences.
- [x] Add Zod-to-Ant and backend-problem-to-Ant nested field error adapters.
- [x] Fix Ant 6 `Steps` API usage and responsive-test browser observers.
- [x] Verify the shared Ant Form/List and Table contracts with component tests.
- [x] Migrate the remaining Lucide, Sonner and shadcn component consumers to native Ant APIs and remove their packages.
- [x] Remove Tailwind/shadcn metadata and build tooling plus Base UI/CVA/RHF/TanStack Table/Lucide/Sonner packages; preserve legacy layouts through an owned 8.92 KB CSS layer with no runtime or compiler dependency.
- [ ] Convert the remaining legacy layout vocabulary to per-module CSS Modules as each domain screen is rebuilt.
- [ ] Add production-grade `ErpTable`, `ErpForm`, line editor, saved views, document workspace, approval/audit, traceability and exception patterns.
- [ ] Externalize English messages and add locale/currency/timezone format providers.
- [x] Lazy-load authenticated shell boundaries, keep the initial shell at 199.88 KiB gzip after Keycloak integration and enforce the 250 KiB budget after every production build.

## Gate 5 — Commercial lifecycle

- [x] Preserve the authenticated RFQ, quotation, sales-order and lifecycle behavior from the deployed baseline.
- [x] Prevent unauthorized background notification/persona queries and coordinate refresh through the shared client.
- [x] Verify the complete seeded sales-persona Order Workspace journey at 1440×900, 1024×768 and 390×844 with no serious axe findings or horizontal overflow.
- [ ] Complete CRM leads, opportunities, activities, communications, complaints and forecast workflows.
- [ ] Complete pricing/contracts, sales revisions/holds/allocations, shipment readiness, invoices, returns and credit notes.
- [ ] Rebuild the entire CRM → RFQ → quotation → sales order workflow with native Ant ERP patterns and `/api/v1` contracts.

## Gate 6 — Operational and financial suites

- [ ] Complete planning/MPS/MRP, reservations, shortages, finite capacity and planning exceptions.
- [ ] Complete immutable inventory movements, valuation, counts, quarantine and lot/serial genealogy.
- [ ] Complete procurement sourcing, approvals, receipts/returns, scorecards and three-way matching.
- [ ] Complete manufacturing effectivity, WIP, issues/returns, substitutions, scrap/rework, co-products and variances.
- [ ] Complete quality specifications, sampling, results, calibration, audits, supplier/customer quality and controlled revisions.
- [ ] Complete logistics, maintenance, finance/AR/AP/assets/banking/budgets and international HR/payroll core.
- [ ] Complete governed reporting, scheduled exports, administration and cross-module postings.
- [ ] Prove all stock, cost, accounting and payroll reconciliation invariants with property and PostgreSQL integration tests.

## Gate 7 — Resilience, PWA and operations

- [x] Keep PostgreSQL and FastAPI off production host ports in the hardened Compose topology.
- [x] Retain private HTTPS/Tailscale, exact-origin CORS, security headers, request IDs, readiness/liveness, log rotation, versioned releases, rollback and backup scripts.
- [x] Retain isolated deterministic demo mode and five constrained personas.
- [x] Add Keycloak OIDC authorization-code/S256 PKCE, issuer/audience/signature verification, allowlisted group mapping, audited provisioning and tested local break-glass administration.
- [x] Complete live owner provisioning: require Keycloak 26's `basic` subject scope, reconcile the canonical authorization catalog during every release, retain the OIDC login after callback failures, rotate the exposed bootstrap credential and prove `/api/auth/me` returns `Administrator` with all 69 permissions.
- [x] Rehearse the private Keycloak 26.7.0/PostgreSQL 17/MinIO stack in Docker: prove realm import, exact origins, PKCE-only public client, group/audience mappers, service readiness and zero host-published infrastructure ports.
- [ ] Add the restricted offline-command store, conflict UI and service-worker/PWA test suite.
- [ ] Add metrics, traces, alert rules and measured growing-SME load tests.
- [ ] Configure and prove continuous WAL archiving for RPO 15 minutes and full restore within RTO 2 hours.
- [ ] Complete owner-authorized Tailscale cutover, secret rotation and recorded production restore drill.

## Gate 8 — Final cutover acceptance

- [x] No Tailwind, shadcn/Base UI, Lucide, Sonner, RHF, TanStack Table or Ant compatibility layer remains in the frontend product or dependency graph.
- [ ] No placeholder/random/simplified production calculation or unresolved domain TODO remains.
- [x] OpenAPI-generated TypeScript contracts are current and deterministically drift-gated.
- [ ] Core journeys pass every persona, viewport, theme, keyboard and WCAG 2.2 AA gate. (Five persona launch contracts and the sales lifecycle pass at all target viewports; full-suite workflows do not exist yet.)
- [ ] Authentication produces no retry storms or unauthorized background queries.
- [x] Migration from the deployed `rename_proc_rfq_enums` schema and restoration from the verified custom-format backup are proven with identical pre-existing table row-count hashes.
- [ ] A recent production clone passes cutover reconciliation and rollback rehearsal.
- [ ] Only then perform the single production cutover and update `walkthrough.md` with immutable release evidence.
