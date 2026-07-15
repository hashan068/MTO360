"""Immutable double-entry accounting and standard-cost ledger models."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BIGINT_PK, Base, EnterpriseRecordMixin, TimestampMixin


class FiscalPeriod(Base, EnterpriseRecordMixin):
    __tablename__ = "fiscal_periods"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_fiscal_period_org_code"),
        CheckConstraint("end_date >= start_date", name="ck_fiscal_period_dates"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(16), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)


class LedgerAccount(Base, EnterpriseRecordMixin):
    __tablename__ = "ledger_accounts"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_ledger_account_org_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    account_type: Mapped[str] = mapped_column(String(24), nullable=False)
    normal_balance: Mapped[str] = mapped_column(String(8), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("ledger_accounts.id"), nullable=True)
    allow_posting: Mapped[bool] = mapped_column(default=True, nullable=False)


class Journal(Base, EnterpriseRecordMixin):
    __tablename__ = "journals"
    __table_args__ = (
        UniqueConstraint("organization_id", "journal_number", name="uq_journal_org_number"),
        Index("ix_journal_period_status", "fiscal_period_id", "status"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    fiscal_period_id: Mapped[int] = mapped_column(ForeignKey("fiscal_periods.id"), nullable=False)
    journal_number: Mapped[str] = mapped_column(String(48), nullable=False)
    journal_date: Mapped[date] = mapped_column(Date, nullable=False)
    source: Mapped[str] = mapped_column(String(48), nullable=False)
    source_public_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"), nullable=False)
    exchange_rate: Mapped[Decimal] = mapped_column(Numeric(24, 10), default=Decimal("1"), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    posted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    posted_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    reversal_of_id: Mapped[int | None] = mapped_column(ForeignKey("journals.id"), nullable=True)
    entries: Mapped[list["JournalEntry"]] = relationship(back_populates="journal", cascade="all, delete-orphan")


class JournalEntry(Base, TimestampMixin):
    __tablename__ = "journal_entries"
    __table_args__ = (
        CheckConstraint("debit >= 0 AND credit >= 0", name="ck_journal_entry_nonnegative"),
        CheckConstraint("(debit = 0) <> (credit = 0)", name="ck_journal_entry_one_side"),
        Index("ix_journal_entry_account", "account_id", "journal_id"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    journal_id: Mapped[int] = mapped_column(ForeignKey("journals.id", ondelete="CASCADE"), nullable=False)
    line_number: Mapped[int] = mapped_column(nullable=False)
    account_id: Mapped[int] = mapped_column(ForeignKey("ledger_accounts.id"), nullable=False)
    cost_center_id: Mapped[int | None] = mapped_column(ForeignKey("cost_centers.id"), nullable=True)
    description: Mapped[str | None] = mapped_column(String(240), nullable=True)
    debit: Mapped[Decimal] = mapped_column(Numeric(20, 6), default=Decimal("0"), nullable=False)
    credit: Mapped[Decimal] = mapped_column(Numeric(20, 6), default=Decimal("0"), nullable=False)
    dimensions: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    journal: Mapped[Journal] = relationship(back_populates="entries")


class StockMovement(Base):
    """Append-only quantity and standard-cost movement."""

    __tablename__ = "stock_movements"
    __table_args__ = (
        CheckConstraint("quantity <> 0", name="ck_stock_movement_nonzero"),
        CheckConstraint("standard_unit_cost >= 0", name="ck_stock_movement_cost_nonnegative"),
        UniqueConstraint("source_type", "source_public_id", "source_line", name="uq_stock_source_line"),
        Index("ix_stock_item_location_time", "item_id", "warehouse_id", "occurred_at"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("erp_warehouses.id"), nullable=False)
    bin_id: Mapped[int | None] = mapped_column(ForeignKey("warehouse_bins.id"), nullable=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id"), nullable=False)
    lot_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    serial_code: Mapped[str | None] = mapped_column(String(120), nullable=True)
    inventory_status: Mapped[str] = mapped_column(String(24), nullable=False, default="available")
    movement_type: Mapped[str] = mapped_column(String(32), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(20, 6), nullable=False)
    standard_unit_cost: Mapped[Decimal] = mapped_column(Numeric(20, 6), nullable=False)
    actual_unit_cost: Mapped[Decimal | None] = mapped_column(Numeric(20, 6), nullable=True)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_public_id: Mapped[str] = mapped_column(String(36), nullable=False)
    source_line: Mapped[int] = mapped_column(nullable=False, default=1)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    reason_code: Mapped[str | None] = mapped_column(String(48), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class CostVariance(Base):
    __tablename__ = "cost_variances"
    __table_args__ = (Index("ix_cost_variance_source", "source_type", "source_public_id"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    item_id: Mapped[int | None] = mapped_column(ForeignKey("items.id"), nullable=True)
    variance_type: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(20, 6), nullable=False)
    currency_code: Mapped[str] = mapped_column(ForeignKey("currencies.code"), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_public_id: Mapped[str] = mapped_column(String(36), nullable=False)
    calculation: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    journal_id: Mapped[int | None] = mapped_column(ForeignKey("journals.id"), nullable=True)
