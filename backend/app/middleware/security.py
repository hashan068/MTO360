"""Cross-cutting HTTP security for the MTO360 API."""

from __future__ import annotations

from collections import defaultdict, deque
import logging
from time import monotonic
from uuid import uuid4

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.config.settings import settings

logger = logging.getLogger("mto360.http")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Attach request correlation and conservative browser security headers."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id
        started = monotonic()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        if settings.COOKIE_SECURE:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        logger.info(
            "request_complete",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round((monotonic() - started) * 1000, 2),
            },
        )
        return response


class LoginRateLimitMiddleware(BaseHTTPMiddleware):
    """Small single-instance limiter for authentication and demo-session endpoints."""

    _attempts: dict[str, deque[float]] = defaultdict(deque)
    _protected_paths = {
        "/api/token",
        "/api/auth/login",
        "/api/register",
        "/api/auth/invitations/accept",
        "/api/demo/session",
    }

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Development and test suites share loopback addresses and routinely
        # create many short-lived sessions. Only externally reachable modes
        # enforce the in-process limiter.
        if settings.APP_MODE not in {"production", "demo"}:
            return await call_next(request)

        if request.method != "POST" or request.url.path not in self._protected_paths:
            return await call_next(request)

        forwarded = request.headers.get("X-Forwarded-For", "").split(",", 1)[0].strip()
        client_ip = forwarded or (request.client.host if request.client else "unknown")
        key = f"{client_ip}:{request.url.path}"
        now = monotonic()
        attempts = self._attempts[key]
        cutoff = now - settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        while attempts and attempts[0] < cutoff:
            attempts.popleft()

        if len(attempts) >= settings.LOGIN_RATE_LIMIT_ATTEMPTS:
            retry_after = max(1, int(settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS - (now - attempts[0])))
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Too many authentication attempts. Please try again shortly."},
                headers={"Retry-After": str(retry_after)},
            )

        attempts.append(now)
        return await call_next(request)


class DemoSafetyMiddleware(BaseHTTPMiddleware):
    """Keep public demo sessions away from destructive and administrative APIs."""

    _blocked_fragments = ("/admin", "/roles", "/users", "/invitations", "/export", "/secrets")

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if settings.is_demo and (
            request.method == "DELETE"
            or any(fragment in request.url.path.lower() for fragment in self._blocked_fragments)
        ):
            return JSONResponse(
                status_code=status.HTTP_403_FORBIDDEN,
                content={"detail": "This action is disabled in the public demo."},
            )
        return await call_next(request)
