"""Safe SQLite backup and restore service (supports V0.1, V0.2, and V0.3 backups).

Uses SQLite's online backup API (`Connection.backup`) so backups are atomic and
never corrupt the active database. Restores validate integrity and core tables,
create a mandatory pre-restore safety backup, swap the DB cleanly, and run
Alembic migrations non-destructively so older V0.1/V0.2 backups auto-upgrade.
"""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import app.config as config
from app.database import dispose_engine, rebind_engine, run_migrations
from app.schemas.settings import BackupItem, RestoreResponse
from app.utils.file_utils import format_bytes, is_safe_sqlite_filename
from app.utils.time_utils import format_timestamp_for_filename

REQUIRED_CORE_TABLES = {"universes", "projects", "application_settings"}


def _build_backup_item(path: Path) -> BackupItem:
    stat = path.stat()
    return BackupItem(
        filename=path.name,
        path=str(path.resolve()),
        size_bytes=stat.st_size,
        size_formatted=format_bytes(stat.st_size),
        created_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc),
    )


def _sqlite_online_backup(source_db: Path, destination_db: Path) -> None:
    destination_db.parent.mkdir(parents=True, exist_ok=True)
    src = sqlite3.connect(str(source_db), timeout=10.0)
    dst = sqlite3.connect(str(destination_db), timeout=10.0)
    try:
        src.backup(dst)
        dst.commit()
    finally:
        dst.close()
        src.close()


def validate_sqlite_backup(candidate_path: Path) -> tuple[int, int, int, int, int, int, int, int, int, int]:
    """Validate a Storyverse SQLite backup.

    Returns counts for (universes, series, projects, parts, characters,
    locations, civilizations, species, lore_entries, relationships).
    """
    if not candidate_path.is_file():
        raise ValueError("Backup file does not exist.")
    if candidate_path.stat().st_size < 100:
        raise ValueError("Backup file is too small to be a valid SQLite database.")
    if candidate_path.read_bytes()[:16] != b"SQLite format 3\x00":
        raise ValueError("Selected file is not a valid SQLite database.")

    try:
        conn = sqlite3.connect(f"file:{candidate_path.as_posix()}?mode=ro", uri=True, timeout=5.0)
    except sqlite3.Error as exc:
        raise ValueError(f"Could not open backup database: {exc}") from exc

    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchone()
        if not integrity or integrity[0] != "ok":
            raise ValueError("Backup database failed SQLite integrity check.")

        tables = {
            row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        }
        missing = REQUIRED_CORE_TABLES - tables
        if missing:
            raise ValueError(f"Backup is missing required Storyverse table(s): {', '.join(sorted(missing))}.")

        def count_if(tbl: str) -> int:
            return int(conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]) if tbl in tables else 0

        return (
            count_if("universes"),
            count_if("series"),
            count_if("projects"),
            count_if("parts"),
            count_if("characters"),
            count_if("locations"),
            count_if("civilizations"),
            count_if("species"),
            count_if("lore_entries"),
            count_if("character_relationships"),
        )
    except sqlite3.Error as exc:
        raise ValueError(f"Backup validation failed: {exc}") from exc
    finally:
        conn.close()


def create_backup(prefix: str = "storyverse_backup", custom_directory: str | None = None) -> BackupItem:
    config.ensure_directories()
    if not config.DB_PATH.is_file():
        raise FileNotFoundError("Active database file was not found.")

    target_dir = config.BACKUP_DIR
    if custom_directory and custom_directory.strip():
        candidate_dir = Path(custom_directory.strip()).expanduser()
        if not candidate_dir.is_absolute():
            raise ValueError("Custom backup location must be a full folder path.")
        try:
            candidate_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ValueError(f"Cannot create or write to backup folder: {exc}") from exc
        if not candidate_dir.is_dir():
            raise ValueError("Custom backup location is not a valid directory.")
        target_dir = candidate_dir.resolve()

    destination = target_dir / f"{prefix}_{format_timestamp_for_filename()}.db"
    _sqlite_online_backup(config.DB_PATH, destination)
    return _build_backup_item(destination)


def list_backups() -> list[BackupItem]:
    config.BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    items = [_build_backup_item(p) for p in config.BACKUP_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".db"]
    items.sort(key=lambda item: item.created_at, reverse=True)
    return items


def resolve_backup_path(filename: str) -> Path:
    if not is_safe_sqlite_filename(filename):
        raise ValueError("Invalid backup filename.")
    candidate = (config.BACKUP_DIR / filename).resolve()
    if candidate.parent != config.BACKUP_DIR.resolve():
        raise ValueError("Invalid backup path.")
    if not candidate.is_file():
        raise FileNotFoundError(f"Backup '{filename}' not found.")
    return candidate


def _replace_active_database(validated_source: Path, source_label: str) -> RestoreResponse:
    uni_cnt, ser_cnt, proj_cnt, part_cnt, char_cnt, loc_cnt, civ_cnt, sp_cnt, lore_cnt, rel_cnt = validate_sqlite_backup(validated_source)
    safety_backup = create_backup(prefix="pre_restore_safety")
    dispose_engine()

    db_path = config.DB_PATH
    temp_target = db_path.parent / f".restore_tmp_{format_timestamp_for_filename()}.db"
    try:
        shutil.copy2(validated_source, temp_target)
        for suffix in ("-wal", "-shm", "-journal"):
            sidecar = Path(f"{db_path}{suffix}")
            if sidecar.exists():
                try:
                    sidecar.unlink()
                except OSError:
                    pass
        temp_target.replace(db_path)
    finally:
        if temp_target.exists():
            try:
                temp_target.unlink()
            except OSError:
                pass
        rebind_engine(db_path)

    run_migrations(db_path)

    return RestoreResponse(
        restored_from=source_label,
        safety_backup=safety_backup,
        universe_count=uni_cnt,
        series_count=ser_cnt,
        project_count=proj_cnt,
        part_count=part_cnt,
        character_count=char_cnt,
        location_count=loc_cnt,
        civilization_count=civ_cnt,
        species_count=sp_cnt,
        lore_count=lore_cnt,
        relationship_count=rel_cnt,
        message=(
            f"Database restored from '{source_label}'. "
            f"A safety backup of your previous database was saved as '{safety_backup.filename}'."
        ),
    )


def restore_from_backup_filename(filename: str, confirm: bool) -> RestoreResponse:
    if not confirm:
        raise ValueError("Database restore requires explicit confirmation.")
    return _replace_active_database(resolve_backup_path(filename), filename)


def restore_from_uploaded_bytes(filename: str | None, content: bytes, confirm: bool) -> RestoreResponse:
    if not confirm:
        raise ValueError("Database restore requires explicit confirmation.")
    if not content:
        raise ValueError("Uploaded backup file is empty.")
    safe_label = Path(filename or "uploaded_backup.db").name
    if not safe_label.lower().endswith(".db"):
        raise ValueError("Uploaded backup file must have a .db extension.")

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
        tmp.write(content)
        temp_path = Path(tmp.name)

    try:
        return _replace_active_database(temp_path, safe_label)
    finally:
        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
