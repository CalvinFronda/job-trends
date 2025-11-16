from fastapi import FastAPI, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from .database import get_db, engine
from .models import Base
from .scrapers import scrape_greenhouse, scrape_lever, scrape_workday
from .crud import upsert_jobs
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, func
from .models import Job
import asyncio

app = FastAPI(title="Job-scraper API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# create tables on startup
@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# Example company list - add the companies you want
COMPANIES = [
    {"provider": "greenhouse", "slug": "stripe"},
    {"provider": "greenhouse", "slug": "airbnb"},
    {"provider": "lever", "slug": "notion"},
    # Add workday URLs:
    {
        "provider": "workday",
        "url": "https://company.wd1.myworkdayjobs.com/wday/cxs/company/Careers/jobs",
    },
]


@app.post("/scrape/run")
async def run_scrape(background: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    # run in background so endpoint returns quickly
    background.add_task(_scrape_and_store, db)
    return {"status": "started"}


async def _scrape_and_store(db: AsyncSession):
    all_jobs = []
    for c in COMPANIES:
        try:
            if c["provider"] == "greenhouse":
                all_jobs.extend(scrape_greenhouse(c["slug"]))
            elif c["provider"] == "lever":
                all_jobs.extend(scrape_lever(c["slug"]))
            elif c["provider"] == "workday":
                all_jobs.extend(scrape_workday(c["url"]))
        except Exception as e:
            print("scrape error for", c, e)
    inserted = await upsert_jobs(db, all_jobs)
    print(f"Inserted {inserted} new jobs")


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