"""
Database configuration and session management
"""
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker
from typing import AsyncGenerator, Generator

from app.config.settings import settings


# Create async engine
engine_kwargs = {
    "echo": settings.DEBUG,
    "future": True,
    "pool_pre_ping": True,
}
if "sqlite" not in settings.get_database_url():
    engine_kwargs["pool_size"] = 10
    engine_kwargs["max_overflow"] = 20

engine = create_async_engine(
    settings.get_database_url(),
    **engine_kwargs
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


_sync_url = settings.get_database_url().replace("+asyncpg", "").replace("+aiosqlite", "")
_sync_kwargs = {
    "pool_pre_ping": True,
}
if "sqlite" not in _sync_url:
    _sync_kwargs["pool_size"] = 5

_sync_engine = create_engine(_sync_url, **_sync_kwargs)
SyncSessionLocal = sessionmaker(bind=_sync_engine, autocommit=False, autoflush=False)


def get_sync_db() -> Generator[Session, None, None]:
    """Sync DB session for quality module (uses legacy .query() ORM style)."""
    db = SyncSessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency to get database session
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Validate connectivity; schema changes are exclusively Alembic-owned."""
    async with engine.connect() as conn:
        await conn.execute(text("SELECT 1"))


async def close_db():
    """Close database connections"""
    await engine.dispose()

