from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Table,
    ForeignKey,
    Boolean,
    JSON,
)
from sqlalchemy.orm import relationship, declarative_base
import datetime

Base = declarative_base()


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    company = Column(String, index=True)
    source = Column(String)  # greenhouse/lever/workday/other
    external_id = Column(String, index=True)  # unique id from provider
    title = Column(String)
    location = Column(String, index=True)
    post_url = Column(String)
    description = Column(Text)
    posted_at = Column(DateTime, default=datetime.datetime.utcnow)
    raw_json = Column(JSON, nullable=True)
    dedup_hash = Column(String, index=True)  # optional dedupe key
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    # Optionally store extracted skills as JSON
    skills = Column(JSON, default=[])
