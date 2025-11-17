from fastapi import FastAPI, Depends, BackgroundTasks, Query
from fastapi.middleware.cors import CORSMiddleware
from .database import get_db, engine
from .models import Base
from .jobspy_scraper import scrape_with_jobspy  # New import
from .crud import upsert_jobs
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, func
from .models import Job
from typing import Optional, List
import asyncio

app = FastAPI(title="Job-scraper API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.post("/scrape/run")
async def run_scrape(
    background: BackgroundTasks,
    search_term: str = Query(default="software engineer", description="Job search term"),
    location: Optional[str] = Query(default=None, description="Location (e.g., 'San Francisco, CA')"),
    sites: Optional[List[str]] = Query(default=None, description="Sites to scrape: indeed, linkedin, zip_recruiter, glassdoor, google"),
    results_wanted: int = Query(default=50, description="Results per site"),
    hours_old: Optional[int] = Query(default=None, description="Filter jobs by hours since posted"),
    is_remote: Optional[bool] = Query(default=None, description="Filter for remote jobs"),
    job_type: Optional[str] = Query(default=None, description="fulltime, parttime, internship, contract"),
    country: str = Query(default="USA", description="Country for Indeed/Glassdoor"),
    db: AsyncSession = Depends(get_db)
):
    """Trigger a job scrape using JobSpy"""
    background.add_task(
        _scrape_and_store,
        db,
        search_term=search_term,
        location="San Diego, CA",
        site_name=sites,
        results_wanted=results_wanted,
        hours_old=hours_old,
        is_remote=is_remote,
        job_type=job_type,
        country_indeed=country,
    )
    return {
        "status": "started",
        "search_term": search_term,
        "location": location,
        "sites": sites or ["indeed", "linkedin", "zip_recruiter"],
    }


async def _scrape_and_store(
    db: AsyncSession,
    search_term: str,
    location: Optional[str] = None,
    site_name: Optional[List[str]] = None,
    results_wanted: int = 50,
    hours_old: Optional[int] = None,
    is_remote: Optional[bool] = None,
    job_type: Optional[str] = None,
    country_indeed: str = "USA",
):
    """Scrape jobs using JobSpy and store in database"""
    # Run JobSpy scraping in a thread pool since it's synchronous
    import asyncio
    from concurrent.futures import ThreadPoolExecutor
    
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor() as executor:
        all_jobs = await loop.run_in_executor(
            executor,
            scrape_with_jobspy,
            search_term,
            location,
            site_name,
            results_wanted,
            hours_old,
            is_remote,
            job_type,
            country_indeed,
        )
    
    if all_jobs:
        inserted = await upsert_jobs(db, all_jobs)
        print(f"Inserted {inserted} new jobs from JobSpy")
    else:
        print("No jobs to insert")


# Keep existing endpoints unchanged
@app.get("/jobs")
async def list_jobs(limit: int = 50, db: AsyncSession = Depends(get_db)):
    q = await db.execute(
        text("SELECT id, company, title, location, skills, post_url FROM jobs ORDER BY created_at DESC LIMIT :limit"),
        {"limit": limit},
    )
    rows = q.fetchall()
    return [dict(r._mapping) for r in rows]


@app.get("/skills/aggregate")
async def skill_aggregate(days: int = 30, db: AsyncSession = Depends(get_db)):
    # Detect database type from the session's bind
    db_engine = db.bind if hasattr(db, 'bind') else engine
    db_url = str(db_engine.url)
    
    if 'postgresql' in db_url or 'postgres' in db_url:
        # PostgreSQL query - use interval multiplication
        q = await db.execute(
            text("""
                select jsonb_array_elements_text(skills::jsonb) as skill, count(*) as cnt
                from jobs
                where created_at > now() - (INTERVAL '1 day' * :days)
                group by skill order by cnt desc
            """),
            {"days": days},
        )
    else:
        # SQLite-compatible query
        q = await db.execute(
            text("""
                SELECT 
                    json_each.value as skill,
                    COUNT(*) as cnt
                FROM jobs, json_each(jobs.skills)
                WHERE datetime(jobs.created_at) > datetime('now', '-' || :days || ' days')
                GROUP BY skill
                ORDER BY cnt DESC
            """),
            {"days": days},
        )
    return [{"skill": r.skill, "count": r.cnt} for r in q.fetchall()]