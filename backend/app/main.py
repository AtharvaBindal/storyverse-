"""Storyverse FastAPI application entry point.

Serves both the REST API (/api/*) and the offline-first frontend static files
on http://127.0.0.1:8765. Runs Alembic migrations non-destructively at startup.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

import app.config as config
from app.database import SessionLocal, dispose_engine, run_migrations
from app.routers import ai, characters, continuity, dashboard, lore, parts, projects, relationships, search, series, settings, stories, timeline, universes, worlds
from app.services.settings_service import get_or_create_settings


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize directories, run Alembic migrations, and ensure default settings."""
    config.ensure_directories()
    run_migrations(config.DB_PATH)
    with SessionLocal() as db:
        get_or_create_settings(db)
    yield
    dispose_engine()


def create_app() -> FastAPI:
    application = FastAPI(
        title=f"{config.APP_NAME} API",
        version=config.APP_VERSION,
        description="Local-first worldbuilding and novel-management platform (V1.0 Master AI Integration Ready).",
        lifespan=lifespan,
    )

    @application.get("/api/health", tags=["System"])
    def health_check() -> dict:
        return {
            "status": "ok",
            "app": config.APP_NAME,
            "version": config.APP_VERSION,
            "edition": config.APP_EDITION,
        }

    # Modular API routers
    application.include_router(dashboard.router)
    application.include_router(universes.router)
    application.include_router(series.router)
    application.include_router(projects.router)
    application.include_router(parts.router)
    application.include_router(characters.router)
    application.include_router(worlds.router)
    application.include_router(lore.router)
    application.include_router(relationships.router)
    application.include_router(timeline.router)
    application.include_router(stories.router)
    application.include_router(continuity.router)
    application.include_router(ai.router)
    application.include_router(search.router)
    application.include_router(settings.router)

    # Ensure static directories exist before mounting
    config.ensure_directories()

    # Serve uploaded cover images safely
    application.mount(
        "/uploads",
        StaticFiles(directory=str(config.UPLOAD_DIR)),
        name="uploads",
    )

    # Serve frontend assets
    frontend_dir = config.FRONTEND_DIR
    if frontend_dir.is_dir():
        for subdir in ("css", "js", "assets"):
            target = frontend_dir / subdir
            if target.is_dir():
                application.mount(
                    f"/{subdir}",
                    StaticFiles(directory=str(target)),
                    name=subdir,
                )

    @application.get("/", include_in_schema=False)
    def serve_index():
        index_file = config.FRONTEND_DIR / "index.html"
        if not index_file.is_file():
            raise HTTPException(status_code=404, detail="Frontend index.html not found.")
        return FileResponse(index_file)

    return application


app = create_app()
