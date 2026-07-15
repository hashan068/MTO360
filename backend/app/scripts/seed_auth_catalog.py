"""Seed only the canonical permission and role catalog for every environment."""

from __future__ import annotations

import asyncio

from app.config.database import AsyncSessionLocal
from app.seeds.auth_seed import seed_auth_catalog


async def run() -> None:
    async with AsyncSessionLocal() as session:
        try:
            permissions, roles = await seed_auth_catalog(session)
            await session.commit()
        except Exception:
            await session.rollback()
            raise
    print(f"[seed-auth] {len(permissions)} permissions and {len(roles)} roles are current")


if __name__ == "__main__":
    asyncio.run(run())
