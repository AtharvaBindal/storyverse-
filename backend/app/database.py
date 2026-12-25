"""Database engine, session management, and Alembic migration runner.

SQLite foreign keys are disabled by default per connection, so we attach a
connect listener that enables `PRAGMA foreign_keys=ON` and WAL mode for safer
concurrent reads and crash resilience.
"""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import ALEMBIC_INI_PATH, BACKEND_DIR, DB_PATH, ensure_directories, get_database_url


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _configure_sqlite_connection(dbapi_connection, _connection_record) -> None:
    """Apply safe SQLite PRAGMAs on every new connection."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def create_db_engine(db_path: Path | None = None) -> Engine:
    """Create a configured SQLAlchemy engine for the SQLite database."""
    target = (db_path or DB_PATH).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    db_engine = create_engine(
        get_database_url(target),
        connect_args={"check_same_thread": False},
        future=True,
    )
    event.listen(db_engine, "connect", _configure_sqlite_connection)
    return db_engine


engine: Engine = create_db_engine(DB_PATH)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def rebind_engine(db_path: Path | None = None) -> None:
    """Dispose existing connections and rebind engine/SessionLocal (used after restore)."""
    global engine
    engine.dispose()
    engine = create_db_engine(db_path or DB_PATH)
    SessionLocal.configure(bind=engine)


def dispose_engine() -> None:
    """Close all pooled connections cleanly."""
    engine.dispose()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations(db_path: Path | None = None) -> None:
    """Apply pending Alembic migrations without destroying existing data."""
    ensure_directories()
    target = (db_path or DB_PATH).resolve()
    alembic_cfg = Config(str(ALEMBIC_INI_PATH))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    alembic_cfg.set_main_option("sqlalchemy.url", get_database_url(target))
    command.upgrade(alembic_cfg, "head")
