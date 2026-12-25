"""Service layer for application settings and runtime info (V0.2)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

import app.config as config
from app.models.character import Character
from app.models.lore import LoreEntry
from app.models.part import Part
from app.models.project import Project
from app.models.relationship import Bloodline, CharacterRelationship
from app.models.series import Series
from app.models.settings import ApplicationSettings
from app.models.story import Chapter, Scene
from app.models.timeline import Event, Timeline, TimeSystem
from app.models.universe import Universe
from app.models.world import Civilization, Location, Species
from app.schemas.dashboard import StorageStats
from app.schemas.settings import AppInfoResponse, SettingsFullResponse, SettingsRead, SettingsUpdate
from app.utils.file_utils import format_bytes, get_directory_size_bytes, get_file_size_bytes
from app.utils.time_utils import utc_now


def measure_storage() -> StorageStats:
    """Reliably measure actual on-disk storage used by Storyverse."""
    db_path = config.DB_PATH
    db_bytes = (
        get_file_size_bytes(db_path)
        + get_file_size_bytes(Path(f"{db_path}-wal"))
        + get_file_size_bytes(Path(f"{db_path}-shm"))
    )
    uploads_bytes = get_directory_size_bytes(config.UPLOAD_DIR)
    backups_bytes = get_directory_size_bytes(config.BACKUP_DIR)
    total_bytes = db_bytes + uploads_bytes + backups_bytes

    return StorageStats(
        database_bytes=db_bytes,
        database_formatted=format_bytes(db_bytes),
        uploads_bytes=uploads_bytes,
        uploads_formatted=format_bytes(uploads_bytes),
        backups_bytes=backups_bytes,
        backups_formatted=format_bytes(backups_bytes),
        total_bytes=total_bytes,
        total_formatted=format_bytes(total_bytes),
        measured=True,
    )


def get_or_create_settings(db: Session) -> ApplicationSettings:
    """Return the persisted settings row, creating default settings if absent."""
    settings = db.scalar(select(ApplicationSettings).order_by(ApplicationSettings.id.asc()))
    if settings is None:
        now = utc_now()
        settings = ApplicationSettings(
            theme=config.DEFAULT_THEME,
            created_at=now,
            updated_at=now,
        )
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def get_app_info(db: Session) -> AppInfoResponse:
    storage = measure_storage()
    universe_count = int(db.scalar(select(func.count(Universe.id))) or 0)
    series_count = int(db.scalar(select(func.count(Series.id))) or 0)
    project_count = int(db.scalar(select(func.count(Project.id))) or 0)
    part_count = int(db.scalar(select(func.count(Part.id))) or 0)
    character_count = int(db.scalar(select(func.count(Character.id))) or 0)
    location_count = int(db.scalar(select(func.count(Location.id))) or 0)
    civilization_count = int(db.scalar(select(func.count(Civilization.id))) or 0)
    species_count = int(db.scalar(select(func.count(Species.id))) or 0)
    lore_count = int(db.scalar(select(func.count(LoreEntry.id))) or 0)
    relationship_count = int(db.scalar(select(func.count(CharacterRelationship.id))) or 0)
    bloodline_count = int(db.scalar(select(func.count(Bloodline.id))) or 0)
    event_count = int(db.scalar(select(func.count(Event.id))) or 0)
    timeline_count = int(db.scalar(select(func.count(Timeline.id))) or 0)
    time_system_count = int(db.scalar(select(func.count(TimeSystem.id))) or 0)
    chapter_count = int(db.scalar(select(func.count(Chapter.id))) or 0)
    scene_count = int(db.scalar(select(func.count(Scene.id))) or 0)
    total_word_count = int(db.scalar(select(func.coalesce(func.sum(Chapter.word_count), 0))) or 0)
    return AppInfoResponse(
        app_name=config.APP_NAME,
        version=config.APP_VERSION,
        edition=config.APP_EDITION,
        server_host=config.SERVER_HOST,
        server_port=config.SERVER_PORT,
        database_path=str(config.DB_PATH),
        data_dir=str(config.DATA_DIR),
        uploads_dir=str(config.UPLOAD_DIR),
        backups_dir=str(config.BACKUP_DIR),
        database_exists=config.DB_PATH.is_file(),
        database_size_bytes=storage.database_bytes,
        database_size_formatted=storage.database_formatted,
        uploads_size_bytes=storage.uploads_bytes,
        uploads_size_formatted=storage.uploads_formatted,
        backups_size_bytes=storage.backups_bytes,
        backups_size_formatted=storage.backups_formatted,
        total_storage_bytes=storage.total_bytes,
        total_storage_formatted=storage.total_formatted,
        universe_count=universe_count,
        series_count=series_count,
        project_count=project_count,
        part_count=part_count,
        character_count=character_count,
        location_count=location_count,
        civilization_count=civilization_count,
        species_count=species_count,
        lore_count=lore_count,
        relationship_count=relationship_count,
        bloodline_count=bloodline_count,
        event_count=event_count,
        timeline_count=timeline_count,
        time_system_count=time_system_count,
        chapter_count=chapter_count,
        scene_count=scene_count,
        total_word_count=total_word_count,
    )


def get_full_settings(db: Session) -> SettingsFullResponse:
    settings = get_or_create_settings(db)
    return SettingsFullResponse(
        settings=SettingsRead.model_validate(settings),
        info=get_app_info(db),
    )


def update_settings(db: Session, data: SettingsUpdate) -> SettingsRead:
    settings = get_or_create_settings(db)
    settings.theme = data.theme
    settings.updated_at = utc_now()
    db.commit()
    db.refresh(settings)
    return SettingsRead.model_validate(settings)
