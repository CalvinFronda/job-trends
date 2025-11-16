import pytest
from app.crud import upsert_jobs, make_dedup_hash, job_exists
from app.models import Job, Base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = sessionmaker(
    test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="function")
async def db_session():
    """Create a test database session"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestSessionLocal() as session:
        yield session
    
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.mark.asyncio
async def test_make_dedup_hash():
    """Test deduplication hash generation"""
    hash1 = make_dedup_hash("company1", "id1", "title1")
    hash2 = make_dedup_hash("company1", "id1", "title1")
    hash3 = make_dedup_hash("company2", "id1", "title1")
    
    assert hash1 == hash2  # Same inputs = same hash
    assert hash1 != hash3  # Different inputs = different hash


@pytest.mark.asyncio
async def test_upsert_jobs_inserts_new(db_session):
    """Test that new jobs are inserted"""
    jobs = [
        {
            "company": "test_company",
            "source": "greenhouse",
            "external_id": "123",
            "title": "Software Engineer",
            "location": "SF",
            "post_url": "https://example.com/job",
            "description": "Python and React required",
            "raw": {}
        }
    ]
    
    inserted = await upsert_jobs(db_session, jobs)
    assert inserted == 1
    
    # Verify job was inserted
    from sqlalchemy import select
    result = await db_session.execute(select(Job))
    jobs_in_db = result.scalars().all()
    assert len(jobs_in_db) == 1
    assert jobs_in_db[0].title == "Software Engineer"


@pytest.mark.asyncio
async def test_upsert_jobs_skips_duplicates(db_session):
    """Test that duplicate jobs are not inserted"""
    jobs = [
        {
            "company": "test_company",
            "source": "greenhouse",
            "external_id": "123",
            "title": "Software Engineer",
            "location": "SF",
            "post_url": "https://example.com/job",
            "description": "Python required",
            "raw": {}
        }
    ]
    
    # Insert first time
    inserted1 = await upsert_jobs(db_session, jobs)
    assert inserted1 == 1
    
    # Try to insert same job again
    inserted2 = await upsert_jobs(db_session, jobs)
    assert inserted2 == 0  # Should skip duplicate