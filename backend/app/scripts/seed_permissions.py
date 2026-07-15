"""Compatibility entrypoint for the canonical authorization catalog seed."""

from __future__ import annotations

import asyncio

from app.scripts.seed_auth_catalog import run


if __name__ == "__main__":
    asyncio.run(run())
