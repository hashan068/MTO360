"""Add canonical multi-site ERP foundation and immutable ledgers.

Revision ID: enterprise_foundation
Revises: add_user_invitations
Create Date: 2026-07-15 00:01:00
"""

from alembic import op
import sqlalchemy as sa
from app.config.migrations import skip_incremental_migration

revision = "enterprise_foundation"
down_revision = "add_user_invitations"
branch_labels = None
depends_on = None


def _record_columns():
    return [
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("row_version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("is_archived", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("public_id"),
    ]


def _timestamps():
    return [
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    ]


def upgrade() -> None:
    if skip_incremental_migration(op.get_bind()):
        return
    op.create_table(
        "organizations", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(32), nullable=False), sa.Column("legal_name", sa.String(200), nullable=False),
        sa.Column("display_name", sa.String(200), nullable=False), sa.Column("base_currency_code", sa.String(3), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False), *_record_columns(), sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("code"),
    )
    op.create_index("ix_organizations_public_id", "organizations", ["public_id"], unique=True)
    op.create_table(
        "sites", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("site_type", sa.String(32), nullable=False),
        sa.Column("timezone", sa.String(64), nullable=False), *_record_columns(), sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("organization_id", "code", name="uq_site_org_code"),
    )
    op.create_index("ix_sites_public_id", "sites", ["public_id"], unique=True)
    op.create_table(
        "erp_warehouses", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("site_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("warehouse_type", sa.String(32), nullable=False),
        *_record_columns(), sa.ForeignKeyConstraint(["site_id"], ["sites.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("site_id", "code", name="uq_warehouse_site_code"),
    )
    op.create_index("ix_erp_warehouses_public_id", "erp_warehouses", ["public_id"], unique=True)
    op.create_table(
        "warehouse_bins", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("warehouse_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(48), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("inventory_status", sa.String(24), nullable=False),
        *_record_columns(), sa.ForeignKeyConstraint(["warehouse_id"], ["erp_warehouses.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("warehouse_id", "code", name="uq_bin_warehouse_code"),
    )
    op.create_index("ix_warehouse_bins_public_id", "warehouse_bins", ["public_id"], unique=True)
    op.create_table(
        "cost_centers", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("parent_id", sa.BigInteger(), nullable=True),
        *_record_columns(), sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]),
        sa.ForeignKeyConstraint(["parent_id"], ["cost_centers.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "code", name="uq_cost_center_org_code"),
    )
    op.create_index("ix_cost_centers_public_id", "cost_centers", ["public_id"], unique=True)
    op.create_table(
        "parties", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(48), nullable=False),
        sa.Column("party_type", sa.String(16), nullable=False), sa.Column("display_name", sa.String(200), nullable=False),
        sa.Column("legal_name", sa.String(200), nullable=True), sa.Column("email", sa.String(255), nullable=True),
        sa.Column("phone", sa.String(48), nullable=True), sa.Column("is_customer", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("is_supplier", sa.Boolean(), server_default=sa.false(), nullable=False), sa.Column("tax_registration", sa.String(80), nullable=True),
        *_record_columns(), sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "code", name="uq_party_org_code"),
    )
    op.create_index("ix_parties_public_id", "parties", ["public_id"], unique=True)
    op.create_table(
        "units_of_measure", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(16), nullable=False), sa.Column("name", sa.String(80), nullable=False),
        sa.Column("dimension", sa.String(32), nullable=False), sa.Column("decimal_places", sa.Integer(), nullable=False),
        *_record_columns(), sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("code"),
    )
    op.create_index("ix_units_of_measure_public_id", "units_of_measure", ["public_id"], unique=True)
    op.create_table(
        "items", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(64), nullable=False),
        sa.Column("name", sa.String(200), nullable=False), sa.Column("item_type", sa.String(24), nullable=False),
        sa.Column("base_uom_id", sa.BigInteger(), nullable=False), sa.Column("tracking_policy", sa.String(16), nullable=False),
        sa.Column("lifecycle_status", sa.String(24), nullable=False), sa.Column("standard_cost", sa.Numeric(20, 6), nullable=False),
        sa.Column("cost_currency_code", sa.String(3), nullable=False), sa.Column("current_revision_id", sa.BigInteger(), nullable=True),
        *_record_columns(), sa.CheckConstraint("standard_cost >= 0", name="ck_item_standard_cost_nonnegative"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.ForeignKeyConstraint(["base_uom_id"], ["units_of_measure.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("organization_id", "code", name="uq_item_org_code"),
    )
    op.create_index("ix_items_public_id", "items", ["public_id"], unique=True)
    op.create_table(
        "item_revisions", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("item_id", sa.BigInteger(), nullable=False), sa.Column("revision", sa.String(24), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False), sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column("specification_schema_version", sa.Integer(), nullable=False), sa.Column("specifications", sa.JSON(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True), sa.Column("approved_by_id", sa.Integer(), nullable=True),
        *_timestamps(), sa.CheckConstraint("effective_to IS NULL OR effective_to > effective_from", name="ck_item_revision_effectivity"),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"], ondelete="CASCADE"), sa.ForeignKeyConstraint(["approved_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("item_id", "revision", name="uq_item_revision"),
    )
    op.create_foreign_key("fk_items_current_revision", "items", "item_revisions", ["current_revision_id"], ["id"], use_alter=True)
    op.create_table(
        "currencies", sa.Column("code", sa.String(3), nullable=False), sa.Column("name", sa.String(80), nullable=False),
        sa.Column("symbol", sa.String(8), nullable=False), sa.Column("decimal_places", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False), *_timestamps(), sa.PrimaryKeyConstraint("code"),
    )
    op.create_table(
        "exchange_rates", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("base_currency", sa.String(3), nullable=False), sa.Column("quote_currency", sa.String(3), nullable=False),
        sa.Column("rate_date", sa.Date(), nullable=False), sa.Column("rate", sa.Numeric(24, 10), nullable=False),
        sa.Column("source", sa.String(80), nullable=False), *_timestamps(),
        sa.ForeignKeyConstraint(["base_currency"], ["currencies.code"]), sa.ForeignKeyConstraint(["quote_currency"], ["currencies.code"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("base_currency", "quote_currency", "rate_date", name="uq_exchange_rate_day"),
    )
    op.create_table(
        "approval_policies", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(64), nullable=False),
        sa.Column("document_type", sa.String(64), nullable=False), sa.Column("conditions", sa.JSON(), nullable=False),
        sa.Column("steps", sa.JSON(), nullable=False), sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        *_record_columns(), sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "code", name="uq_approval_policy_org_code"),
    )
    op.create_index("ix_approval_policies_public_id", "approval_policies", ["public_id"], unique=True)
    op.create_table(
        "approval_instances", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("policy_id", sa.BigInteger(), nullable=False), sa.Column("document_type", sa.String(64), nullable=False),
        sa.Column("document_public_id", sa.String(36), nullable=False), sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(24), nullable=False), sa.Column("current_step", sa.Integer(), nullable=False),
        sa.Column("requested_by_id", sa.Integer(), nullable=False), sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        *_record_columns(), sa.ForeignKeyConstraint(["policy_id"], ["approval_policies.id"]),
        sa.ForeignKeyConstraint(["requested_by_id"], ["users.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("document_type", "document_public_id", "revision", name="uq_document_approval_revision"),
    )
    op.create_index("ix_approval_instances_public_id", "approval_instances", ["public_id"], unique=True)
    op.create_table(
        "audit_events", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False), sa.Column("actor_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(64), nullable=False), sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("entity_public_id", sa.String(36), nullable=False), sa.Column("request_id", sa.String(64), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True), sa.Column("before", sa.JSON(), nullable=True), sa.Column("after", sa.JSON(), nullable=True),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"]), sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_entity", "audit_events", ["entity_type", "entity_public_id", "occurred_at"])
    op.create_index("ix_audit_request_id", "audit_events", ["request_id"])
    op.create_table(
        "outbox_messages", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.String(36), nullable=False), sa.Column("topic", sa.String(120), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False), sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True), sa.Column("locked_by", sa.String(120), nullable=True),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True), sa.Column("last_error", sa.Text(), nullable=True),
        *_timestamps(), sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("event_id", name="uq_outbox_event_id"),
    )
    op.create_index("ix_outbox_claim", "outbox_messages", ["status", "available_at", "created_at"])
    op.create_table(
        "idempotency_records", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False), sa.Column("scope", sa.String(120), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False), sa.Column("request_hash", sa.String(64), nullable=False),
        sa.Column("response_status", sa.Integer(), nullable=True), sa.Column("response_body", sa.JSON(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False), *_timestamps(),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("actor_id", "scope", "idempotency_key", name="uq_idempotency_actor_scope_key"),
    )
    op.create_table(
        "fiscal_periods", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(16), nullable=False),
        sa.Column("name", sa.String(80), nullable=False), sa.Column("start_date", sa.Date(), nullable=False), sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False), sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_by_id", sa.Integer(), nullable=True), *_record_columns(),
        sa.CheckConstraint("end_date >= start_date", name="ck_fiscal_period_dates"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.ForeignKeyConstraint(["closed_by_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("organization_id", "code", name="uq_fiscal_period_org_code"),
    )
    op.create_index("ix_fiscal_periods_public_id", "fiscal_periods", ["public_id"], unique=True)
    op.create_table(
        "ledger_accounts", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(160), nullable=False), sa.Column("account_type", sa.String(24), nullable=False),
        sa.Column("normal_balance", sa.String(8), nullable=False), sa.Column("parent_id", sa.BigInteger(), nullable=True),
        sa.Column("allow_posting", sa.Boolean(), server_default=sa.true(), nullable=False), *_record_columns(),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.ForeignKeyConstraint(["parent_id"], ["ledger_accounts.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("organization_id", "code", name="uq_ledger_account_org_code"),
    )
    op.create_index("ix_ledger_accounts_public_id", "ledger_accounts", ["public_id"], unique=True)
    op.create_table(
        "journals", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("organization_id", sa.BigInteger(), nullable=False), sa.Column("fiscal_period_id", sa.BigInteger(), nullable=False),
        sa.Column("journal_number", sa.String(48), nullable=False), sa.Column("journal_date", sa.Date(), nullable=False),
        sa.Column("source", sa.String(48), nullable=False), sa.Column("source_public_id", sa.String(36), nullable=True),
        sa.Column("description", sa.Text(), nullable=False), sa.Column("currency_code", sa.String(3), nullable=False),
        sa.Column("exchange_rate", sa.Numeric(24, 10), nullable=False), sa.Column("status", sa.String(16), nullable=False),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True), sa.Column("posted_by_id", sa.Integer(), nullable=True),
        sa.Column("reversal_of_id", sa.BigInteger(), nullable=True), *_record_columns(),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.ForeignKeyConstraint(["fiscal_period_id"], ["fiscal_periods.id"]),
        sa.ForeignKeyConstraint(["currency_code"], ["currencies.code"]), sa.ForeignKeyConstraint(["posted_by_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["reversal_of_id"], ["journals.id"]), sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "journal_number", name="uq_journal_org_number"),
    )
    op.create_index("ix_journals_public_id", "journals", ["public_id"], unique=True)
    op.create_index("ix_journal_period_status", "journals", ["fiscal_period_id", "status"])
    op.create_table(
        "journal_entries", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("journal_id", sa.BigInteger(), nullable=False), sa.Column("line_number", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False), sa.Column("cost_center_id", sa.BigInteger(), nullable=True),
        sa.Column("description", sa.String(240), nullable=True), sa.Column("debit", sa.Numeric(20, 6), nullable=False),
        sa.Column("credit", sa.Numeric(20, 6), nullable=False), sa.Column("dimensions", sa.JSON(), nullable=False), *_timestamps(),
        sa.CheckConstraint("debit >= 0 AND credit >= 0", name="ck_journal_entry_nonnegative"),
        sa.CheckConstraint("(debit = 0) <> (credit = 0)", name="ck_journal_entry_one_side"),
        sa.ForeignKeyConstraint(["journal_id"], ["journals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["ledger_accounts.id"]), sa.ForeignKeyConstraint(["cost_center_id"], ["cost_centers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_journal_entry_account", "journal_entries", ["account_id", "journal_id"])
    op.create_table(
        "stock_movements", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False), sa.Column("organization_id", sa.BigInteger(), nullable=False),
        sa.Column("site_id", sa.BigInteger(), nullable=False), sa.Column("warehouse_id", sa.BigInteger(), nullable=False),
        sa.Column("bin_id", sa.BigInteger(), nullable=True), sa.Column("item_id", sa.BigInteger(), nullable=False),
        sa.Column("lot_code", sa.String(80), nullable=True), sa.Column("serial_code", sa.String(120), nullable=True),
        sa.Column("inventory_status", sa.String(24), nullable=False), sa.Column("movement_type", sa.String(32), nullable=False),
        sa.Column("quantity", sa.Numeric(20, 6), nullable=False), sa.Column("standard_unit_cost", sa.Numeric(20, 6), nullable=False),
        sa.Column("actual_unit_cost", sa.Numeric(20, 6), nullable=True), sa.Column("source_type", sa.String(64), nullable=False),
        sa.Column("source_public_id", sa.String(36), nullable=False), sa.Column("source_line", sa.Integer(), nullable=False),
        sa.Column("actor_id", sa.Integer(), nullable=False), sa.Column("reason_code", sa.String(48), nullable=True),
        sa.Column("request_id", sa.String(64), nullable=True), sa.CheckConstraint("quantity <> 0", name="ck_stock_movement_nonzero"),
        sa.CheckConstraint("standard_unit_cost >= 0", name="ck_stock_movement_cost_nonnegative"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.ForeignKeyConstraint(["site_id"], ["sites.id"]),
        sa.ForeignKeyConstraint(["warehouse_id"], ["erp_warehouses.id"]), sa.ForeignKeyConstraint(["bin_id"], ["warehouse_bins.id"]),
        sa.ForeignKeyConstraint(["item_id"], ["items.id"]), sa.ForeignKeyConstraint(["actor_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"), sa.UniqueConstraint("source_type", "source_public_id", "source_line", name="uq_stock_source_line"),
    )
    op.create_index("ix_stock_item_location_time", "stock_movements", ["item_id", "warehouse_id", "occurred_at"])
    op.create_table(
        "cost_variances", sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False), sa.Column("organization_id", sa.BigInteger(), nullable=False),
        sa.Column("item_id", sa.BigInteger(), nullable=True), sa.Column("variance_type", sa.String(32), nullable=False),
        sa.Column("amount", sa.Numeric(20, 6), nullable=False), sa.Column("currency_code", sa.String(3), nullable=False),
        sa.Column("source_type", sa.String(64), nullable=False), sa.Column("source_public_id", sa.String(36), nullable=False),
        sa.Column("calculation", sa.JSON(), nullable=False), sa.Column("journal_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"]), sa.ForeignKeyConstraint(["item_id"], ["items.id"]),
        sa.ForeignKeyConstraint(["currency_code"], ["currencies.code"]), sa.ForeignKeyConstraint(["journal_id"], ["journals.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_cost_variance_source", "cost_variances", ["source_type", "source_public_id"])

    # Deterministic seed and non-destructive conversion of inverter-specific products.
    op.execute("INSERT INTO currencies (code,name,symbol,decimal_places,is_active) VALUES ('USD','US Dollar','$',2,true) ON CONFLICT DO NOTHING")
    op.execute("INSERT INTO organizations (public_id,code,legal_name,display_name,base_currency_code,timezone) VALUES (gen_random_uuid(),'DEFAULT','MTO360 Organization','MTO360','USD','UTC') ON CONFLICT DO NOTHING")
    op.execute("INSERT INTO units_of_measure (public_id,code,name,dimension,decimal_places) VALUES (gen_random_uuid(),'EA','Each','count',0) ON CONFLICT DO NOTHING")
    op.execute(
        """
        INSERT INTO items (public_id,organization_id,code,name,item_type,base_uom_id,tracking_policy,lifecycle_status,standard_cost,cost_currency_code)
        SELECT gen_random_uuid(), o.id, p.model_number, p.name, 'manufactured', u.id, 'serial', 'active', 0, o.base_currency_code
        FROM products p CROSS JOIN organizations o CROSS JOIN units_of_measure u
        WHERE o.code='DEFAULT' AND u.code='EA'
        ON CONFLICT (organization_id,code) DO NOTHING
        """
    )
    op.execute(
        """
        INSERT INTO item_revisions (item_id,revision,effective_from,specification_schema_version,specifications)
        SELECT i.id, 'A', CURRENT_DATE, 1,
          json_build_object('inverter_type',p.inverter_type::text,'power_rating_w',p.power_rating,'frequency_hz',p.frequency,
            'efficiency_percent',p.efficiency,'surge_power_w',p.surge_power,'warranty_years',p.warranty_years,
            'input_voltage_v',p.input_voltage,'output_voltage_v',p.output_voltage)
        FROM products p JOIN organizations o ON o.code='DEFAULT' JOIN items i ON i.organization_id=o.id AND i.code=p.model_number
        ON CONFLICT (item_id,revision) DO NOTHING
        """
    )
    op.execute("UPDATE items i SET current_revision_id=r.id FROM item_revisions r WHERE r.item_id=i.id AND r.revision='A' AND i.current_revision_id IS NULL")


def downgrade() -> None:
    op.drop_constraint("fk_items_current_revision", "items", type_="foreignkey")
    for table in [
        "cost_variances", "stock_movements", "journal_entries", "journals", "ledger_accounts", "fiscal_periods",
        "idempotency_records", "outbox_messages", "audit_events", "approval_instances", "approval_policies",
        "exchange_rates", "currencies", "item_revisions", "items", "units_of_measure", "parties", "cost_centers",
        "warehouse_bins", "erp_warehouses", "sites", "organizations",
    ]:
        op.drop_table(table)
