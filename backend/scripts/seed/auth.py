"""Idempotent users, roles, permissions, and demo persona seed."""

import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.settings import settings
from app.middleware.auth import get_password_hash
from app.models.permissions import Permission, Role
from app.models.user import User
from app.seeds.auth_catalog import PERMISSIONS, ROLES, permission_matches


DEMO_USERS = [
    ("sales_mgr", "sales.mgr@mto360.local", ["sales_manager"]),
    ("sales_rep_1", "sales1@mto360.local", ["sales_rep"]),
    ("sales_rep_2", "sales2@mto360.local", ["sales_rep"]),
    ("planner", "planner@mto360.local", ["production_planner"]),
    ("ops_mgr", "ops.mgr@mto360.local", ["production_manager"]),
    ("operator_1", "operator1@mto360.local", ["shop_floor_operator"]),
    ("operator_2", "operator2@mto360.local", ["shop_floor_operator"]),
    ("qa_eng_1", "qa1@mto360.local", ["quality_engineer"]),
    ("qa_eng_2", "qa2@mto360.local", ["quality_engineer"]),
    ("proc_mgr", "proc.mgr@mto360.local", ["procurement_manager"]),
    ("viewer", "viewer@mto360.local", ["viewer"]),
]


async def seed(session: AsyncSession, refs: dict) -> dict:
    existing_permissions = {
        permission.code: permission
        for permission in (await session.execute(select(Permission))).scalars().all()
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
            await session.execute(select(Role).options(selectinload(Role.permissions)))
        ).scalars().unique().all()
    }
    roles: dict[str, Role] = {}
    for key, (name, description, patterns) in ROLES.items():
        role = existing_roles.get(name)
        if role is None:
            role = Role(name=name, description=description)
            session.add(role)
        role.description = description
        role.permissions = [permission for code, permission in permissions.items() if permission_matches(code, patterns)]
        roles[key] = role
    await session.flush()

    users: dict[str, User] = {}
    if settings.is_production:
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD")
        user_specs = [("admin", "admin@mto360.local", True, ["admin"])] if admin_password else []
    else:
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "demo-admin-change-me")
        user_specs = [("admin", "admin@mto360.local", True, ["admin"])] + [
            (username, email, False, role_keys) for username, email, role_keys in DEMO_USERS
        ]

    existing_users = {
        user.username: user
        for user in (
            await session.execute(select(User).options(selectinload(User.roles)))
        ).scalars().unique().all()
    }
    for username, email, is_superuser, role_keys in user_specs:
        user = existing_users.get(username)
        if user is None:
            password = admin_password if username == "admin" else "demo-persona-session-only"
            user = User(username=username, email=email, password_hash=get_password_hash(password), is_active=True)
            session.add(user)
        user.email = email
        user.is_active = True
        user.is_superuser = is_superuser
        user.is_staff = is_superuser
        user.roles = [roles[key] for key in role_keys]
        users[username] = user
    await session.flush()

    print(f"  auth: {len(permissions)} permissions, {len(roles)} roles, {len(users)} users (idempotent)")
    return {"users": users, "roles": roles, "permissions": permissions}
