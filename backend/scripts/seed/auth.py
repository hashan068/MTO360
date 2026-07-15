"""Idempotent users, roles, permissions, and demo persona seed."""

import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.settings import settings
from app.middleware.auth import get_password_hash
from app.models.user import User
from app.seeds.auth_seed import seed_auth_catalog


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
    permissions, roles = await seed_auth_catalog(session)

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
