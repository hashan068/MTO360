"""Stable RFC-style problem responses for every API failure."""

from collections import defaultdict
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException


def problem(
    request: Request,
    *,
    status: int,
    title: str,
    detail: str,
    code: str,
    field_errors: dict[str, list[str]] | None = None,
    retryable: bool = False,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        media_type="application/problem+json",
        headers=headers,
        content={
            "type": f"https://mto360.example/problems/{code}",
            "title": title,
            "status": status,
            "detail": detail,
            "code": code,
            "field_errors": field_errors or {},
            "request_id": getattr(request.state, "request_id", None),
            "retryable": retryable,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    from app.modules.platform.infrastructure.object_storage import ObjectStorageUnavailable

    @app.exception_handler(ObjectStorageUnavailable)
    async def object_storage_handler(request: Request, exc: ObjectStorageUnavailable) -> JSONResponse:
        return problem(
            request,
            status=503,
            title="Storage unavailable",
            detail=str(exc),
            code="object_storage_unavailable",
            retryable=True,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        fields: dict[str, list[str]] = defaultdict(list)
        for error in exc.errors():
            path = ".".join(str(part) for part in error["loc"] if part not in {"body", "query", "path"})
            fields[path or "request"].append(error["msg"])
        return problem(
            request,
            status=422,
            title="Validation failed",
            detail="One or more fields are invalid.",
            code="validation_failed",
            field_errors=dict(fields),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        titles = {400: "Invalid request", 401: "Authentication required", 403: "Permission denied", 404: "Not found", 409: "Conflict", 412: "Precondition failed"}
        detail: Any = exc.detail
        return problem(
            request,
            status=exc.status_code,
            title=titles.get(exc.status_code, "Request failed"),
            detail=str(detail),
            code={401: "unauthorized", 403: "forbidden", 404: "not_found", 409: "conflict", 412: "stale_version"}.get(exc.status_code, "request_failed"),
            headers=dict(exc.headers or {}),
        )

    @app.exception_handler(IntegrityError)
    async def integrity_handler(request: Request, _exc: IntegrityError) -> JSONResponse:
        return problem(
            request,
            status=409,
            title="Data conflict",
            detail="The requested change conflicts with an existing or referenced record.",
            code="integrity_conflict",
        )
