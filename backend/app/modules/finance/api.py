from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config.database import get_db
from app.api.concurrency import parse_if_match, set_etag
from app.middleware.auth import get_current_user_id
from app.middleware.permission_checker import require_permission
from app.models.finance import Journal, JournalEntry
from app.modules.finance.application.journal_service import JournalInvariantError, post_journal
from app.modules.platform.application.idempotency import IdempotencyConflict, reserve_command
from app.schemas.enterprise import JournalCreate, JournalResponse

router = APIRouter(prefix="/api/v1/finance", tags=["Finance"], dependencies=[Depends(get_current_user_id)])


@router.post("/journals", response_model=JournalResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_permission("finance.journal.create"))])
async def create_journal(payload: JournalCreate, response: Response, db: AsyncSession = Depends(get_db)) -> Journal:
    data = payload.model_dump(exclude={"entries"})
    if data.get("source_public_id") is not None:
        data["source_public_id"] = str(data["source_public_id"])
    journal = Journal(**data)
    journal.entries = [JournalEntry(line_number=index, **entry.model_dump()) for index, entry in enumerate(payload.entries, 1)]
    db.add(journal)
    await db.flush()
    set_etag(response, journal.row_version)
    return journal


@router.get("/journals/{journal_public_id}", response_model=JournalResponse, dependencies=[Depends(require_permission("finance.journal.read"))])
async def get_journal(journal_public_id: UUID, response: Response, db: AsyncSession = Depends(get_db)) -> Journal:
    result = await db.execute(select(Journal).where(Journal.public_id == journal_public_id).options(selectinload(Journal.entries)))
    journal = result.scalar_one_or_none()
    if journal is None:
        raise HTTPException(status_code=404, detail="Journal not found")
    set_etag(response, journal.row_version)
    return journal


@router.post("/journals/{journal_public_id}/post", response_model=JournalResponse, dependencies=[Depends(require_permission("finance.journal.post"))])
async def post_journal_command(
    journal_public_id: UUID,
    request: Request,
    response: Response,
    idempotency_key: str = Header(min_length=16, max_length=128, alias="Idempotency-Key"),
    if_match: str = Header(alias="If-Match"),
    actor_id: int = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> Journal:
    try:
        record, is_new = await reserve_command(db, actor_id=actor_id, scope="finance.journal.post", key=idempotency_key, payload={"journal_public_id": str(journal_public_id)})
        if not is_new and record.response_body:
            result = await db.execute(select(Journal).where(Journal.public_id == journal_public_id).options(selectinload(Journal.entries)))
            journal = result.scalar_one()
            set_etag(response, journal.row_version)
            return journal
        journal = await post_journal(db, journal_public_id=journal_public_id, actor_id=actor_id, request_id=getattr(request.state, "request_id", None), expected_version=parse_if_match(if_match))
        record.response_status = 200
        record.response_body = {"journal_public_id": str(journal.public_id), "status": journal.status}
        set_etag(response, journal.row_version)
        return journal
    except (JournalInvariantError, IdempotencyConflict) as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
