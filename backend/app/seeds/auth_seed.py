"""Idempotent persistence for the canonical MTO360 permission and role catalog."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.permissions import Permission, Role
from app.seeds.auth_catalog import PERMISSIONS, ROLES, permission_matches


async def seed_auth_catalog(
    session: AsyncSession,
) -> tuple[dict[str, Permission], dict[str, Role]]:
    """Upsert canonical permissions and roles without creating user accounts."""
    existing_permissions = {
        permission.code: permission
        for permission in (await session.scalars(select(Permission))).all()
    }
    permissions: dict[str, Permission] = {}
    for module, code, name in PERMISSIONS:
        permission = existing_permissions.get(code)
        if permission is None:
            permission = Permission(module=module, code=code, name=name)
            session.add(permission)
        else:
            permission.module = module
            permission.name = name
        permissions[code] = permission
    await session.flush()

    existing_roles = {
        role.name: role
        for role in (
            await session.scalars(select(Role).options(selectinload(Role.permissions)))
        ).unique().all()
    }
    roles: dict[str, Role] = {}
    for key, (name, description, patterns) in ROLES.items():
        role = existing_roles.get(name)
        if role is None:
            role = Role(name=name, description=description)
            session.add(role)
        role.description = description
        role.permissions = [
            permission
            for code, permission in permissions.items()
            if permission_matches(code, patterns)
        ]
        roles[key] = role
    await session.flush()
    return permissions, roles
