"""Versioned public schemas for platform and finance contracts."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PageMeta(BaseModel):
    total: int
    page: int
    page_size: int


class OrganizationCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Z0-9_-]+$")
    legal_name: str = Field(min_length=2, max_length=200)
    display_name: str = Field(min_length=2, max_length=200)
    base_currency_code: str = Field(min_length=3, max_length=3)
    timezone: str = Field(min_length=3, max_length=64)


class OrganizationUpdate(BaseModel):
    legal_name: str | None = Field(default=None, min_length=2, max_length=200)
    display_name: str | None = Field(default=None, min_length=2, max_length=200)
    base_currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    timezone: str | None = Field(default=None, min_length=3, max_length=64)

    @model_validator(mode="after")
    def at_least_one_change(self):
        if not self.model_fields_set:
            raise ValueError("At least one organization field must be supplied")
        return self


class OrganizationResponse(OrganizationCreate):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    row_version: int
    is_archived: bool


class OrganizationPage(PageMeta):
    items: list[OrganizationResponse]


class SiteCreate(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Z0-9_-]+$")
    name: str = Field(min_length=2, max_length=160)
    site_type: str = Field(default="plant", pattern=r"^(plant|warehouse|office|service)$")
    timezone: str = Field(min_length=3, max_length=64)


class SiteResponse(SiteCreate):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    organization_id: int
    row_version: int
    is_archived: bool


class JournalEntryCreate(BaseModel):
    account_id: int
    cost_center_id: int | None = None
    description: str | None = Field(default=None, max_length=240)
    debit: Decimal = Field(default=Decimal("0"), ge=0, max_digits=20, decimal_places=6)
    credit: Decimal = Field(default=Decimal("0"), ge=0, max_digits=20, decimal_places=6)

    @model_validator(mode="after")
    def exactly_one_side(self):
        if (self.debit == 0) == (self.credit == 0):
            raise ValueError("Exactly one of debit or credit must be positive")
        return self


class JournalCreate(BaseModel):
    organization_id: int
    fiscal_period_id: int
    journal_number: str = Field(min_length=2, max_length=48)
    journal_date: date
    source: str = Field(min_length=2, max_length=48)
    source_public_id: UUID | None = None
    description: str = Field(min_length=2, max_length=1000)
    currency_code: str = Field(min_length=3, max_length=3)
    exchange_rate: Decimal = Field(default=Decimal("1"), gt=0, max_digits=24, decimal_places=10)
    entries: list[JournalEntryCreate] = Field(min_length=2)

    @model_validator(mode="after")
    def balanced(self):
        debit = sum((entry.debit for entry in self.entries), Decimal("0"))
        credit = sum((entry.credit for entry in self.entries), Decimal("0"))
        if debit <= 0 or debit != credit:
            raise ValueError("Journal debits and credits must be positive and exactly balanced")
        return self


class JournalEntryResponse(JournalEntryCreate):
    model_config = ConfigDict(from_attributes=True)
    line_number: int


class JournalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    public_id: UUID
    journal_number: str
    journal_date: date
    description: str
    currency_code: str
    status: str
    row_version: int
    posted_at: datetime | None
    entries: list[JournalEntryResponse]
