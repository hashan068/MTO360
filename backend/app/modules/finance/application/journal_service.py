"""Transactional journal posting with double-entry invariants."""

from datetime import UTC, datetime
from decimal import Decimal
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.enterprise import AuditEvent, OutboxMessage
from app.models.finance import FiscalPeriod, Journal, LedgerAccount


class JournalInvariantError(ValueError):
    """Raised when a journal cannot legally be posted."""


async def post_journal(
    db: AsyncSession,
    *,
    journal_public_id: object,
    actor_id: int,
    request_id: str | None,
    expected_version: int | None = None,
) -> Journal:
    result = await db.execute(
        select(Journal)
        .where(Journal.public_id == journal_public_id)
        .options(selectinload(Journal.entries))
        .with_for_update()
    )
    journal = result.scalar_one_or_none()
    if journal is None:
        raise JournalInvariantError("Journal not found")
    if expected_version is not None and journal.row_version != expected_version:
        raise JournalInvariantError("Journal was changed by another user; reload before posting")
    if journal.status == "posted":
        return journal
    if journal.status != "draft":
        raise JournalInvariantError(f"Journal in {journal.status!r} status cannot be posted")

    period = await db.get(FiscalPeriod, journal.fiscal_period_id)
    if period is None or period.status != "open":
        raise JournalInvariantError("Journal fiscal period is not open")
    if not period.start_date <= journal.journal_date <= period.end_date:
        raise JournalInvariantError("Journal date is outside its fiscal period")
    if len(journal.entries) < 2:
        raise JournalInvariantError("A journal requires at least two entries")

    debit = sum((entry.debit for entry in journal.entries), Decimal("0"))
    credit = sum((entry.credit for entry in journal.entries), Decimal("0"))
    if debit <= 0 or debit != credit:
        raise JournalInvariantError("Journal debits and credits must be positive and exactly balanced")

    account_ids = {entry.account_id for entry in journal.entries}
    account_result = await db.execute(select(LedgerAccount).where(LedgerAccount.id.in_(account_ids)))
    accounts = {account.id: account for account in account_result.scalars()}
    if len(accounts) != len(account_ids) or any(not accounts[account_id].allow_posting for account_id in account_ids):
        raise JournalInvariantError("Every entry must reference an active posting account")

    now = datetime.now(UTC)
    journal.status = "posted"
    journal.posted_at = now
    journal.posted_by_id = actor_id
    journal.row_version += 1
    db.add(
        AuditEvent(
            occurred_at=now,
            actor_id=actor_id,
            action="finance.journal.posted",
            entity_type="journal",
            entity_public_id=str(journal.public_id),
            request_id=request_id,
            after={"status": "posted", "debit": str(debit), "credit": str(credit)},
        )
    )
    db.add(
        OutboxMessage(
            event_id=str(uuid4()),
            topic="finance.journal.posted",
            payload={"journal_id": str(journal.public_id), "organization_id": journal.organization_id},
            status="pending",
            attempts=0,
            available_at=now,
        )
    )
    await db.flush()
    return journal
