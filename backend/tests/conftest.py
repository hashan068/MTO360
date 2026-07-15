"""
Pytest configuration and fixtures for integration tests
"""
import asyncio
import pytest
from typing import AsyncGenerator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.models.base import Base
import app.models as _models_register # Ensure all models are registered on Base
from app.config.database import get_db, get_sync_db


# Test database URL (using SQLite in-memory with shared cache to allow async and sync sessions to share connection)
TEST_DATABASE_URL = "sqlite+aiosqlite:///file:testdb?mode=memory&cache=shared&uri=true"
TEST_SYNC_DATABASE_URL = "sqlite:///file:testdb?mode=memory&cache=shared&uri=true"

# Create test engines
test_engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    future=True,
)

test_sync_engine = create_engine(
    TEST_SYNC_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create test session factories
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

TestSyncSessionLocal = sessionmaker(
    bind=test_sync_engine,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)





@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create a fresh database session for each test."""
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()

    # Drop tables after test
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create a test client with database session override."""

    async def override_get_db():
        yield db_session

    def override_get_sync_db():
        db = TestSyncSessionLocal()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_sync_db] = override_get_sync_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        follow_redirects=True
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def auth_headers(client: AsyncClient, db_session: AsyncSession) -> dict:
    """Create an authenticated user and return auth headers."""
    from app.middleware.auth import get_password_hash
    from app.models.user import User

    # Create test user
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=get_password_hash("testpass123"),
        is_active=True,
        is_staff=True,
        is_superuser=True,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Login to get token
    response = await client.post(
        "/api/token",
        json={"username": "testuser", "password": "testpass123"}
    )

    assert response.status_code == 200
    token = response.json()["access"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def test_customer(db_session: AsyncSession):
    """Create a test customer."""
    from app.models.sales import Customer

    customer = Customer(
        name="Test Customer Inc.",
        email="customer@test.com",
        phone="123-456-7890",
        street_address="123 Test St",
        city="Test City",
        is_active=True,
    )
    db_session.add(customer)
    await db_session.commit()
    await db_session.refresh(customer)

    return customer


@pytest.fixture
async def test_products(db_session: AsyncSession):
    """Create test products."""
    from app.models.sales import Product, InverterTypeEnum

    products = [
        Product(
            name="Product A",
            model_number="MODEL-A",
            description="Test Product A",
            price=100.00,
            inverter_type=InverterTypeEnum.PURE_SINE_WAVE,
            power_rating=1000,
            frequency=50.0,
            efficiency=90.0,
            surge_power=2000,
            warranty_years=5,
            input_voltage=12.0,
            output_voltage=230.0,
        ),
        Product(
            name="Product B",
            model_number="MODEL-B",
            description="Test Product B",
            price=200.00,
            inverter_type=InverterTypeEnum.PURE_SINE_WAVE,
            power_rating=2000,
            frequency=50.0,
            efficiency=92.0,
            surge_power=4000,
            warranty_years=5,
            input_voltage=24.0,
            output_voltage=230.0,
        ),
    ]

    for product in products:
        db_session.add(product)

    await db_session.commit()

    for product in products:
        await db_session.refresh(product)

    return products
