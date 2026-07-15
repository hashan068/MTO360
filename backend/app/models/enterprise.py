"""Canonical multi-site ERP foundation models.

These tables are the shared language for every bounded context. Legacy sales,
inventory and manufacturing tables remain available during migration, but new
modules must reference this foundation rather than inventing local master data.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BIGINT_PK, Base, EnterpriseRecordMixin, TimestampMixin


class Organization(Base, EnterpriseRecordMixin):
    __tablename__ = "organizations"
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    legal_name: Mapped[str] = mapped_column(String(200), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    base_currency_code: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    sites: Mapped[list["Site"]] = relationship(back_populates="organization")


class Site(Base, EnterpriseRecordMixin):
    __tablename__ = "sites"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_site_org_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    site_type: Mapped[str] = mapped_column(String(32), nullable=False, default="plant")
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    organization: Mapped[Organization] = relationship(back_populates="sites")
    warehouses: Mapped[list["Warehouse"]] = relationship(back_populates="site")


class Warehouse(Base, EnterpriseRecordMixin):
    __tablename__ = "erp_warehouses"
    __table_args__ = (UniqueConstraint("site_id", "code", name="uq_warehouse_site_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    site_id: Mapped[int] = mapped_column(ForeignKey("sites.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    warehouse_type: Mapped[str] = mapped_column(String(32), nullable=False, default="stock")
    site: Mapped[Site] = relationship(back_populates="warehouses")
    bins: Mapped[list["WarehouseBin"]] = relationship(back_populates="warehouse")


class WarehouseBin(Base, EnterpriseRecordMixin):
    __tablename__ = "warehouse_bins"
    __table_args__ = (UniqueConstraint("warehouse_id", "code", name="uq_bin_warehouse_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    warehouse_id: Mapped[int] = mapped_column(ForeignKey("erp_warehouses.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    inventory_status: Mapped[str] = mapped_column(String(24), nullable=False, default="available")
    warehouse: Mapped[Warehouse] = relationship(back_populates="bins")


class CostCenter(Base, EnterpriseRecordMixin):
    __tablename__ = "cost_centers"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_cost_center_org_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("cost_centers.id"), nullable=True)


class Party(Base, EnterpriseRecordMixin):
    __tablename__ = "parties"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_party_org_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(48), nullable=False)
    party_type: Mapped[str] = mapped_column(String(16), nullable=False)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    legal_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(48), nullable=True)
    is_customer: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_supplier: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tax_registration: Mapped[str | None] = mapped_column(String(80), nullable=True)


class UnitOfMeasure(Base, EnterpriseRecordMixin):
    __tablename__ = "units_of_measure"
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    dimension: Mapped[str] = mapped_column(String(32), nullable=False)
    decimal_places: Mapped[int] = mapped_column(Integer, default=3, nullable=False)


class Item(Base, EnterpriseRecordMixin):
    __tablename__ = "items"
    __table_args__ = (
        UniqueConstraint("organization_id", "code", name="uq_item_org_code"),
        CheckConstraint("standard_cost >= 0", name="ck_item_standard_cost_nonnegative"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    item_type: Mapped[str] = mapped_column(String(24), nullable=False)
    base_uom_id: Mapped[int] = mapped_column(ForeignKey("units_of_measure.id"), nullable=False)
    tracking_policy: Mapped[str] = mapped_column(String(16), nullable=False, default="none")
    lifecycle_status: Mapped[str] = mapped_column(String(24), nullable=False, default="draft")
    standard_cost: Mapped[Decimal] = mapped_column(Numeric(20, 6), default=Decimal("0"), nullable=False)
    cost_currency_code: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    current_revision_id: Mapped[int | None] = mapped_column(ForeignKey("item_revisions.id", use_alter=True), nullable=True)
    revisions: Mapped[list["ItemRevision"]] = relationship(
        foreign_keys="ItemRevision.item_id", back_populates="item", cascade="all, delete-orphan"
    )


class ItemRevision(Base, TimestampMixin):
    __tablename__ = "item_revisions"
    __table_args__ = (
        UniqueConstraint("item_id", "revision", name="uq_item_revision"),
        CheckConstraint("effective_to IS NULL OR effective_to > effective_from", name="ck_item_revision_effectivity"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    item_id: Mapped[int] = mapped_column(ForeignKey("items.id", ondelete="CASCADE"), nullable=False)
    revision: Mapped[str] = mapped_column(String(24), nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    specification_schema_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    specifications: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    item: Mapped[Item] = relationship(foreign_keys=[item_id], back_populates="revisions")


class Currency(Base, TimestampMixin):
    __tablename__ = "currencies"
    code: Mapped[str] = mapped_column(String(3), primary_key=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    symbol: Mapped[str] = mapped_column(String(8), nullable=False)
    decimal_places: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ExchangeRate(Base, TimestampMixin):
    __tablename__ = "exchange_rates"
    __table_args__ = (UniqueConstraint("base_currency", "quote_currency", "rate_date", name="uq_exchange_rate_day"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    base_currency: Mapped[str] = mapped_column(ForeignKey("currencies.code"), nullable=False)
    quote_currency: Mapped[str] = mapped_column(ForeignKey("currencies.code"), nullable=False)
    rate_date: Mapped[date] = mapped_column(Date, nullable=False)
    rate: Mapped[Decimal] = mapped_column(Numeric(24, 10), nullable=False)
    source: Mapped[str] = mapped_column(String(80), nullable=False)


class ApprovalPolicy(Base, EnterpriseRecordMixin):
    __tablename__ = "approval_policies"
    __table_args__ = (UniqueConstraint("organization_id", "code", name="uq_approval_policy_org_code"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    organization_id: Mapped[int] = mapped_column(ForeignKey("organizations.id"), nullable=False)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    conditions: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    steps: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class ApprovalInstance(Base, EnterpriseRecordMixin):
    __tablename__ = "approval_instances"
    __table_args__ = (UniqueConstraint("document_type", "document_public_id", "revision", name="uq_document_approval_revision"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    policy_id: Mapped[int] = mapped_column(ForeignKey("approval_policies.id"), nullable=False)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    document_public_id: Mapped[str] = mapped_column(String(36), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")
    current_step: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    requested_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Attachment(Base, EnterpriseRecordMixin):
    """Metadata for an immutable object stored outside PostgreSQL."""

    __tablename__ = "attachments"
    __table_args__ = (
        Index("ix_attachment_entity", "entity_type", "entity_public_id", "created_at"),
        UniqueConstraint("object_key", name="uq_attachment_object_key"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_public_id: Mapped[str] = mapped_column(String(36), nullable=False)
    object_key: Mapped[str] = mapped_column(String(512), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(160), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BIGINT_PK, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ready")
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    __table_args__ = (
        Index("ix_audit_entity", "entity_type", "entity_public_id", "occurred_at"),
        Index("ix_audit_request_id", "request_id"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_public_id: Mapped[str] = mapped_column(String(36), nullable=False)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    before: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    after: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)


class OutboxMessage(Base, TimestampMixin):
    __tablename__ = "outbox_messages"
    __table_args__ = (
        Index("ix_outbox_claim", "status", "available_at", "created_at"),
        UniqueConstraint("event_id", name="uq_outbox_event_id"),
    )
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(36), nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    available_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    locked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_by: Mapped[str | None] = mapped_column(String(120), nullable=True)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class IdempotencyRecord(Base, TimestampMixin):
    __tablename__ = "idempotency_records"
    __table_args__ = (UniqueConstraint("actor_id", "scope", "idempotency_key", name="uq_idempotency_actor_scope_key"),)
    id: Mapped[int] = mapped_column(BIGINT_PK, primary_key=True, autoincrement=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    scope: Mapped[str] = mapped_column(String(120), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    response_body: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
