"""Enforce immutable ERP ledgers and posted journals in PostgreSQL.

Revision ID: ledger_immutability
Revises: enterprise_foundation
Create Date: 2026-07-15
"""

from alembic import op

revision = "ledger_immutability"
down_revision = "enterprise_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE FUNCTION mto360_reject_immutable_ledger_change()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only; use a reversal or compensating entry', TG_TABLE_NAME
                USING ERRCODE = '55000';
        END;
        $$
        """
    )
    for table in ("audit_events", "stock_movements", "cost_variances"):
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_immutable
            BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION mto360_reject_immutable_ledger_change()
            """
        )

    op.execute(
        """
        CREATE FUNCTION mto360_protect_journal()
        RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'DELETE' OR OLD.status = 'posted' THEN
                RAISE EXCEPTION 'journals cannot be deleted and posted journals are immutable; create a reversal'
                    USING ERRCODE = '55000';
            END IF;
            RETURN NEW;
        END;
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_journals_protected
        BEFORE UPDATE OR DELETE ON journals
        FOR EACH ROW EXECUTE FUNCTION mto360_protect_journal()
        """
    )

    op.execute(
        """
        CREATE FUNCTION mto360_protect_journal_entry()
        RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE parent_status varchar(24);
        BEGIN
            SELECT status INTO parent_status FROM journals WHERE id = OLD.journal_id;
            IF parent_status = 'posted' THEN
                RAISE EXCEPTION 'entries of a posted journal are immutable; create a reversal'
                    USING ERRCODE = '55000';
            END IF;
            RETURN CASE WHEN TG_OP = 'DELETE' THEN OLD ELSE NEW END;
        END;
        $$
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_journal_entries_protected
        BEFORE UPDATE OR DELETE ON journal_entries
        FOR EACH ROW EXECUTE FUNCTION mto360_protect_journal_entry()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_journal_entries_protected ON journal_entries")
    op.execute("DROP FUNCTION IF EXISTS mto360_protect_journal_entry()")
    op.execute("DROP TRIGGER IF EXISTS trg_journals_protected ON journals")
    op.execute("DROP FUNCTION IF EXISTS mto360_protect_journal()")
    for table in ("cost_variances", "stock_movements", "audit_events"):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_immutable ON {table}")
    op.execute("DROP FUNCTION IF EXISTS mto360_reject_immutable_ledger_change()")
