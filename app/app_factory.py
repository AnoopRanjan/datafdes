"""FastAPI application factory with lifespan DB initialization and seeding."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import APP_SUBTITLE, APP_TITLE
from app.database import SessionLocal, init_db
from app.routers import api, pages
from app.seed import seed_all

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite schema and populate seed curriculum on startup."""
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title=f"{APP_TITLE} — {APP_SUBTITLE}",
        version="1.0.0",
        lifespan=lifespan,
    )
    application.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
    application.include_router(pages.router)
    application.include_router(api.router)
    return application
