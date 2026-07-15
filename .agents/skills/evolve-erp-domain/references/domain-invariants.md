# Non-negotiable domain invariants

- Journals contain at least two lines, have exactly equal positive debit/credit totals, and post only to open periods and posting accounts.
- Stock and cost ledgers are append-only; adjustments require reason, actor, source, idempotency, and audit correlation.
- Approved/posted documents are immutable; changes create revisions, reversals, or explicit reopen transitions.
- BOMs, routes, item specifications, prices, employment terms, and quality plans are revisioned and effective-dated.
- Lot/serial events retain who, what, where, when, why, source document, and parent/child transformation lineage.
- Approval lifecycle states are coded invariants; policies configure approvers, thresholds, delegation, and escalation only.
- Organization/site/work-center/self scope is enforced server-side on both reads and commands.
