"""Add Storyverse V0.6 Relationships, Family Trees, Bloodlines, and Inherited Traits.

Non-destructive migration: creates V0.6 relationship & bloodline tables only;
all V0.1–V0.5 tables and records remain untouched.

Revision ID: 0006_v06_relationships_bloodlines
Revises: 0005_v05_lore_database
Create Date: 2026-12-25 17:46:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_v06_relationships_bloodlines"
down_revision: Union[str, None] = "0005_v05_lore_database"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "relationship_types",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("reverse_name", sa.String(length=100), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="Custom"),
        sa.Column("is_bidirectional", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_ancestry", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_custom", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    with op.batch_alter_table("relationship_types", schema=None) as b:
        b.create_index("ix_relationship_types_name", ["name"], unique=False)
        b.create_index("ix_relationship_types_category", ["category"], unique=False)

    op.create_table(
        "character_relationships",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("source_character_id", sa.Integer(), nullable=False),
        sa.Column("target_character_id", sa.Integer(), nullable=False),
        sa.Column("relationship_type", sa.String(length=100), nullable=False),
        sa.Column("reverse_label", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="Social"),
        sa.Column("is_mutual", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("is_ancestry", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("lineage_kind", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="Active"),
        sa.Column("importance", sa.String(length=40), nullable=False, server_default="Secondary"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("start_ref", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("end_ref", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("faction_lore_id", sa.Integer(), nullable=True),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["source_character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["faction_lore_id"], ["lore_entries.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_character_id", "target_character_id", "relationship_type", name="uq_char_rel_pair_type"),
    )
    with op.batch_alter_table("character_relationships", schema=None) as b:
        b.create_index("ix_character_relationships_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_character_relationships_source_character_id", ["source_character_id"], unique=False)
        b.create_index("ix_character_relationships_target_character_id", ["target_character_id"], unique=False)
        b.create_index("ix_character_relationships_relationship_type", ["relationship_type"], unique=False)
        b.create_index("ix_character_relationships_category", ["category"], unique=False)
        b.create_index("ix_character_relationships_status", ["status"], unique=False)
        b.create_index("ix_character_relationships_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "relationship_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("relationship_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("state_before", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("state_after", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("timeline_reference", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["relationship_id"], ["character_relationships.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("relationship_history", schema=None) as b:
        b.create_index("ix_relationship_history_relationship_id", ["relationship_id"], unique=False)

    op.create_table(
        "bloodlines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("alt_names", sa.String(length=400), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("origin", sa.Text(), nullable=False, server_default=""),
        sa.Column("founding_ancestor_id", sa.Integer(), nullable=True),
        sa.Column("primary_location_id", sa.Integer(), nullable=True),
        sa.Column("civilization_id", sa.Integer(), nullable=True),
        sa.Column("species_id", sa.Integer(), nullable=True),
        sa.Column("historical_background", sa.Text(), nullable=False, server_default=""),
        sa.Column("special_characteristics", sa.Text(), nullable=False, server_default=""),
        sa.Column("political_significance", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=60), nullable=False, server_default="Active"),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["founding_ancestor_id"], ["characters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["primary_location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["civilization_id"], ["civilizations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["species_id"], ["species.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("bloodlines", schema=None) as b:
        b.create_index("ix_bloodlines_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_bloodlines_name", ["name"], unique=False)
        b.create_index("ix_bloodlines_status", ["status"], unique=False)
        b.create_index("ix_bloodlines_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "bloodline_branches",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bloodline_id", sa.Integer(), nullable=False),
        sa.Column("parent_branch_id", sa.Integer(), nullable=True),
        sa.Column("founding_character_id", sa.Integer(), nullable=True),
        sa.Column("primary_location_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("origin", sa.Text(), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("historical_background", sa.Text(), nullable=False, server_default=""),
        sa.Column("distinguishing_traits", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=60), nullable=False, server_default="Active"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["bloodline_id"], ["bloodlines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["parent_branch_id"], ["bloodline_branches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["founding_character_id"], ["characters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["primary_location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("bloodline_branches", schema=None) as b:
        b.create_index("ix_bloodline_branches_bloodline_id", ["bloodline_id"], unique=False)
        b.create_index("ix_bloodline_branches_parent_branch_id", ["parent_branch_id"], unique=False)
        b.create_index("ix_bloodline_branches_name", ["name"], unique=False)
        b.create_index("ix_bloodline_branches_status", ["status"], unique=False)

    op.create_table(
        "bloodline_memberships",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bloodline_id", sa.Integer(), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=True),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("lineage_type", sa.String(length=40), nullable=False, server_default="Biological"),
        sa.Column("generation_label", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("is_confirmed", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["bloodline_id"], ["bloodlines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["branch_id"], ["bloodline_branches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bloodline_id", "character_id", "branch_id", name="uq_bloodline_member_branch"),
    )
    with op.batch_alter_table("bloodline_memberships", schema=None) as b:
        b.create_index("ix_bloodline_memberships_bloodline_id", ["bloodline_id"], unique=False)
        b.create_index("ix_bloodline_memberships_branch_id", ["branch_id"], unique=False)
        b.create_index("ix_bloodline_memberships_character_id", ["character_id"], unique=False)

    op.create_table(
        "inherited_traits",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Physical"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("origin", sa.Text(), nullable=False, server_default=""),
        sa.Column("inheritance_conditions", sa.Text(), nullable=False, server_default=""),
        sa.Column("known_exceptions", sa.Text(), nullable=False, server_default=""),
        sa.Column("linked_lore_id", sa.Integer(), nullable=True),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["linked_lore_id"], ["lore_entries.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("inherited_traits", schema=None) as b:
        b.create_index("ix_inherited_traits_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_inherited_traits_name", ["name"], unique=False)
        b.create_index("ix_inherited_traits_category", ["category"], unique=False)

    op.create_table(
        "bloodline_traits",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bloodline_id", sa.Integer(), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=True),
        sa.Column("trait_id", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["bloodline_id"], ["bloodlines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["branch_id"], ["bloodline_branches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["trait_id"], ["inherited_traits.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bloodline_id", "branch_id", "trait_id", name="uq_bloodline_trait_link"),
    )
    with op.batch_alter_table("bloodline_traits", schema=None) as b:
        b.create_index("ix_bloodline_traits_bloodline_id", ["bloodline_id"], unique=False)
        b.create_index("ix_bloodline_traits_branch_id", ["branch_id"], unique=False)
        b.create_index("ix_bloodline_traits_trait_id", ["trait_id"], unique=False)

    op.create_table(
        "character_trait_expressions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("trait_id", sa.Integer(), nullable=False),
        sa.Column("bloodline_id", sa.Integer(), nullable=True),
        sa.Column("expression_status", sa.String(length=40), nullable=False, server_default="Expressed"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["trait_id"], ["inherited_traits.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["bloodline_id"], ["bloodlines.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id", "trait_id", name="uq_char_trait_expr"),
    )
    with op.batch_alter_table("character_trait_expressions", schema=None) as b:
        b.create_index("ix_character_trait_expressions_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_trait_expressions_trait_id", ["trait_id"], unique=False)

    op.create_table(
        "bloodline_historical_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("bloodline_id", sa.Integer(), nullable=False),
        sa.Column("branch_id", sa.Integer(), nullable=True),
        sa.Column("event_type", sa.String(length=60), nullable=False, server_default="Other"),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("location_id", sa.Integer(), nullable=True),
        sa.Column("timeline_reference", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("status_before", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("status_after", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("relevant_character_ids_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("lore_refs_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["bloodline_id"], ["bloodlines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["branch_id"], ["bloodline_branches.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("bloodline_historical_events", schema=None) as b:
        b.create_index("ix_bloodline_historical_events_bloodline_id", ["bloodline_id"], unique=False)
        b.create_index("ix_bloodline_historical_events_branch_id", ["branch_id"], unique=False)
        b.create_index("ix_bloodline_historical_events_event_type", ["event_type"], unique=False)


def downgrade() -> None:
    for tbl in (
        "bloodline_historical_events",
        "character_trait_expressions",
        "bloodline_traits",
        "inherited_traits",
        "bloodline_memberships",
        "bloodline_branches",
        "bloodlines",
        "relationship_history",
        "character_relationships",
        "relationship_types",
    ):
        op.drop_table(tbl)
