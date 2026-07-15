"""Canonical authorization catalog persistence tests."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.models.permissions import Permission, Role
from app.seeds.auth_catalog import PERMISSIONS, ROLES
from app.seeds.auth_seed import seed_auth_catalog


@pytest.mark.asyncio
async def test_auth_catalog_seed_is_complete_and_idempotent(db_session) -> None:
    await seed_auth_catalog(db_session)
    await db_session.commit()
    await seed_auth_catalog(db_session)
    await db_session.commit()

    assert await db_session.scalar(select(func.count()).select_from(Permission)) == len(PERMISSIONS)
    assert await db_session.scalar(select(func.count()).select_from(Role)) == len(ROLES)

    administrator = await db_session.scalar(
        select(Role).options(selectinload(Role.permissions)).where(Role.name == "Administrator")
    )
    assert administrator is not None
    assert {permission.code for permission in administrator.permissions} == {
        code for _, code, _ in PERMISSIONS
    }
