"""Authentication, invitation, RBAC, demo-isolation, and throttling tests."""

import pytest

from app.config.settings import settings
from app.middleware.auth import get_password_hash
from app.middleware.security import LoginRateLimitMiddleware
from app.models.user import User


@pytest.mark.asyncio
async def test_invitation_onboarding_and_me_contract(client, auth_headers, monkeypatch):
    monkeypatch.setattr(settings, "COOKIE_SECURE", False)
    invited = await client.post(
        "/api/auth/invitations",
        json={"email": "invited@example.com", "expires_in_hours": 24},
        headers=auth_headers,
    )
    assert invited.status_code == 201

    accepted = await client.post(
        "/api/auth/invitations/accept",
        json={
            "token": invited.json()["token"],
            "username": "invited-user",
            "password": "A-strong-invite-password-123",
        },
    )
    assert accepted.status_code == 200
    session = accepted.json()
    me = await client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {session['access']}"},
    )
    assert me.status_code == 200
    assert set(me.json()) == {"id", "username", "email", "roles", "permissions", "is_superuser"}


@pytest.mark.asyncio
async def test_refresh_json_compatibility_and_logout_cookie(client, db_session, monkeypatch):
    monkeypatch.setattr(settings, "COOKIE_SECURE", False)
    user = User(
        username="refresh-user",
        email="refresh@example.com",
        password_hash=get_password_hash("refresh-password"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    login = await client.post("/api/auth/login", json={"username": user.username, "password": "refresh-password"})
    refresh_token = login.json()["refresh"]

    refreshed = await client.post("/api/auth/refresh", json={"refresh_token": refresh_token})
    assert refreshed.status_code == 200
    assert refreshed.json()["access"]

    logged_out = await client.post("/api/auth/logout")
    assert logged_out.status_code == 204
    assert "mto360_refresh=" in logged_out.headers["set-cookie"]


@pytest.mark.asyncio
async def test_business_reads_require_module_permission(client, db_session):
    user = User(
        username="no-permissions",
        email="none@example.com",
        password_hash=get_password_hash("no-permissions-password"),
        is_active=True,
    )
    db_session.add(user)
    await db_session.commit()
    login = await client.post("/api/auth/login", json={"username": user.username, "password": "no-permissions-password"})
    response = await client.get(
        "/api/sales/orders/",
        headers={"Authorization": f"Bearer {login.json()['access']}"},
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_demo_endpoint_is_inert_outside_demo(client):
    response = await client.post("/api/demo/session", json={"persona": "executive"})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_demo_safety_blocks_destructive_and_administrative_actions(client, monkeypatch):
    monkeypatch.setattr(settings, "APP_MODE", "demo")
    deleted = await client.delete("/api/sales/orders/1")
    invited = await client.post("/api/auth/invitations", json={"email": "x@example.com"})
    assert deleted.status_code == 403
    assert invited.status_code == 403


@pytest.mark.asyncio
async def test_login_throttle_enforced_in_production_mode(client, monkeypatch):
    LoginRateLimitMiddleware._attempts.clear()
    monkeypatch.setattr(settings, "APP_MODE", "production")
    monkeypatch.setattr(settings, "LOGIN_RATE_LIMIT_ATTEMPTS", 2)
    for _ in range(2):
        response = await client.post("/api/auth/login", json={"username": "missing", "password": "wrong"})
        assert response.status_code == 401
    blocked = await client.post("/api/auth/login", json={"username": "missing", "password": "wrong"})
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers
