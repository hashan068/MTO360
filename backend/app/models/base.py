"""
Base model class
"""
from datetime import UTC, datetime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import BigInteger, Boolean, DateTime, Integer, Uuid
from typing import Optional
from uuid import UUID, uuid4


class Base(DeclarativeBase):
    """Base class for all database models"""
    pass


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps"""
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=None,
        nullable=False,
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        server_default=None,
        nullable=True,
    )


class EnterpriseRecordMixin(TimestampMixin):
    """Common identity, concurrency and archival contract for ERP records."""

    public_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), default=uuid4, unique=True, index=True, nullable=False
    )
    row_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


BIGINT_PK = BigInteger().with_variant(Integer, "sqlite")

