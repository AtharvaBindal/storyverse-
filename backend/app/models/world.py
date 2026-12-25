"""World Builder ORM models (V0.4).

Flexible cosmology, location hierarchy, planet details, civilizations, species,
character-world links, and offline visual maps with markers.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time_utils import utc_now

if TYPE_CHECKING:
    from app.models.character import Character
    from app.models.universe import Universe


class LocationType(Base):
    __tablename__ = "location_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    category: Mapped[str] = mapped_column(String(60), nullable=False, default="Custom")
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )


class Location(Base):
    __tablename__ = "locations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    parent_location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    location_type: Mapped[str] = mapped_column(String(100), nullable=False, default="Region", index=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    short_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    physical_characteristics: Mapped[str] = mapped_column(Text, nullable=False, default="")
    environmental_conditions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    climate: Mapped[str] = mapped_column(Text, nullable=False, default="")
    geography: Mapped[str] = mapped_column(Text, nullable=False, default="")
    size_dimensions: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    population: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    known_inhabitants: Mapped[str] = mapped_column(Text, nullable=False, default="")
    political_status: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    current_condition: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    historical_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes_references: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    last_accessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )

    universe: Mapped["Universe | None"] = relationship("Universe")
    parent: Mapped["Location | None"] = relationship(
        "Location", remote_side="Location.id", back_populates="children"
    )
    children: Mapped[list["Location"]] = relationship("Location", back_populates="parent")
    planet_details: Mapped["PlanetDetails | None"] = relationship(
        "PlanetDetails", back_populates="location", uselist=False, cascade="all, delete-orphan"
    )
    maps: Mapped[list["MapAsset"]] = relationship(
        "MapAsset", back_populates="location", cascade="all, delete-orphan"
    )


class PlanetDetails(Base):
    __tablename__ = "planet_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    planet_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    diameter: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    gravity: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    atmosphere: Mapped[str] = mapped_column(Text, nullable=False, default="")
    temperature_range: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    day_length: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    year_length: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    moon_count: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    surface_composition: Mapped[str] = mapped_column(Text, nullable=False, default="")
    water_coverage: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    land_coverage: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    climate: Mapped[str] = mapped_column(Text, nullable=False, default="")
    ecosystem: Mapped[str] = mapped_column(Text, nullable=False, default="")
    population: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    native_species: Mapped[str] = mapped_column(Text, nullable=False, default="")
    civilizations_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    political_structure: Mapped[str] = mapped_column(Text, nullable=False, default="")
    technology_level: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    environmental_dangers: Mapped[str] = mapped_column(Text, nullable=False, default="")
    landmarks: Mapped[str] = mapped_column(Text, nullable=False, default="")
    historical_events: Mapped[str] = mapped_column(Text, nullable=False, default="")
    additional_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    custom_units_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    location: Mapped["Location"] = relationship("Location", back_populates="planet_details")


class Civilization(Base):
    __tablename__ = "civilizations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    primary_location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    origin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    species_composition: Mapped[str] = mapped_column(Text, nullable=False, default="")
    government_type: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    leadership_structure: Mapped[str] = mapped_column(Text, nullable=False, default="")
    social_hierarchy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    culture: Mapped[str] = mapped_column(Text, nullable=False, default="")
    traditions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    customs: Mapped[str] = mapped_column(Text, nullable=False, default="")
    language: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    religion_beliefs: Mapped[str] = mapped_column(Text, nullable=False, default="")
    technology_level: Mapped[str] = mapped_column(String(160), nullable=False, default="", index=True)
    military_structure: Mapped[str] = mapped_column(Text, nullable=False, default="")
    economy: Mapped[str] = mapped_column(Text, nullable=False, default="")
    political_ideology: Mapped[str] = mapped_column(Text, nullable=False, default="")
    historical_background: Mapped[str] = mapped_column(Text, nullable=False, default="")
    major_achievements: Mapped[str] = mapped_column(Text, nullable=False, default="")
    major_conflicts: Mapped[str] = mapped_column(Text, nullable=False, default="")
    current_condition: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(60), nullable=False, default="Active", index=True)
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    canon_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )

    universe: Mapped["Universe | None"] = relationship("Universe")
    primary_location: Mapped["Location | None"] = relationship("Location")


class Species(Base):
    __tablename__ = "species"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    homeworld_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    alt_names: Mapped[str] = mapped_column(Text, nullable=False, default="")
    classification: Mapped[str] = mapped_column(String(120), nullable=False, default="", index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    origin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    physical_characteristics: Mapped[str] = mapped_column(Text, nullable=False, default="")
    biological_characteristics: Mapped[str] = mapped_column(Text, nullable=False, default="")
    lifespan: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    reproduction_method: Mapped[str] = mapped_column(Text, nullable=False, default="")
    abilities: Mapped[str] = mapped_column(Text, nullable=False, default="")
    weaknesses: Mapped[str] = mapped_column(Text, nullable=False, default="")
    intelligence_characteristics: Mapped[str] = mapped_column(Text, nullable=False, default="")
    behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    culture: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evolutionary_history: Mapped[str] = mapped_column(Text, nullable=False, default="")
    population_info: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(60), nullable=False, default="Existing", index=True)
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    additional_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )

    universe: Mapped["Universe | None"] = relationship("Universe")
    homeworld: Mapped["Location | None"] = relationship("Location")


class LocationCivilization(Base):
    __tablename__ = "location_civilizations"
    __table_args__ = (UniqueConstraint("location_id", "civilization_id", name="uq_loc_civ"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    civilization_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("civilizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    location: Mapped["Location"] = relationship("Location")
    civilization: Mapped["Civilization"] = relationship("Civilization")


class LocationSpecies(Base):
    __tablename__ = "location_species"
    __table_args__ = (UniqueConstraint("location_id", "species_id", name="uq_loc_species"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    species_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("species.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    location: Mapped["Location"] = relationship("Location")
    species: Mapped["Species"] = relationship("Species")


class CharacterLocation(Base):
    __tablename__ = "character_locations"
    __table_args__ = (
        UniqueConstraint("character_id", "location_id", "relation_type", name="uq_char_loc_rel"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relation_type: Mapped[str] = mapped_column(String(80), nullable=False, default="Important Location")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    character: Mapped["Character"] = relationship("Character")
    location: Mapped["Location"] = relationship("Location")


class CharacterSpecies(Base):
    __tablename__ = "character_species"
    __table_args__ = (UniqueConstraint("character_id", "species_id", name="uq_char_species"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    species_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("species.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    character: Mapped["Character"] = relationship("Character")
    species: Mapped["Species"] = relationship("Species")


class CharacterCivilization(Base):
    __tablename__ = "character_civilizations"
    __table_args__ = (UniqueConstraint("character_id", "civilization_id", name="uq_char_civ"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    civilization_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("civilizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    character: Mapped["Character"] = relationship("Character")
    civilization: Mapped["Civilization"] = relationship("Civilization")


class MapAsset(Base):
    __tablename__ = "map_assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    location_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    map_type: Mapped[str] = mapped_column(String(80), nullable=False, default="Custom Map")
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Visual maps are organizational aids, NOT automatically treated as canon.
    is_organizational_aid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    location: Mapped["Location"] = relationship("Location", back_populates="maps")
    markers: Mapped[list["MapMarker"]] = relationship(
        "MapMarker", back_populates="map_asset", cascade="all, delete-orphan"
    )


class MapMarker(Base):
    __tablename__ = "map_markers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    map_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("map_assets.id", ondelete="CASCADE"), nullable=False, index=True
    )
    linked_location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    label: Mapped[str] = mapped_column(String(160), nullable=False)
    x_percent: Mapped[float] = mapped_column(Float, nullable=False)
    y_percent: Mapped[float] = mapped_column(Float, nullable=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    map_asset: Mapped["MapAsset"] = relationship("MapAsset", back_populates="markers")
    linked_location: Mapped["Location | None"] = relationship("Location")
