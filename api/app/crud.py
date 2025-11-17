from sqlalchemy import select
from .models import Job
from .skill_extract import extract_skills
import hashlib
from datetime import datetime


async def job_exists(session, dedup_hash):
    q = select(Job).where(Job.dedup_hash == dedup_hash)
    res = await session.execute(q)
    return res.scalars().first() is not None


def make_dedup_hash(company, external_id, title):
    key = f"{company}|{external_id}|{title}"
    return hashlib.md5(key.encode()).hexdigest()


async def upsert_jobs(session, jobs_list):
    inserted = 0
    for j in jobs_list:
        dedup = make_dedup_hash(j["company"], j["external_id"], j["title"])
        exists = await job_exists(session, dedup)
        if exists:
            continue
        skills = extract_skills(j.get("description", ""))
        
        # Handle posted_at - use provided value or default to now
        posted_at = j.get("posted_at")
        if posted_at is None:
            posted_at = datetime.utcnow()
        elif isinstance(posted_at, str):
            # If it's a string, try to parse it
            try:
                from dateutil import parser
                posted_at = parser.parse(posted_at)
            except:
                posted_at = datetime.utcnow()
        
        job = Job(
            company=j.get("company"),
            source=j.get("source"),
            external_id=j.get("external_id"),
            title=j.get("title"),
            location=j.get("location"),
            post_url=j.get("post_url"),
            description=j.get("description"),
            raw_json=j.get("raw"),
            dedup_hash=dedup,
            skills=skills,
            posted_at=posted_at,
        )
        session.add(job)
        inserted += 1
    await session.commit()
    return inserted