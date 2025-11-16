import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.database import get_db
from app.models import Job, Base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
import os


# Test database URL (use in-memory SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


async def override_get_db():
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture(scope="function")
async def setup_db():
    """Create tables for each test"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(setup_db):
    """Create test client with database override"""
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_jobs_empty(client):
    """Test listing jobs when database is empty"""
    response = await client.get("/jobs?limit=10")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_skill_aggregate_empty(client):
    """Test skill aggregation when no jobs exist"""
    response = await client.get("/skills/aggregate?days=30")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_scrape_endpoint(client):
    """Test that scrape endpoint accepts requests"""
    response = await client.post("/scrape/run")
    assert response.status_code == 200
    assert response.json()["status"] == "started"