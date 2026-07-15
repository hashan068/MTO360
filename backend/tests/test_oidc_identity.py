import pytest
from fastapi import HTTPException
from datetime import UTC, datetime, timedelta
import base64
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from jose import jwt
from sqlalchemy import func, select

from app.config.settings import settings
from app.middleware.oidc import OidcVerifier, resolve_oidc_user
from app.models.enterprise import AuditEvent, OutboxMessage
from app.models.permissions import Permission, Role
from app.models.user import User


async def _seed_sales_role(db_session):
    permission = Permission(
        name="Read orders", code="sales.orders.read", module="sales"
    )
    role = Role(name="Sales", description="Sales", permissions=[permission])
    db_session.add_all([permission, role])
    await db_session.commit()
    return role


@pytest.mark.asyncio
async def test_oidc_provisions_once_and_maps_only_catalogued_groups(db_session, monkeypatch):
    await _seed_sales_role(db_session)
    monkeypatch.setattr(settings, "OIDC_AUTO_PROVISION", True)
    monkeypatch.setattr(settings, "OIDC_SYNC_ROLES", True)
    payload = {
        "sub": "keycloak-user-1",
        "preferred_username": "sales.user",
        "email": "sales.user@example.com",
        "groups": ["/Sales", "/Untrusted"],
    }

    first = await resolve_oidc_user(payload, db_session)
    second = await resolve_oidc_user(payload, db_session)

    assert first.id == second.id
    assert first.identity_provider == "oidc:mto360"
    assert first.external_subject == "keycloak-user-1"
    assert {role.name for role in second.roles} == {"Sales"}
    assert await db_session.scalar(select(func.count()).select_from(User)) == 1
    assert await db_session.scalar(select(func.count()).select_from(AuditEvent)) == 1
    assert await db_session.scalar(select(func.count()).select_from(OutboxMessage)) == 1


@pytest.mark.asyncio
async def test_oidc_rejects_unmapped_group_and_local_email_collision(db_session, monkeypatch):
    await _seed_sales_role(db_session)
    monkeypatch.setattr(settings, "OIDC_AUTO_PROVISION", True)
    with pytest.raises(HTTPException, match="no MTO360 access group"):
        await resolve_oidc_user({"sub": "no-role", "groups": ["/Unknown"]}, db_session)

    db_session.add(
        User(
            username="local-user",
            email="taken@example.com",
            password_hash="not-used",
            identity_provider="local",
            is_active=True,
        )
    )
    await db_session.commit()
    with pytest.raises(HTTPException, match="belongs to a local account"):
        await resolve_oidc_user(
            {
                "sub": "external-collision",
                "preferred_username": "external",
                "email": "taken@example.com",
                "groups": ["/Sales"],
            },
            db_session,
        )


def _b64url_uint(value: int) -> str:
    raw = value.to_bytes((value.bit_length() + 7) // 8, "big")
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


@pytest.mark.asyncio
async def test_oidc_verifier_enforces_signature_issuer_and_audience(monkeypatch):
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = private_key.public_key().public_numbers()
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    monkeypatch.setattr(settings, "OIDC_ENABLED", True)
    monkeypatch.setattr(settings, "OIDC_ISSUER", "https://erp.example/auth/realms/mto360")
    monkeypatch.setattr(settings, "OIDC_AUDIENCE", "mto360-api")
    verifier = OidcVerifier()
    verifier._keys = {
        "test-key": {
            "kty": "RSA",
            "kid": "test-key",
            "use": "sig",
            "alg": "RS256",
            "n": _b64url_uint(public.n),
            "e": _b64url_uint(public.e),
        }
    }
    verifier._expires_at = datetime.now(UTC) + timedelta(minutes=5)
    now = datetime.now(UTC)
    claims = {
        "sub": "verified-user",
        "iss": settings.OIDC_ISSUER,
        "aud": settings.OIDC_AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    token = jwt.encode(claims, private_pem, algorithm="RS256", headers={"kid": "test-key"})
    assert (await verifier.verify(token))["sub"] == "verified-user"

    wrong_audience = jwt.encode(
        {**claims, "aud": "another-api"},
        private_pem,
        algorithm="RS256",
        headers={"kid": "test-key"},
    )
    with pytest.raises(HTTPException, match="validate external credentials"):
        await verifier.verify(wrong_audience)
