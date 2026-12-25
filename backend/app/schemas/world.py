"""Pydantic schemas for Storyverse V0.4 World Builder."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class LocationTypeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(default="Custom", max_length=60)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Location type name cannot be empty.")
        return c


class LocationTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str
    is_custom: bool


class CustomUnitItem(BaseModel):
    label: str = Field(..., min_length=1, max_length=100)
    value: str = Field(default="", max_length=500)


class PlanetDetailsSchema(BaseModel):
    planet_type: str = ""
    diameter: str = ""
    gravity: str = ""
    atmosphere: str = ""
    temperature_range: str = ""
    day_length: str = ""
    year_length: str = ""
    moon_count: str = ""
    surface_composition: str = ""
    water_coverage: str = ""
    land_coverage: str = ""
    climate: str = ""
    ecosystem: str = ""
    population: str = ""
    native_species: str = ""
    civilizations_note: str = ""
    political_structure: str = ""
    technology_level: str = ""
    environmental_dangers: str = ""
    landmarks: str = ""
    historical_events: str = ""
    additional_notes: str = ""
    custom_units: list[CustomUnitItem] = Field(default_factory=list)


class LocationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    location_type: str = Field(default="Region", max_length=100)
    universe_id: int | None = None
    parent_location_id: int | None = None
    sort_order: int | None = Field(default=None, ge=1)
    short_summary: str = ""
    description: str = ""
    physical_characteristics: str = ""
    environmental_conditions: str = ""
    climate: str = ""
    geography: str = ""
    size_dimensions: str = ""
    population: str = ""
    known_inhabitants: str = ""
    political_status: str = ""
    current_condition: str = ""
    historical_notes: str = ""
    notes_references: str = ""
    tags: str = ""
    canon_status: str = "Confirmed"

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Location name cannot be empty.")
        return c


class LocationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    location_type: str | None = Field(default=None, max_length=100)
    universe_id: int | None = None
    unassign_universe: bool = False
    parent_location_id: int | None = None
    make_root: bool = False
    sort_order: int | None = Field(default=None, ge=1)
    short_summary: str | None = None
    description: str | None = None
    physical_characteristics: str | None = None
    environmental_conditions: str | None = None
    climate: str | None = None
    geography: str | None = None
    size_dimensions: str | None = None
    population: str | None = None
    known_inhabitants: str | None = None
    political_status: str | None = None
    current_condition: str | None = None
    historical_notes: str | None = None
    notes_references: str | None = None
    tags: str | None = None
    canon_status: str | None = None


class LocationReorderRequest(BaseModel):
    location_ids: list[int] = Field(..., min_length=1)


class LocationDeleteRequest(BaseModel):
    mode: Literal["promote", "delete_children"] = "promote"
    confirm: bool = False


class BreadcrumbItem(BaseModel):
    id: int
    name: str
    location_type: str


class MapMarkerCreate(BaseModel):
    linked_location_id: int | None = None
    label: str = Field(..., min_length=1, max_length=160)
    x_percent: float = Field(..., ge=0.0, le=100.0)
    y_percent: float = Field(..., ge=0.0, le=100.0)
    notes: str = ""


class MapMarkerRead(BaseModel):
    id: int
    map_id: int
    linked_location_id: int | None = None
    linked_location_name: str | None = None
    label: str
    x_percent: float
    y_percent: float
    notes: str


class MapAssetRead(BaseModel):
    id: int
    location_id: int
    title: str
    map_type: str
    image_path: str
    notes: str
    is_organizational_aid: bool
    markers: list[MapMarkerRead] = Field(default_factory=list)
    created_at: datetime


class LocationSummaryRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    parent_location_id: int | None = None
    parent_location_name: str | None = None
    name: str
    location_type: str
    sort_order: int
    short_summary: str
    description: str
    cover_image_path: str | None = None
    tags: str
    canon_status: str
    child_count: int = 0
    civilization_count: int = 0
    species_count: int = 0
    character_count: int = 0
    hierarchy_path: str = ""
    updated_at: datetime


class LinkedCivItem(BaseModel):
    link_id: int
    civilization_id: int
    name: str
    status: str
    technology_level: str
    notes: str = ""


class LinkedSpeciesItem(BaseModel):
    link_id: int
    species_id: int
    name: str
    classification: str
    status: str
    notes: str = ""


class LinkedCharacterItem(BaseModel):
    link_id: int
    character_id: int
    full_name: str
    category: str
    status: str
    relation_type: str
    notes: str = ""


class LocationDetailRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    parent_location_id: int | None = None
    parent_location_name: str | None = None
    name: str
    location_type: str
    sort_order: int
    short_summary: str
    description: str
    cover_image_path: str | None = None
    physical_characteristics: str
    environmental_conditions: str
    climate: str
    geography: str
    size_dimensions: str
    population: str
    known_inhabitants: str
    political_status: str
    current_condition: str
    historical_notes: str
    notes_references: str
    tags: str
    canon_status: str
    breadcrumbs: list[BreadcrumbItem] = Field(default_factory=list)
    planet_details: PlanetDetailsSchema | None = None
    children: list[LocationSummaryRead] = Field(default_factory=list)
    civilizations: list[LinkedCivItem] = Field(default_factory=list)
    species: list[LinkedSpeciesItem] = Field(default_factory=list)
    characters: list[LinkedCharacterItem] = Field(default_factory=list)
    maps: list[MapAssetRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class LocationTreeNode(BaseModel):
    id: int
    name: str
    location_type: str
    universe_id: int | None = None
    parent_location_id: int | None = None
    sort_order: int
    children: list["LocationTreeNode"] = Field(default_factory=list)


# ---------- Civilizations ----------

class CivilizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    universe_id: int | None = None
    primary_location_id: int | None = None
    description: str = ""
    origin: str = ""
    species_composition: str = ""
    government_type: str = ""
    leadership_structure: str = ""
    social_hierarchy: str = ""
    culture: str = ""
    traditions: str = ""
    customs: str = ""
    language: str = ""
    religion_beliefs: str = ""
    technology_level: str = ""
    military_structure: str = ""
    economy: str = ""
    political_ideology: str = ""
    historical_background: str = ""
    major_achievements: str = ""
    major_conflicts: str = ""
    current_condition: str = ""
    status: str = "Active"
    tags: str = ""
    canon_status: str = "Confirmed"

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Civilization name cannot be empty.")
        return c


class CivilizationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    universe_id: int | None = None
    unassign_universe: bool = False
    primary_location_id: int | None = None
    clear_primary_location: bool = False
    description: str | None = None
    origin: str | None = None
    species_composition: str | None = None
    government_type: str | None = None
    leadership_structure: str | None = None
    social_hierarchy: str | None = None
    culture: str | None = None
    traditions: str | None = None
    customs: str | None = None
    language: str | None = None
    religion_beliefs: str | None = None
    technology_level: str | None = None
    military_structure: str | None = None
    economy: str | None = None
    political_ideology: str | None = None
    historical_background: str | None = None
    major_achievements: str | None = None
    major_conflicts: str | None = None
    current_condition: str | None = None
    status: str | None = None
    tags: str | None = None
    canon_status: str | None = None


class CivilizationRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    primary_location_id: int | None = None
    primary_location_name: str | None = None
    name: str
    description: str
    origin: str
    species_composition: str
    government_type: str
    leadership_structure: str
    social_hierarchy: str
    culture: str
    traditions: str
    customs: str
    language: str
    religion_beliefs: str
    technology_level: str
    military_structure: str
    economy: str
    political_ideology: str
    historical_background: str
    major_achievements: str
    major_conflicts: str
    current_condition: str
    status: str
    tags: str
    cover_image_path: str | None = None
    canon_status: str
    locations: list[dict] = Field(default_factory=list)
    characters: list[dict] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# ---------- Species ----------

class SpeciesCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    universe_id: int | None = None
    homeworld_id: int | None = None
    alt_names: str = ""
    classification: str = ""
    description: str = ""
    origin: str = ""
    physical_characteristics: str = ""
    biological_characteristics: str = ""
    lifespan: str = ""
    reproduction_method: str = ""
    abilities: str = ""
    weaknesses: str = ""
    intelligence_characteristics: str = ""
    behaviour: str = ""
    culture: str = ""
    evolutionary_history: str = ""
    population_info: str = ""
    status: str = "Existing"
    tags: str = ""
    additional_notes: str = ""
    canon_status: str = "Confirmed"

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Species name cannot be empty.")
        return c


class SpeciesUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    universe_id: int | None = None
    unassign_universe: bool = False
    homeworld_id: int | None = None
    clear_homeworld: bool = False
    alt_names: str | None = None
    classification: str | None = None
    description: str | None = None
    origin: str | None = None
    physical_characteristics: str | None = None
    biological_characteristics: str | None = None
    lifespan: str | None = None
    reproduction_method: str | None = None
    abilities: str | None = None
    weaknesses: str | None = None
    intelligence_characteristics: str | None = None
    behaviour: str | None = None
    culture: str | None = None
    evolutionary_history: str | None = None
    population_info: str | None = None
    status: str | None = None
    tags: str | None = None
    additional_notes: str | None = None
    canon_status: str | None = None


class SpeciesRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    homeworld_id: int | None = None
    homeworld_name: str | None = None
    name: str
    alt_names: str
    classification: str
    description: str
    origin: str
    physical_characteristics: str
    biological_characteristics: str
    lifespan: str
    reproduction_method: str
    abilities: str
    weaknesses: str
    intelligence_characteristics: str
    behaviour: str
    culture: str
    evolutionary_history: str
    population_info: str
    status: str
    tags: str
    image_path: str | None = None
    additional_notes: str
    canon_status: str
    locations: list[dict] = Field(default_factory=list)
    characters: list[dict] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# ---------- Association Link Payloads ----------

class LinkLocationCivRequest(BaseModel):
    location_id: int
    civilization_id: int
    notes: str = ""


class LinkLocationSpeciesRequest(BaseModel):
    location_id: int
    species_id: int
    notes: str = ""


class LinkCharacterLocationRequest(BaseModel):
    character_id: int
    location_id: int
    relation_type: str = "Important Location"
    notes: str = ""


class LinkCharacterSpeciesRequest(BaseModel):
    character_id: int
    species_id: int
    notes: str = ""


class LinkCharacterCivRequest(BaseModel):
    character_id: int
    civilization_id: int
    role_note: str = ""
