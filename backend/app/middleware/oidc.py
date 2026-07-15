"""OIDC token verification and conservative Keycloak user provisioning."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
import hashlib
import re
import secrets
from typing import Any
from uuid import uuid4

import httpx
from fastapi import HTTPException, status
from jose import JWTError, jwk, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.settings import settings
from app.models.enterprise import AuditEvent, OutboxMessage
from app.models.permissions import Role
from app.models.user import User


class OidcVerifier:
    """Small in-process JWKS cache with one coordinated refresh."""

    def __init__(self) -> None:
        self._keys: dict[str, dict[str, Any]] = {}
        self._expires_at = datetime.min.replace(tzinfo=UTC)
        self._lock = asyncio.Lock()

    async def _refresh(self, *, force: bool = False) -> None:
        async with self._lock:
            if not force and self._keys and datetime.now(UTC) < self._expires_at:
                return
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    response = await client.get(str(settings.OIDC_JWKS_URL))
                    response.raise_for_status()
                    document = response.json()
            except (httpx.HTTPError, ValueError) as exc:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="The identity provider is temporarily unavailable.",
                ) from exc
            keys = document.get("keys") if isinstance(document, dict) else None
            if not isinstance(keys, list):
                raise HTTPException(status_code=503, detail="The identity provider returned invalid signing keys.")
            self._keys = {
                str(candidate["kid"]): candidate
                for candidate in keys
                if isinstance(candidate, dict) and candidate.get("kid")
            }
            self._expires_at = datetime.now(UTC) + timedelta(minutes=10)

    async def verify(self, token: str) -> dict[str, Any]:
        if not settings.OIDC_ENABLED:
            raise HTTPException(status_code=401, detail="External authentication is not enabled")
        try:
            header = jwt.get_unverified_header(token)
        except JWTError as exc:
            raise HTTPException(status_code=401, detail="Invalid access token") from exc
        algorithm = header.get("alg")
        key_id = header.get("kid")
        if algorithm not in {"RS256", "RS384", "RS512"} or not key_id:
            raise HTTPException(status_code=401, detail="Unsupported external access token")

        await self._refresh()
        key_data = self._keys.get(str(key_id))
        if key_data is None:
            await self._refresh(force=True)
            key_data = self._keys.get(str(key_id))
        if key_data is None:
            raise HTTPException(status_code=401, detail="Unknown access-token signing key")
        try:
            public_key = jwk.construct(key_data, algorithm=algorithm).to_pem()
            return jwt.decode(
                token,
                public_key,
                algorithms=[algorithm],
                audience=settings.OIDC_AUDIENCE,
                issuer=settings.OIDC_ISSUER,
                options={"verify_at_hash": False},
            )
        except JWTError as exc:
            raise HTTPException(
                status_code=401,
                detail="Could not validate external credentials",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc


oidc_verifier = OidcVerifier()


def _safe_username(payload: dict[str, Any]) -> str:
    candidate = str(payload.get("preferred_username") or payload.get("email") or "oidc-user")
    candidate = re.sub(r"[^a-zA-Z0-9_.-]+", "-", candidate).strip("-.")[:120]
    return candidate or "oidc-user"


def _mapped_role_names(payload: dict[str, Any]) -> set[str]:
    mapping = settings.oidc_group_role_map
    groups = payload.get("groups") if isinstance(payload.get("groups"), list) else []
    realm_access = payload.get("realm_access") if isinstance(payload.get("realm_access"), dict) else {}
    realm_roles = realm_access.get("roles") if isinstance(realm_access.get("roles"), list) else []
    claims = {str(value) for value in [*groups, *realm_roles]}
    return {role_name for claim, role_name in mapping.items() if claim in claims}


async def resolve_oidc_user(payload: dict[str, Any], db: AsyncSession) -> User:
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise HTTPException(status_code=401, detail="External token has no subject")
    provider = f"oidc:{settings.OIDC_REALM}"
    user = await db.scalar(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.identity_provider == provider, User.external_subject == subject)
    )
    desired_role_names = _mapped_role_names(payload)
    if not desired_role_names:
        raise HTTPException(status_code=403, detail="Your identity-provider account has no MTO360 access group")

    created = False
    changed = False
    if user is None:
        if not settings.OIDC_AUTO_PROVISION:
            raise HTTPException(status_code=403, detail="Your MTO360 account has not been provisioned")
        email = payload.get("email") if isinstance(payload.get("email"), str) else None
        if email and await db.scalar(select(User.id).where(User.email == email)):
            raise HTTPException(
                status_code=409,
                detail="This email belongs to a local account; an administrator must resolve the identity link.",
            )
        base_username = _safe_username(payload)
        username = base_username
        if await db.scalar(select(User.id).where(User.username == username)):
            username = f"{base_username[:110]}-{hashlib.sha256(subject.encode()).hexdigest()[:8]}"
        from app.middleware.auth import get_password_hash

        user = User(
            username=username,
            email=email,
            password_hash=get_password_hash(secrets.token_urlsafe(48)),
            identity_provider=provider,
            external_subject=subject,
            is_active=True,
            is_staff=False,
            is_superuser=False,
            roles=[],
        )
        db.add(user)
        await db.flush()
        created = True
        changed = True

    if not user.is_active:
        raise HTTPException(status_code=403, detail="Your MTO360 account is inactive")

    if settings.OIDC_SYNC_ROLES or created:
        roles = list((await db.scalars(select(Role).where(Role.name.in_(desired_role_names)))).all())
        found = {role.name for role in roles}
        missing = desired_role_names - found
        if missing:
            raise HTTPException(status_code=503, detail=f"Mapped MTO360 roles are not seeded: {', '.join(sorted(missing))}")
        current = set() if created else {role.name for role in user.roles}
        if current != found:
            user.roles = roles
            changed = True

    if created:
        identity_ref = hashlib.sha256(f"{provider}:{subject}".encode()).hexdigest()[:36]
        now = datetime.now(UTC)
        db.add(
            AuditEvent(
                occurred_at=now,
                actor_id=user.id,
                action="identity.provisioned",
                entity_type="user",
                entity_public_id=identity_ref,
                after={"provider": provider, "roles": sorted(desired_role_names)},
            )
        )
        db.add(
            OutboxMessage(
                event_id=str(uuid4()),
                topic="identity.user.provisioned.v1",
                payload={"user_id": user.id, "provider": provider},
                status="pending",
                attempts=0,
                available_at=now,
            )
        )
    if changed:
        await db.commit()
    return await db.scalar(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.id == user.id)
    )
