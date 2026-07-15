from datetime import date
from decimal import Decimal

import pytest

from app.models.enterprise import Currency, Organization
from app.models.finance import FiscalPeriod, Journal, JournalEntry, LedgerAccount
from app.models.user import User
from app.modules.finance.application.journal_service import JournalInvariantError, post_journal


async def _journal_fixture(db_session, *, balanced: bool = True, period_status: str = "open"):
    user = User(username="finance-user", email="finance@example.com", password_hash="test", is_active=True)
    currency = Currency(code="USD", name="US Dollar", symbol="$", decimal_places=2)
    organization = Organization(code="ORG", legal_name="Example Manufacturing", display_name="Example", base_currency_code="USD", timezone="UTC")
    db_session.add_all([user, currency, organization])
    await db_session.flush()
    period = FiscalPeriod(organization_id=organization.id, code="2026-07", name="July 2026", start_date=date(2026, 7, 1), end_date=date(2026, 7, 31), status=period_status)
    cash = LedgerAccount(organization_id=organization.id, code="1000", name="Cash", account_type="asset", normal_balance="debit")
    revenue = LedgerAccount(organization_id=organization.id, code="4000", name="Revenue", account_type="revenue", normal_balance="credit")
    db_session.add_all([period, cash, revenue])
    await db_session.flush()
    journal = Journal(
        organization_id=organization.id,
        fiscal_period_id=period.id,
        journal_number="GJ-0001",
        journal_date=date(2026, 7, 15),
        source="manual",
        description="Balanced test journal",
        currency_code="USD",
        exchange_rate=Decimal("1"),
        entries=[
            JournalEntry(line_number=1, account_id=cash.id, debit=Decimal("125.50"), credit=Decimal("0"), dimensions={}),
            JournalEntry(line_number=2, account_id=revenue.id, debit=Decimal("0"), credit=Decimal("125.50" if balanced else "100"), dimensions={}),
        ],
    )
    db_session.add(journal)
    await db_session.flush()
    return journal, user


@pytest.mark.asyncio
async def test_posts_balanced_journal_and_emits_audit_and_outbox(db_session):
    from sqlalchemy import func, select
    from app.models.enterprise import AuditEvent, OutboxMessage

    journal, user = await _journal_fixture(db_session)
    posted = await post_journal(db_session, journal_public_id=journal.public_id, actor_id=user.id, request_id="req-test")

    assert posted.status == "posted"
    assert posted.posted_by_id == user.id
    assert posted.row_version == 2
    assert await db_session.scalar(select(func.count()).select_from(AuditEvent)) == 1
    assert await db_session.scalar(select(func.count()).select_from(OutboxMessage)) == 1


@pytest.mark.asyncio
async def test_rejects_unbalanced_journal(db_session):
    journal, user = await _journal_fixture(db_session, balanced=False)
    with pytest.raises(JournalInvariantError, match="exactly balanced"):
        await post_journal(db_session, journal_public_id=journal.public_id, actor_id=user.id, request_id=None)


@pytest.mark.asyncio
async def test_rejects_posting_into_closed_period(db_session):
    journal, user = await _journal_fixture(db_session, period_status="closed")
    with pytest.raises(JournalInvariantError, match="not open"):
        await post_journal(db_session, journal_public_id=journal.public_id, actor_id=user.id, request_id=None)


@pytest.mark.asyncio
async def test_rejects_stale_journal_version(db_session):
    journal, user = await _journal_fixture(db_session)
    with pytest.raises(JournalInvariantError, match="changed by another user"):
        await post_journal(
            db_session,
            journal_public_id=journal.public_id,
            actor_id=user.id,
            request_id=None,
            expected_version=journal.row_version + 1,
        )
