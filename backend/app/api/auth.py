"""Authentication, session, invitation, and demo-session endpoints."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import hashlib
import secrets
from typing import Literal, Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from jose import JWTError, jwt
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.database import get_db
from app.config.settings import settings
from app.middleware.auth import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    get_current_user_id,
    get_password_hash,
    verify_password,
)
from app.middleware.permission_checker import require_permission
from app.models.invitations import UserInvitation
from app.models.permissions import Role
from app.models.user import User


router = APIRouter(prefix="/api", tags=["Authentication"])


class AuthUser(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    roles: list[str] = Field(default_factory=list)
    permissions: list[str] = Field(default_factory=list)
    is_superuser: bool = False


class TokenResponse(BaseModel):
    access: str
    refresh: Optional[str] = None
    token_type: str = "bearer"
    user: AuthUser


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=150)
    password: str = Field(min_length=1, max_length=512)


class RefreshRequest(BaseModel):
    refresh_token: Optional[str] = None


class InvitationCreate(BaseModel):
    email: EmailStr
    role_id: Optional[int] = None
    expires_in_hours: int = Field(default=72, ge=1, le=168)


class InvitationCreated(BaseModel):
    id: int
    email: str
    role_id: Optional[int]
    expires_at: datetime
    token: str


class InvitationAccept(BaseModel):
    token: str = Field(min_length=32)
    username: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=12, max_length=512)


class DemoSessionRequest(BaseModel):
    persona: Literal["executive", "sales", "planner", "operator", "quality"]


class AuthConfig(BaseModel):
    oidc_enabled: bool
    oidc_url: Optional[str] = None
    oidc_realm: Optional[str] = None
    oidc_client_id: Optional[str] = None


@router.get("/auth/config", response_model=AuthConfig)
async def auth_config() -> AuthConfig:
    """Public, non-secret login configuration consumed before the SPA router starts."""
    return AuthConfig(
        oidc_enabled=settings.OIDC_ENABLED,
        oidc_url=settings.OIDC_PUBLIC_URL if settings.OIDC_ENABLED else None,
        oidc_realm=settings.OIDC_REALM if settings.OIDC_ENABLED else None,
        oidc_client_id=settings.OIDC_CLIENT_ID if settings.OIDC_ENABLED else None,
    )


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=token,
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite="strict",
        path="/api/auth",
    )


async def _load_user(db: AsyncSession, username: str) -> Optional[User]:
    result = await db.execute(
        select(User)
        .options(selectinload(User.roles).selectinload(Role.permissions))
        .where(User.username == username)
    )
    return result.scalar_one_or_none()


def _serialize_user(user: User) -> AuthUser:
    permissions = sorted(
        {permission.code for role in user.roles for permission in role.permissions}
    )
    if user.is_superuser:
        permissions = ["*"]
    return AuthUser(
        id=user.id,
        username=user.username,
        email=user.email,
        roles=sorted(role.name for role in user.roles),
        permissions=permissions,
        is_superuser=user.is_superuser,
    )


async def _issue_session(user: User, response: Response) -> TokenResponse:
    access = create_access_token({"sub": user.username})
    refresh = create_refresh_token({"sub": user.username})
    _set_refresh_cookie(response, refresh)
    return TokenResponse(
        access=access,
        refresh=refresh if not settings.COOKIE_SECURE else None,
        user=_serialize_user(user),
    )


async def _login(request: LoginRequest, response: Response, db: AsyncSession) -> TokenResponse:
    user = await _load_user(db, request.username)
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Your account has been deactivated.")
    return await _issue_session(user, response)


@router.post("/token", response_model=TokenResponse)
async def login_compat(
    request: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    """Compatibility login endpoint; new clients use /api/auth/login."""
    return await _login(request, response, db)


@router.post("/auth/login", response_model=TokenResponse)
async def login(
    request: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    return await _login(request, response, db)


@router.get("/auth/me", response_model=AuthUser)
async def me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await _load_user(db, current_user.username)
    if not user:
        raise HTTPException(status_code=401, detail="Session user no longer exists")
    return _serialize_user(user)


async def _refresh_session(
    response: Response,
    db: AsyncSession,
    body: Optional[RefreshRequest],
    cookie_token: Optional[str],
):
    token = cookie_token or (body.refresh_token if body else None)
    if not token:
        raise HTTPException(status_code=401, detail="Refresh token is required")
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        username = payload.get("sub")
        if not username or payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
    except JWTError as exc:
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc

    user = await _load_user(db, username)
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    access = create_access_token({"sub": user.username})
    return {"access": access, "token_type": "bearer", "user": _serialize_user(user)}


@router.post("/token/refresh")
@router.post("/auth/refresh")
async def refresh_token(
    response: Response,
    body: Optional[RefreshRequest] = None,
    refresh_cookie: Optional[str] = Cookie(default=None, alias=settings.REFRESH_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
):
    return await _refresh_session(response, db, body, refresh_cookie)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response):
    response.delete_cookie(settings.REFRESH_COOKIE_NAME, path="/api/auth")


@router.post("/register", response_model=TokenResponse)
async def register(
    request: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    if not settings.ENABLE_REGISTRATION or settings.is_production:
        raise HTTPException(status_code=404, detail="Registration is not available")
    if len(request.username) < 3 or len(request.password) < 12:
        raise HTTPException(status_code=400, detail="Use a 3+ character username and 12+ character password")
    if await _load_user(db, request.username):
        raise HTTPException(status_code=409, detail="This username is already taken")
    user = User(
        username=request.username,
        password_hash=get_password_hash(request.password),
        is_active=True,
        is_superuser=False,
        is_staff=False,
    )
    db.add(user)
    await db.commit()
    user = await _load_user(db, request.username)
    return await _issue_session(user, response)


@router.post("/auth/invitations", response_model=InvitationCreated, status_code=201)
async def create_invitation(
    data: InvitationCreate,
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
    _: None = Depends(require_permission("admin.invitations.create")),
):
    inviter = await db.get(User, user_id)
    if not inviter:
        raise HTTPException(status_code=401, detail="Inviting user no longer exists")
    if data.role_id and not await db.get(Role, data.role_id):
        raise HTTPException(status_code=404, detail="Role not found")
    token = secrets.token_urlsafe(32)
    invitation = UserInvitation(
        email=str(data.email),
        token_hash=hashlib.sha256(token.encode()).hexdigest(),
        role_id=data.role_id,
        invited_by_id=user_id,
        expires_at=datetime.now(UTC) + timedelta(hours=data.expires_in_hours),
    )
    db.add(invitation)
    await db.commit()
    await db.refresh(invitation)
    return InvitationCreated(
        id=invitation.id,
        email=invitation.email,
        role_id=invitation.role_id,
        expires_at=invitation.expires_at,
        token=token,
    )


@router.post("/auth/invitations/accept", response_model=TokenResponse)
async def accept_invitation(
    data: InvitationAccept,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    token_hash = hashlib.sha256(data.token.encode()).hexdigest()
    result = await db.execute(
        select(UserInvitation).where(UserInvitation.token_hash == token_hash)
    )
    invitation = result.scalar_one_or_none()
    now = datetime.now(UTC)
    expires_at = invitation.expires_at if invitation else None
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=UTC)
    if not invitation or invitation.accepted_at or not expires_at or expires_at < now:
        raise HTTPException(status_code=400, detail="Invitation is invalid or expired")
    if await _load_user(db, data.username):
        raise HTTPException(status_code=409, detail="This username is already taken")
    user = User(
        username=data.username,
        email=invitation.email,
        password_hash=get_password_hash(data.password),
        is_active=True,
        is_staff=False,
        is_superuser=False,
    )
    if invitation.role_id:
        role = await db.get(Role, invitation.role_id)
        if role:
            user.roles.append(role)
    db.add(user)
    invitation.accepted_at = now
    await db.commit()
    user = await _load_user(db, data.username)
    return await _issue_session(user, response)


@router.post("/demo/session", response_model=TokenResponse)
async def demo_session(
    data: DemoSessionRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    if not settings.is_demo:
        raise HTTPException(status_code=404, detail="Demo sessions are not available")
    usernames = {
        "executive": "viewer",
        "sales": "sales_rep_1",
        "planner": "planner",
        "operator": "operator_1",
        "quality": "qa_eng_1",
    }
    user = await _load_user(db, usernames[data.persona])
    if not user or not user.is_active:
        raise HTTPException(status_code=503, detail="Demo data is not initialized")
    return await _issue_session(user, response)
