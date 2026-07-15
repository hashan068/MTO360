"""Fail when the Alembic graph or migration source violates release rules."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
VERSIONS = ROOT / "backend" / "alembic" / "versions"
BANNED = ("create_all(", "command.stamp(", "alembic stamp", "bootstrap_empty_database", "except Exception: pass")


def main() -> int:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "heads"],
        cwd=ROOT / "backend",
        text=True,
        capture_output=True,
        check=False,
    )
    heads = [line for line in result.stdout.splitlines() if line.strip()]
    failures: list[str] = []
    if result.returncode or len(heads) != 1:
        failures.append(f"expected one Alembic head, found: {heads or result.stderr.strip()}")

    for migration in sorted(VERSIONS.glob("*.py")):
        source = migration.read_text(encoding="utf-8")
        try:
            ast.parse(source, filename=str(migration))
        except SyntaxError as exc:
            failures.append(f"{migration.name}: {exc}")
        for token in BANNED:
            if token in source:
                failures.append(f"{migration.name}: banned migration token {token!r}")

    runtime_helper = ROOT / "backend" / "app" / "config" / "migrations.py"
    helper_source = runtime_helper.read_text(encoding="utf-8")
    for token in BANNED:
        if token in helper_source:
            failures.append(f"{runtime_helper.name}: banned migration token {token!r}")

    baseline = subprocess.run(
        [sys.executable, "scripts/generate_empty_baseline.py", "--check"],
        cwd=ROOT / "backend",
        text=True,
        capture_output=True,
        check=False,
    )
    if baseline.returncode:
        failures.append(baseline.stdout.strip() or baseline.stderr.strip() or "frozen baseline drifted")

    if failures:
        print("\n".join(f"ERROR: {failure}" for failure in failures))
        return 1
    print(f"OK: one Alembic head ({heads[0]}); {len(list(VERSIONS.glob('*.py')))} migrations parsed; frozen baseline verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
