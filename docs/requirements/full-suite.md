# Full-suite requirements baseline

MTO360 serves a growing make-to-order manufacturer with one legal entity, multiple sites, up to 250 named/50 concurrent users, and approximately one million stock movements annually.

The suite covers CRM, RFQ/quotation/order management, demand and capacity planning, inventory, procurement, manufacturing execution, quality, logistics, maintenance, finance, workforce/payroll preparation, reporting, administration, audit, and integrations. The accounting/payroll core is international and does not claim jurisdiction-specific filing compliance.

All domains require explicit state machines, server authorization and scope, revision/effectivity where master data changes over time, stable validation/errors, concurrency protection, audit evidence, and reconciliation tests. Production and demo remain isolated. Offline PWA commands are restricted to approved operational capture; finance posting, approvals, payroll finalization, destructive adjustments, and administration always require online confirmation.
