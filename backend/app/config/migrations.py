"""Frozen-baseline helpers for the repaired historical Alembic chain.

The first prototype revisions start with ALTER operations. A genuinely empty
PostgreSQL database therefore installs a frozen, reviewed SQL baseline from the
first revision, while existing installations execute every incremental change.
No runtime ORM schema creation or Alembic stamping is permitted.
"""

from sqlalchemy import Connection, inspect


_BOOTSTRAP_KEY = "mto360_empty_database_bootstrap"


def install_empty_database_baseline(connection: Connection) -> bool:
    """Install the immutable SQL baseline once when the target is empty."""
    existing = set(inspect(connection).get_table_names())
    if existing - {"alembic_version"}:
        return False

    if connection.dialect.name != "postgresql":
        raise RuntimeError("The MTO360 empty-database baseline requires PostgreSQL")

    from app.config.empty_database_baseline import STATEMENTS

    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)
    connection.info[_BOOTSTRAP_KEY] = True
    return True


def skip_incremental_migration(connection: Connection) -> bool:
    """Whether the frozen empty baseline already supplied historical DDL."""
    return bool(connection.info.get(_BOOTSTRAP_KEY, False))
