"""Database-backed idempotency for irreversible ERP commands."""

import hashlib
import json
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enterprise import IdempotencyRecord


class IdempotencyConflict(ValueError):
    pass


def request_digest(payload: object) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(encoded).hexdigest()


async def reserve_command(
    db: AsyncSession,
    *,
    actor_id: int,
    scope: str,
    key: str,
    payload: object,
) -> tuple[IdempotencyRecord, bool]:
    digest = request_digest(payload)
    result = await db.execute(
        select(IdempotencyRecord)
        .where(
            IdempotencyRecord.actor_id == actor_id,
            IdempotencyRecord.scope == scope,
            IdempotencyRecord.idempotency_key == key,
        )
        .with_for_update()
    )
    existing = result.scalar_one_or_none()
    if existing:
        if existing.request_hash != digest:
            raise IdempotencyConflict("Idempotency key was already used with a different request")
        return existing, False

    record = IdempotencyRecord(
        actor_id=actor_id,
        scope=scope,
        idempotency_key=key,
        request_hash=digest,
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    db.add(record)
    await db.flush()
    return record, True
