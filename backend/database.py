"""SQLAlchemy engine/session setup. SQLite for local dev; the models below
use only portable SQLAlchemy types so the same code works against
PostgreSQL in production by just changing DATABASE_URL."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import get_settings

settings = get_settings()

# Make sure the sqlite data directory exists.
if settings.database_url.startswith("sqlite"):
    os.makedirs("data", exist_ok=True)

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables. Safe to call repeatedly."""
    from backend import models  # noqa: F401  (registers models on Base)
    Base.metadata.create_all(bind=engine)
