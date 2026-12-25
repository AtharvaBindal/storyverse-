"""Pytest fixtures providing a fully isolated temporary database per test."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Create a fresh isolated Storyverse app + SQLite DB for every test."""
    data_dir = tmp_path / "data"
    uploads_dir = data_dir / "uploads"
    backups_dir = tmp_path / "backups"
    db_path = data_dir / "storyverse.db"

    monkeypatch.setenv("STORYVERSE_DATA_DIR", str(data_dir))
    monkeypatch.setenv("STORYVERSE_UPLOAD_DIR", str(uploads_dir))
    monkeypatch.setenv("STORYVERSE_BACKUP_DIR", str(backups_dir))
    monkeypatch.setenv("STORYVERSE_DB_PATH", str(db_path))

    import app.config as config
    import app.database as database
    import app.utils.file_utils as file_utils
    import app.main as main_module

    # Update module-level resolved paths to the isolated tmp directory
    monkeypatch.setattr(config, "DATA_DIR", data_dir.resolve())
    monkeypatch.setattr(config, "UPLOAD_DIR", uploads_dir.resolve())
    monkeypatch.setattr(config, "BACKUP_DIR", backups_dir.resolve())
    monkeypatch.setattr(config, "DB_PATH", db_path.resolve())
    monkeypatch.setattr(database, "DB_PATH", db_path.resolve())
    monkeypatch.setattr(file_utils, "UPLOAD_DIR", uploads_dir.resolve())

    config.ensure_directories()
    database.rebind_engine(db_path)

    test_app = main_module.create_app()
    with TestClient(test_app) as test_client:
        yield test_client

    database.dispose_engine()


@pytest.fixture()
def sample_png_bytes() -> bytes:
    """Minimal valid 1x1 PNG image bytes for upload validation tests."""
    return (
        b"\x89PNG\r\n\x1a\n"
        b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4"
        b"\x00\x00\x00\rIDATx\x9cc`\x00\x00\x00\x02\x00\x01H\xaf\xa4q"
        b"\x00\x00\x00\x00IEND\xaeB`\x82"
    )
