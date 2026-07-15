"""Generate a frozen PostgreSQL DDL baseline from registered metadata.

This development-only generator emits explicit SQL statements. Alembic never
imports ORM metadata when applying the baseline, so a future model change
cannot silently change the historical migration.
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path
from pprint import pformat

backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

from sqlalchemy import Enum
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql.named_types import CreateEnumType
from sqlalchemy.schema import AddConstraint, CreateIndex, CreateTable

import app.models  # noqa: F401
from app.models.base import Base

TARGET = backend_dir / "app" / "config" / "empty_database_baseline.py"


def statements() -> list[str]:
    dialect = postgresql.dialect()
    result: list[str] = []
    enum_names: set[str] = set()

    for table in Base.metadata.sorted_tables:
        for column in table.columns:
            enum = column.type
            if isinstance(enum, Enum) and enum.native_enum and enum.name and enum.name not in enum_names:
                enum_names.add(enum.name)
                result.append(str(CreateEnumType(enum).compile(dialect=dialect)).strip())

    for table in Base.metadata.sorted_tables:
        result.append(str(CreateTable(table).compile(dialect=dialect)).strip())
        result.extend(
            str(CreateIndex(index).compile(dialect=dialect)).strip()
            for index in sorted(table.indexes, key=lambda candidate: candidate.name or "")
        )

    for table in Base.metadata.sorted_tables:
        result.extend(
            str(AddConstraint(constraint).compile(dialect=dialect)).strip()
            for constraint in table.foreign_key_constraints
            if constraint.use_alter
        )
    return result


def render() -> str:
    ddl = statements()
    digest = hashlib.sha256("\n;\n".join(ddl).encode()).hexdigest()
    return (
        '"""Frozen PostgreSQL empty-database baseline. Do not edit by hand.\n\n'
        f"Schema SHA-256: {digest}\n"
        'Regenerate intentionally with ``python scripts/generate_empty_baseline.py``.\n'
        '"""\n\n'
        f"SCHEMA_SHA256 = {digest!r}\n"
        f"STATEMENTS = {pformat(ddl, width=120, sort_dicts=False)}\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = render()
    if args.check:
        if not TARGET.exists() or TARGET.read_text(encoding="utf-8") != expected:
            print(f"ERROR: frozen baseline drifted; regenerate and review {TARGET}")
            return 1
        print(f"OK: frozen baseline is current ({len(statements())} statements)")
        return 0
    TARGET.write_text(expected, encoding="utf-8", newline="\n")
    print(f"Wrote {TARGET} ({len(statements())} statements)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
