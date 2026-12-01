"""SQLAlchemy database engine, session factory, and initialization helpers."""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL


class Base(DeclarativeBase):
    """Base ORM class for all academy models."""


def create_academy_engine(database_url: str = DATABASE_URL):
    """Create a SQLAlchemy engine configured for SQLite or custom URLs."""
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args, future=True)


engine = create_academy_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(target_engine=engine) -> None:
    """Create all database tables if they do not yet exist."""
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=target_engine)
