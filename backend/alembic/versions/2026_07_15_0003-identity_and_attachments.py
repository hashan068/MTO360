"""Add external identities and S3 attachment metadata.

Revision ID: identity_attachments
Revises: ledger_immutability
Create Date: 2026-07-15
"""

from alembic import op
import sqlalchemy as sa

from app.config.migrations import skip_incremental_migration


revision = "identity_attachments"
down_revision = "ledger_immutability"
branch_labels = None
depends_on = None


def upgrade() -> None:
    if skip_incremental_migration(op.get_bind()):
        return

    # Expand first: all existing users are explicitly local identities.
    op.add_column(
        "users",
        sa.Column("identity_provider", sa.String(length=32), server_default="local", nullable=False),
    )
    op.add_column("users", sa.Column("external_subject", sa.String(length=255), nullable=True))
    op.create_unique_constraint(
        "uq_user_external_identity",
        "users",
        ["identity_provider", "external_subject"],
    )
    op.alter_column("users", "identity_provider", server_default=None)

    op.create_table(
        "attachments",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("entity_type", sa.String(length=64), nullable=False),
        sa.Column("entity_public_id", sa.String(length=36), nullable=False),
        sa.Column("object_key", sa.String(length=512), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=160), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("uploaded_by_id", sa.Integer(), nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("row_version", sa.Integer(), nullable=False),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["uploaded_by_id"], ["users.id"], name="fk_attachment_uploaded_by"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("object_key", name="uq_attachment_object_key"),
        sa.UniqueConstraint("public_id", name="uq_attachment_public_id"),
    )
    op.create_index("ix_attachments_public_id", "attachments", ["public_id"], unique=True)
    op.create_index(
        "ix_attachment_entity",
        "attachments",
        ["entity_type", "entity_public_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_attachment_entity", table_name="attachments")
    op.drop_index("ix_attachments_public_id", table_name="attachments")
    op.drop_table("attachments")
    op.drop_constraint("uq_user_external_identity", "users", type_="unique")
    op.drop_column("users", "external_subject")
    op.drop_column("users", "identity_provider")
