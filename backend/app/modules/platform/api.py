import asyncio
from datetime import UTC, datetime
import hashlib
from pathlib import Path
import re
from urllib.parse import quote
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Query, Request, Response, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.database import get_db
from app.api.concurrency import parse_if_match, set_etag
from app.middleware.auth import get_current_user_id
from app.middleware.permission_checker import require_permission
from app.middleware.permission_checker import get_user_permissions
from app.models.enterprise import Attachment, AuditEvent, Organization, OutboxMessage, Site
from app.modules.platform.infrastructure.object_storage import ObjectStorageUnavailable, S3ObjectStorage, get_object_storage
from app.schemas.attachments import AttachmentPage, AttachmentResponse
from app.schemas.enterprise import OrganizationCreate, OrganizationPage, OrganizationResponse, OrganizationUpdate, SiteCreate, SiteResponse

router = APIRouter(prefix="/api/v1/platform", tags=["ERP platform"], dependencies=[Depends(get_current_user_id)])

_ALLOWED_ATTACHMENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "text/csv",
    "text/plain",
}
_ATTACHMENT_ENTITY_PERMISSIONS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "rfq": (("sales.rfq.read",), ("sales.rfq.write",)),
    "quotation": (("sales.quotation.read",), ("sales.quotation.write",)),
    "sales_order": (("sales.orders.read",), ("sales.orders.create", "sales.orders.update")),
    "manufacturing_order": (("mfg.orders.read",), ("mfg.orders.create", "mfg.orders.update")),
    "inspection": (("qa.inspection.read",), ("qa.inspection.perform",)),
    "ncr": (("qa.ncr.read",), ("qa.ncr.write",)),
    "purchase_order": (("proc.po.read",), ("proc.po.write",)),
    "item": (("platform.master.read", "inv.component.read"), ("admin.organization.manage", "inv.component.write")),
}


async def _require_attachment_scope(
    db: AsyncSession, user_id: int, entity_type: str, *, write: bool
) -> None:
    contract = _ATTACHMENT_ENTITY_PERMISSIONS.get(entity_type)
    if contract is None:
        raise HTTPException(status_code=422, detail="Unsupported attachment entity type")
    permissions = await get_user_permissions(user_id, db)
    platform_permission = "platform.attachments.write" if write else "platform.attachments.read"
    required = contract[1 if write else 0]
    if "*" not in permissions and platform_permission not in permissions and not any(
        permission in permissions for permission in required
    ):
        raise HTTPException(status_code=403, detail="Permission denied for attachments on this document type")


def _attachment_digest(source, maximum: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    source.seek(0)
    while chunk := source.read(1024 * 1024):
        size += len(chunk)
        if size > maximum:
            raise ValueError("Attachment exceeds the configured size limit")
        digest.update(chunk)
    source.seek(0)
    return digest.hexdigest(), size


def _safe_filename(value: str) -> str:
    name = Path(value).name
    name = re.sub(r"[\x00-\x1f\x7f]+", "", name).strip()
    if not name or name in {".", ".."}:
        raise HTTPException(status_code=422, detail="Attachment filename is invalid")
    return name[:255]


def _iter_object(body):
    try:
        for chunk in iter(lambda: body.read(1024 * 1024), b""):
            yield chunk
    finally:
        body.close()


@router.get("/organizations", response_model=OrganizationPage, dependencies=[Depends(require_permission("platform.master.read"))])
async def list_organizations(
    page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100), db: AsyncSession = Depends(get_db)
) -> OrganizationPage:
    total = await db.scalar(select(func.count()).select_from(Organization).where(~Organization.is_archived)) or 0
    result = await db.execute(select(Organization).where(~Organization.is_archived).order_by(Organization.code).offset((page - 1) * page_size).limit(page_size))
    return OrganizationPage(items=list(result.scalars()), total=total, page=page, page_size=page_size)


@router.post("/organizations", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("admin.organization.manage"))])
async def create_organization(payload: OrganizationCreate, response: Response, db: AsyncSession = Depends(get_db)) -> Organization:
    organization = Organization(**payload.model_dump())
    db.add(organization)
    await db.flush()
    set_etag(response, organization.row_version)
    return organization


@router.get("/organizations/{organization_public_id}", response_model=OrganizationResponse, dependencies=[Depends(require_permission("platform.master.read"))])
async def get_organization(organization_public_id: UUID, response: Response, db: AsyncSession = Depends(get_db)) -> Organization:
    organization = await db.scalar(select(Organization).where(Organization.public_id == organization_public_id, ~Organization.is_archived))
    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    set_etag(response, organization.row_version)
    return organization


@router.patch("/organizations/{organization_public_id}", response_model=OrganizationResponse, dependencies=[Depends(require_permission("admin.organization.manage"))])
async def update_organization(
    organization_public_id: UUID,
    payload: OrganizationUpdate,
    response: Response,
    if_match: str = Header(alias="If-Match"),
    db: AsyncSession = Depends(get_db),
) -> Organization:
    expected_version = parse_if_match(if_match)
    organization = await db.scalar(
        select(Organization)
        .where(Organization.public_id == organization_public_id, ~Organization.is_archived)
        .with_for_update()
    )
    if organization is None:
        raise HTTPException(status_code=404, detail="Organization not found")
    if organization.row_version != expected_version:
        raise HTTPException(status_code=412, detail="Organization was changed by another user; reload before saving")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(organization, field, value)
    organization.row_version += 1
    await db.flush()
    set_etag(response, organization.row_version)
    return organization


@router.post("/organizations/{organization_public_id}/sites", response_model=SiteResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("admin.organization.manage"))])
async def create_site(organization_public_id: UUID, payload: SiteCreate, db: AsyncSession = Depends(get_db)) -> Site:
    organization = await db.scalar(select(Organization).where(Organization.public_id == organization_public_id, ~Organization.is_archived))
    if organization is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Organization not found")
    site = Site(organization_id=organization.id, **payload.model_dump())
    db.add(site)
    await db.flush()
    return site


@router.get(
    "/attachments",
    response_model=AttachmentPage,
)
async def list_attachments(
    entity_type: str = Query(min_length=1, max_length=64),
    entity_public_id: UUID = Query(),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
) -> AttachmentPage:
    await _require_attachment_scope(db, user_id, entity_type, write=False)
    filters = (
        Attachment.entity_type == entity_type,
        Attachment.entity_public_id == str(entity_public_id),
        ~Attachment.is_archived,
        Attachment.status == "ready",
    )
    total = await db.scalar(select(func.count()).select_from(Attachment).where(*filters)) or 0
    rows = await db.scalars(
        select(Attachment)
        .where(*filters)
        .order_by(Attachment.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return AttachmentPage(items=list(rows), total=total, page=page, page_size=page_size)


@router.post(
    "/attachments",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_attachment(
    request: Request,
    entity_type: str = Form(min_length=1, max_length=64),
    entity_public_id: UUID = Form(),
    file: UploadFile = File(),
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
    storage: S3ObjectStorage = Depends(get_object_storage),
) -> Attachment:
    from app.config.settings import settings

    content_type = (file.content_type or "application/octet-stream").lower()
    await _require_attachment_scope(db, user_id, entity_type, write=True)
    if not (content_type.startswith("image/") or content_type in _ALLOWED_ATTACHMENT_TYPES):
        raise HTTPException(status_code=415, detail="This attachment type is not allowed")
    filename = _safe_filename(file.filename or "attachment")
    try:
        sha256, size_bytes = await asyncio.to_thread(
            _attachment_digest, file.file, settings.OBJECT_STORAGE_MAX_BYTES
        )
    except ValueError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    attachment_id = uuid4()
    object_key = f"{entity_type}/{entity_public_id}/{attachment_id}/{filename}"
    try:
        await asyncio.to_thread(
            storage.put,
            object_key,
            file.file,
            content_type=content_type,
            sha256=sha256,
        )
        attachment = Attachment(
            public_id=attachment_id,
            entity_type=entity_type,
            entity_public_id=str(entity_public_id),
            object_key=object_key,
            original_filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            sha256=sha256,
            status="ready",
            uploaded_by_id=user_id,
        )
        db.add(attachment)
        now = datetime.now(UTC)
        db.add(
            AuditEvent(
                occurred_at=now,
                actor_id=user_id,
                action="attachment.created",
                entity_type=entity_type,
                entity_public_id=str(entity_public_id),
                request_id=getattr(request.state, "request_id", None),
                after={"attachment_public_id": str(attachment_id), "filename": filename, "sha256": sha256},
            )
        )
        db.add(
            OutboxMessage(
                event_id=str(uuid4()),
                topic="platform.attachment.created.v1",
                payload={"attachment_public_id": str(attachment_id), "entity_type": entity_type, "entity_public_id": str(entity_public_id)},
                status="pending",
                attempts=0,
                available_at=now,
            )
        )
        await db.commit()
        await db.refresh(attachment)
        return attachment
    except ObjectStorageUnavailable as exc:
        await db.rollback()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception:
        await db.rollback()
        try:
            await asyncio.to_thread(storage.delete, object_key)
        except ObjectStorageUnavailable:
            pass
        raise
    finally:
        await file.close()


@router.get(
    "/attachments/{attachment_public_id}/content",
)
async def download_attachment(
    attachment_public_id: UUID,
    db: AsyncSession = Depends(get_db),
    storage: S3ObjectStorage = Depends(get_object_storage),
    user_id: int = Depends(get_current_user_id),
):
    attachment = await db.scalar(
        select(Attachment).where(
            Attachment.public_id == attachment_public_id,
            ~Attachment.is_archived,
            Attachment.status == "ready",
        )
    )
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    await _require_attachment_scope(db, user_id, attachment.entity_type, write=False)
    try:
        body = await asyncio.to_thread(storage.get, attachment.object_key)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=410, detail="Attachment content is no longer available") from exc
    except ObjectStorageUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    disposition = f"attachment; filename*=UTF-8''{quote(attachment.original_filename)}"
    return StreamingResponse(
        _iter_object(body),
        media_type=attachment.content_type,
        headers={"Content-Disposition": disposition, "Content-Length": str(attachment.size_bytes)},
    )


@router.delete(
    "/attachments/{attachment_public_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def archive_attachment(
    attachment_public_id: UUID,
    request: Request,
    if_match: str = Header(alias="If-Match"),
    db: AsyncSession = Depends(get_db),
    user_id: int = Depends(get_current_user_id),
) -> Response:
    expected_version = parse_if_match(if_match)
    attachment = await db.scalar(
        select(Attachment).where(Attachment.public_id == attachment_public_id).with_for_update()
    )
    if attachment is None or attachment.is_archived:
        raise HTTPException(status_code=404, detail="Attachment not found")
    await _require_attachment_scope(db, user_id, attachment.entity_type, write=True)
    if attachment.row_version != expected_version:
        raise HTTPException(status_code=412, detail="Attachment metadata changed; reload before archiving")
    attachment.is_archived = True
    attachment.row_version += 1
    db.add(
        AuditEvent(
            occurred_at=datetime.now(UTC),
            actor_id=user_id,
            action="attachment.archived",
            entity_type=attachment.entity_type,
            entity_public_id=attachment.entity_public_id,
            request_id=getattr(request.state, "request_id", None),
            before={"attachment_public_id": str(attachment.public_id), "archived": False},
            after={"attachment_public_id": str(attachment.public_id), "archived": True},
        )
    )
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
