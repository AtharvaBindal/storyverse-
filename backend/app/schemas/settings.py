"""Pydantic schemas for Settings, Backup, Restore, and JSON Export/Import (V0.2)."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ThemeName = Literal["cosmic", "nebula", "eclipse"]


class SettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    theme: ThemeName
    created_at: datetime
    updated_at: datetime


class SettingsUpdate(BaseModel):
    theme: ThemeName


class AppInfoResponse(BaseModel):
    app_name: str
    version: str
    edition: str
    server_host: str
    server_port: int
    database_path: str
    data_dir: str
    uploads_dir: str
    backups_dir: str
    database_exists: bool
    database_size_bytes: int
    database_size_formatted: str
    uploads_size_bytes: int
    uploads_size_formatted: str
    backups_size_bytes: int
    backups_size_formatted: str
    total_storage_bytes: int
    total_storage_formatted: str
    universe_count: int
    series_count: int = 0
    project_count: int
    part_count: int = 0
    character_count: int = 0
    location_count: int = 0
    civilization_count: int = 0
    species_count: int = 0
    lore_count: int = 0
    relationship_count: int = 0
    bloodline_count: int = 0
    event_count: int = 0
    timeline_count: int = 0
    time_system_count: int = 0
    chapter_count: int = 0
    scene_count: int = 0
    total_word_count: int = 0


class SettingsFullResponse(BaseModel):
    settings: SettingsRead
    info: AppInfoResponse


class BackupItem(BaseModel):
    filename: str
    path: str
    size_bytes: int
    size_formatted: str
    created_at: datetime


class BackupCreateRequest(BaseModel):
    custom_directory: str | None = Field(default=None, max_length=500)


class BackupCreateResponse(BaseModel):
    backup: BackupItem
    message: str


class RestoreRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    confirm: bool = False


class RestoreResponse(BaseModel):
    restored_from: str
    safety_backup: BackupItem
    universe_count: int
    series_count: int = 0
    project_count: int
    part_count: int = 0
    character_count: int = 0
    location_count: int = 0
    civilization_count: int = 0
    species_count: int = 0
    lore_count: int = 0
    relationship_count: int = 0
    bloodline_count: int = 0
    message: str


class ExportDataPayload(BaseModel):
    format: str = "storyverse-export"
    schema_version: int = 10
    app_version: str
    exported_at: datetime
    universes: list[dict[str, Any]]
    series: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]]
    parts: list[dict[str, Any]] = Field(default_factory=list)
    characters: list[dict[str, Any]] = Field(default_factory=list)
    location_types: list[dict[str, Any]] = Field(default_factory=list)
    locations: list[dict[str, Any]] = Field(default_factory=list)
    civilizations: list[dict[str, Any]] = Field(default_factory=list)
    species: list[dict[str, Any]] = Field(default_factory=list)
    world_links: dict[str, list[dict[str, Any]]] = Field(default_factory=dict)
    maps: list[dict[str, Any]] = Field(default_factory=list)
    lore_categories: list[dict[str, Any]] = Field(default_factory=list)
    lore_entries: list[dict[str, Any]] = Field(default_factory=list)
    lore_relationships: list[dict[str, Any]] = Field(default_factory=list)
    relationship_types: list[dict[str, Any]] = Field(default_factory=list)
    character_relationships: list[dict[str, Any]] = Field(default_factory=list)
    bloodlines: list[dict[str, Any]] = Field(default_factory=list)
    inherited_traits: list[dict[str, Any]] = Field(default_factory=list)
    character_trait_expressions: list[dict[str, Any]] = Field(default_factory=list)
    time_systems: list[dict[str, Any]] = Field(default_factory=list)
    time_conversions: list[dict[str, Any]] = Field(default_factory=list)
    timelines: list[dict[str, Any]] = Field(default_factory=list)
    events: list[dict[str, Any]] = Field(default_factory=list)
    event_relationships: list[dict[str, Any]] = Field(default_factory=list)
    character_experienced_time: list[dict[str, Any]] = Field(default_factory=list)
    character_knowledge_records: list[dict[str, Any]] = Field(default_factory=list)
    chapters: list[dict[str, Any]] = Field(default_factory=list)
    treatment_templates: list[dict[str, Any]] = Field(default_factory=list)
    plot_threads: list[dict[str, Any]] = Field(default_factory=list)
    continuity_issues: list[dict[str, Any]] = Field(default_factory=list)
    settings: dict[str, Any] | None = None


class ImportRequest(BaseModel):
    payload: dict[str, Any]
    duplicate_strategy: Literal["skip", "rename"] = "skip"
    import_theme: bool = False


class ImportSummary(BaseModel):
    schema_version_detected: int = 6
    universes_imported: int
    universes_skipped: int
    universes_renamed: int
    series_imported: int = 0
    series_skipped: int = 0
    series_renamed: int = 0
    projects_imported: int
    projects_skipped: int
    projects_renamed: int
    parts_imported: int = 0
    parts_skipped: int = 0
    parts_renamed: int = 0
    characters_imported: int = 0
    characters_skipped: int = 0
    characters_renamed: int = 0
    locations_imported: int = 0
    civilizations_imported: int = 0
    species_imported: int = 0
    lore_imported: int = 0
    relationships_imported: int = 0
    bloodlines_imported: int = 0
    traits_imported: int = 0
    time_systems_imported: int = 0
    timelines_imported: int = 0
    events_imported: int = 0
    chapters_imported: int = 0
    warnings: list[str] = Field(default_factory=list)
    message: str
