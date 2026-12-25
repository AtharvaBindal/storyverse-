"""Add Storyverse V0.4 World Builder tables.

Non-destructive migration: creates worldbuilding tables only; all V0.1–V0.3
tables remain untouched.

Revision ID: 0004_v04_world_builder
Revises: 0003_v03_character_studio
Create Date: 2026-12-25 17:30:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_v04_world_builder"
down_revision: Union[str, None] = "0003_v03_character_studio"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "location_types",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("category", sa.String(length=60), nullable=False, server_default="Custom"),
        sa.Column("is_custom", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    with op.batch_alter_table("location_types", schema=None) as b:
        b.create_index("ix_location_types_name", ["name"], unique=False)

    op.create_table(
        "locations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("parent_location_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("location_type", sa.String(length=100), nullable=False, server_default="Region"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("short_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("cover_image_path", sa.String(length=500), nullable=True),
        sa.Column("physical_characteristics", sa.Text(), nullable=False, server_default=""),
        sa.Column("environmental_conditions", sa.Text(), nullable=False, server_default=""),
        sa.Column("climate", sa.Text(), nullable=False, server_default=""),
        sa.Column("geography", sa.Text(), nullable=False, server_default=""),
        sa.Column("size_dimensions", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("population", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("known_inhabitants", sa.Text(), nullable=False, server_default=""),
        sa.Column("political_status", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("current_condition", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("historical_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes_references", sa.Text(), nullable=False, server_default=""),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["parent_location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("locations", schema=None) as b:
        b.create_index("ix_locations_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_locations_parent_location_id", ["parent_location_id"], unique=False)
        b.create_index("ix_locations_name", ["name"], unique=False)
        b.create_index("ix_locations_location_type", ["location_type"], unique=False)
        b.create_index("ix_locations_last_accessed_at", ["last_accessed_at"], unique=False)
        b.create_index("ix_locations_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "planet_details",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("planet_type", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("diameter", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("gravity", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("atmosphere", sa.Text(), nullable=False, server_default=""),
        sa.Column("temperature_range", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("day_length", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("year_length", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("moon_count", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("surface_composition", sa.Text(), nullable=False, server_default=""),
        sa.Column("water_coverage", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("land_coverage", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("climate", sa.Text(), nullable=False, server_default=""),
        sa.Column("ecosystem", sa.Text(), nullable=False, server_default=""),
        sa.Column("population", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("native_species", sa.Text(), nullable=False, server_default=""),
        sa.Column("civilizations_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("political_structure", sa.Text(), nullable=False, server_default=""),
        sa.Column("technology_level", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("environmental_dangers", sa.Text(), nullable=False, server_default=""),
        sa.Column("landmarks", sa.Text(), nullable=False, server_default=""),
        sa.Column("historical_events", sa.Text(), nullable=False, server_default=""),
        sa.Column("additional_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("custom_units_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_id"),
    )

    op.create_table(
        "civilizations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("primary_location_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("origin", sa.Text(), nullable=False, server_default=""),
        sa.Column("species_composition", sa.Text(), nullable=False, server_default=""),
        sa.Column("government_type", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("leadership_structure", sa.Text(), nullable=False, server_default=""),
        sa.Column("social_hierarchy", sa.Text(), nullable=False, server_default=""),
        sa.Column("culture", sa.Text(), nullable=False, server_default=""),
        sa.Column("traditions", sa.Text(), nullable=False, server_default=""),
        sa.Column("customs", sa.Text(), nullable=False, server_default=""),
        sa.Column("language", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("religion_beliefs", sa.Text(), nullable=False, server_default=""),
        sa.Column("technology_level", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("military_structure", sa.Text(), nullable=False, server_default=""),
        sa.Column("economy", sa.Text(), nullable=False, server_default=""),
        sa.Column("political_ideology", sa.Text(), nullable=False, server_default=""),
        sa.Column("historical_background", sa.Text(), nullable=False, server_default=""),
        sa.Column("major_achievements", sa.Text(), nullable=False, server_default=""),
        sa.Column("major_conflicts", sa.Text(), nullable=False, server_default=""),
        sa.Column("current_condition", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=60), nullable=False, server_default="Active"),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("cover_image_path", sa.String(length=500), nullable=True),
        sa.Column("canon_status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["primary_location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("civilizations", schema=None) as b:
        b.create_index("ix_civilizations_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_civilizations_name", ["name"], unique=False)
        b.create_index("ix_civilizations_status", ["status"], unique=False)
        b.create_index("ix_civilizations_technology_level", ["technology_level"], unique=False)
        b.create_index("ix_civilizations_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "species",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("homeworld_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("alt_names", sa.Text(), nullable=False, server_default=""),
        sa.Column("classification", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("origin", sa.Text(), nullable=False, server_default=""),
        sa.Column("physical_characteristics", sa.Text(), nullable=False, server_default=""),
        sa.Column("biological_characteristics", sa.Text(), nullable=False, server_default=""),
        sa.Column("lifespan", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("reproduction_method", sa.Text(), nullable=False, server_default=""),
        sa.Column("abilities", sa.Text(), nullable=False, server_default=""),
        sa.Column("weaknesses", sa.Text(), nullable=False, server_default=""),
        sa.Column("intelligence_characteristics", sa.Text(), nullable=False, server_default=""),
        sa.Column("behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("culture", sa.Text(), nullable=False, server_default=""),
        sa.Column("evolutionary_history", sa.Text(), nullable=False, server_default=""),
        sa.Column("population_info", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=60), nullable=False, server_default="Existing"),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("image_path", sa.String(length=500), nullable=True),
        sa.Column("additional_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["homeworld_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("species", schema=None) as b:
        b.create_index("ix_species_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_species_name", ["name"], unique=False)
        b.create_index("ix_species_classification", ["classification"], unique=False)
        b.create_index("ix_species_status", ["status"], unique=False)
        b.create_index("ix_species_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "location_civilizations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("civilization_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["civilization_id"], ["civilizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_id", "civilization_id", name="uq_loc_civ"),
    )
    with op.batch_alter_table("location_civilizations", schema=None) as b:
        b.create_index("ix_location_civilizations_location_id", ["location_id"], unique=False)
        b.create_index("ix_location_civilizations_civilization_id", ["civilization_id"], unique=False)

    op.create_table(
        "location_species",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("species_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["species_id"], ["species.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("location_id", "species_id", name="uq_loc_species"),
    )
    with op.batch_alter_table("location_species", schema=None) as b:
        b.create_index("ix_location_species_location_id", ["location_id"], unique=False)
        b.create_index("ix_location_species_species_id", ["species_id"], unique=False)

    op.create_table(
        "character_locations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("relation_type", sa.String(length=80), nullable=False, server_default="Important Location"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id", "location_id", "relation_type", name="uq_char_loc_rel"),
    )
    with op.batch_alter_table("character_locations", schema=None) as b:
        b.create_index("ix_character_locations_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_locations_location_id", ["location_id"], unique=False)

    op.create_table(
        "character_species",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("species_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["species_id"], ["species.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id", "species_id", name="uq_char_species"),
    )
    with op.batch_alter_table("character_species", schema=None) as b:
        b.create_index("ix_character_species_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_species_species_id", ["species_id"], unique=False)

    op.create_table(
        "character_civilizations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("civilization_id", sa.Integer(), nullable=False),
        sa.Column("role_note", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["civilization_id"], ["civilizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id", "civilization_id", name="uq_char_civ"),
    )
    with op.batch_alter_table("character_civilizations", schema=None) as b:
        b.create_index("ix_character_civilizations_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_civilizations_civilization_id", ["civilization_id"], unique=False)

    op.create_table(
        "map_assets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("location_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("map_type", sa.String(length=80), nullable=False, server_default="Custom Map"),
        sa.Column("image_path", sa.String(length=500), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_organizational_aid", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("map_assets", schema=None) as b:
        b.create_index("ix_map_assets_location_id", ["location_id"], unique=False)

    op.create_table(
        "map_markers",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("map_id", sa.Integer(), nullable=False),
        sa.Column("linked_location_id", sa.Integer(), nullable=True),
        sa.Column("label", sa.String(length=160), nullable=False),
        sa.Column("x_percent", sa.Float(), nullable=False),
        sa.Column("y_percent", sa.Float(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["map_id"], ["map_assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["linked_location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("map_markers", schema=None) as b:
        b.create_index("ix_map_markers_map_id", ["map_id"], unique=False)


def downgrade() -> None:
    for tbl in (
        "map_markers",
        "map_assets",
        "character_civilizations",
        "character_species",
        "character_locations",
        "location_species",
        "location_civilizations",
        "species",
        "civilizations",
        "planet_details",
        "locations",
        "location_types",
    ):
        op.drop_table(tbl)
