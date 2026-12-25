"""Pydantic schemas for Dashboard overview (V0.2)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.project import ProjectRead
from app.schemas.universe import UniverseRead


class StorageStats(BaseModel):
    database_bytes: int
    database_formatted: str
    uploads_bytes: int
    uploads_formatted: str
    backups_bytes: int
    backups_formatted: str
    total_bytes: int
    total_formatted: str
    measured: bool = True


class ActivityItem(BaseModel):
    entity_type: str  # "universe" | "series" | "book" | "project" | "part"
    display_type: str
    id: int
    title: str
    subtitle: str
    status: str | None = None
    universe_id: int | None = None
    series_id: int | None = None
    project_id: int | None = None
    timestamp: datetime


class CharacterSummaryMini(BaseModel):
    id: int
    full_name: str
    category: str
    status: str
    universe_name: str | None = None
    profile_image_path: str | None = None
    created_at: datetime
    updated_at: datetime


class LocationSummaryMini(BaseModel):
    id: int
    name: str
    location_type: str
    universe_name: str | None = None
    updated_at: datetime


class LoreSummaryMini(BaseModel):
    id: int
    name: str
    category: str
    canon_status: str
    universe_name: str | None = None
    updated_at: datetime


class BloodlineSummaryMini(BaseModel):
    id: int
    name: str
    status: str
    universe_name: str | None = None
    branch_count: int = 0
    member_count: int = 0
    updated_at: datetime


class DashboardStats(BaseModel):
    total_universes: int
    total_series: int = 0
    total_projects: int
    total_books: int = 0
    total_standalone_projects: int = 0
    total_parts: int = 0
    total_characters: int = 0
    total_locations: int = 0
    total_planets: int = 0
    total_dimensions: int = 0
    total_civilizations: int = 0
    total_species: int = 0
    total_lore: int = 0
    power_systems: int = 0
    technologies: int = 0
    artifacts: int = 0
    factions: int = 0
    universal_laws: int = 0
    confirmed_canon: int = 0
    provisional_canon: int = 0
    total_relationships: int = 0
    total_family_connections: int = 0
    total_bloodlines: int = 0
    total_bloodline_branches: int = 0
    active_bloodlines: int = 0
    extinct_bloodlines: int = 0
    resurrected_bloodlines: int = 0
    total_time_systems: int = 0
    total_timelines: int = 0
    total_events: int = 0
    disputed_events: int = 0
    total_knowledge_records: int = 0
    temporal_warnings_count: int = 0
    total_chapters: int = 0
    total_scenes: int = 0
    total_word_count: int = 0
    open_continuity_issues: int = 0
    total_plot_threads: int = 0
    pending_ai_proposals: int = 0
    characters_by_category: dict[str, int] = Field(default_factory=dict)
    characters_by_status: dict[str, int] = Field(default_factory=dict)
    unassigned_projects: int
    recently_updated_count: int
    recently_updated_window_days: int
    storage: StorageStats


class DashboardResponse(BaseModel):
    stats: DashboardStats
    recent_projects: list[ProjectRead]
    recent_universes: list[UniverseRead]
    recent_activity: list[ActivityItem] = Field(default_factory=list)
    recently_accessed: list[ActivityItem] = Field(default_factory=list)
    recent_characters_created: list[CharacterSummaryMini] = Field(default_factory=list)
    recent_characters_updated: list[CharacterSummaryMini] = Field(default_factory=list)
    recent_locations: list[LocationSummaryMini] = Field(default_factory=list)
    recent_lore: list[LoreSummaryMini] = Field(default_factory=list)
    recent_lineages: list[BloodlineSummaryMini] = Field(default_factory=list)
