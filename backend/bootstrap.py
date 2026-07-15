"""Compatibility entrypoint: schema changes always flow through Alembic."""

import subprocess
import sys


if __name__ == "__main__":
    sys.exit(subprocess.call(["alembic", "upgrade", "head"]))
