"""Durable PostgreSQL outbox worker.

Run as ``python -m app.worker`` in a dedicated container. Handlers are
idempotent consumers; unregistered events are retained for operational review.
"""

import asyncio
import logging
import os
import socket
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from sqlalchemy import and_, or_, select

from app.config.database import AsyncSessionLocal, close_db
from app.models.enterprise import OutboxMessage

logger = logging.getLogger(__name__)
Handler = Callable[[dict], Awaitable[None]]
HANDLERS: dict[str, Handler] = {}
WORKER_ID = f"{socket.gethostname()}:{os.getpid()}"


def retry_delay(attempts: int) -> timedelta:
    """Bound retry delay to one hour while preserving exponential backoff."""
    return timedelta(seconds=min(3600, 2 ** max(1, attempts) * 5))


def handles(topic: str):
    def register(handler: Handler) -> Handler:
        if topic in HANDLERS:
            raise RuntimeError(f"Duplicate outbox handler for {topic}")
        HANDLERS[topic] = handler
        return handler
    return register


@handles("finance.journal.posted")
async def project_posted_journal(payload: dict) -> None:
    """Confirm delivery to downstream projections; adapters may subscribe later."""
    logger.info("journal_posted_event_delivered", extra={"journal_id": payload.get("journal_id")})


async def claim_batch(limit: int = 25) -> list[int]:
    async with AsyncSessionLocal() as db, db.begin():
        now = datetime.now(UTC)
        stale_before = now - timedelta(minutes=5)
        result = await db.execute(
            select(OutboxMessage)
            .where(
                or_(
                    and_(OutboxMessage.status == "pending", OutboxMessage.available_at <= now),
                    and_(OutboxMessage.status == "processing", OutboxMessage.locked_at < stale_before),
                )
            )
            .order_by(OutboxMessage.created_at)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        messages = list(result.scalars())
        claimed: list[int] = []
        for message in messages:
            if message.attempts >= 8:
                message.status = "dead"
                message.last_error = "Worker lease expired after maximum delivery attempts"
                message.locked_at = None
                message.locked_by = None
                continue
            message.status = "processing"
            message.locked_at = now
            message.locked_by = WORKER_ID
            message.attempts += 1
            claimed.append(message.id)
        return claimed


async def process_message(message_id: int) -> None:
    async with AsyncSessionLocal() as db:
        message = await db.get(OutboxMessage, message_id)
        if message is None or message.locked_by != WORKER_ID:
            return
        handler = HANDLERS.get(message.topic)
        try:
            if handler is None:
                raise RuntimeError(f"No outbox handler registered for {message.topic}")
            await handler(message.payload)
            message.status = "processed"
            message.processed_at = datetime.now(UTC)
            message.last_error = None
        except Exception as exc:
            logger.exception("Outbox delivery failed", extra={"event_id": message.event_id, "topic": message.topic})
            message.status = "dead" if message.attempts >= 8 else "pending"
            message.available_at = datetime.now(UTC) + retry_delay(message.attempts)
            message.last_error = str(exc)[:4000]
            message.locked_at = None
            message.locked_by = None
        await db.commit()


async def run() -> None:
    try:
        while True:
            message_ids = await claim_batch()
            if not message_ids:
                await asyncio.sleep(2)
                continue
            await asyncio.gather(*(process_message(message_id) for message_id in message_ids))
    finally:
        await close_db()


if __name__ == "__main__":
    asyncio.run(run())
