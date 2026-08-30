from __future__ import annotations
from sqlalchemy import create_engine, Column, String, Float, Integer, JSON, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
import datetime

DB_PATH = "sqlite:///./depthwizard.db"
engine = create_engine(DB_PATH, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


class Job(Base):
    __tablename__ = "jobs"
    id = Column(String, primary_key=True)
    status = Column(String, default="queued")  # queued|depth|segmentation|calibration|mesh|done|error
    progress = Column(Integer, default=0)
    error = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    is_metric = Column(Integer, default=0)
    notes = Column(String, default="")
    buildings_json = Column(JSON, default=list)
    dem_source = Column(String, default="none")


def init_db():
    Base.metadata.create_all(bind=engine)
