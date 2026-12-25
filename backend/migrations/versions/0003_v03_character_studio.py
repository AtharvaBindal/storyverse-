"""Add Storyverse V0.3 Character Studio tables.

Non-destructive migration: creates character tables only; V0.1 & V0.2 tables
remain completely untouched.

Revision ID: 0003_v03_character_studio
Revises: 0002_v02_hierarchy_schema
Create Date: 2026-12-25 17:20:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_v03_character_studio"
down_revision: Union[str, None] = "0002_v02_hierarchy_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "characters",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("last_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("species", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("gender", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("age", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("date_of_birth", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("place_of_birth", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("original_location", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("current_location", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Supporting"),
        sa.Column("original_status", sa.String(length=80), nullable=False, server_default="Alive"),
        sa.Column("status", sa.String(length=80), nullable=False, server_default="Alive"),
        sa.Column("importance", sa.String(length=60), nullable=False, server_default="Secondary"),
        sa.Column("canon_status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("profile_image_path", sa.String(length=500), nullable=True),
        sa.Column("short_description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_mystery", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("characters", schema=None) as b:
        b.create_index("ix_characters_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_characters_full_name", ["full_name"], unique=False)
        b.create_index("ix_characters_species", ["species"], unique=False)
        b.create_index("ix_characters_category", ["category"], unique=False)
        b.create_index("ix_characters_status", ["status"], unique=False)
        b.create_index("ix_characters_importance", ["importance"], unique=False)
        b.create_index("ix_characters_last_accessed_at", ["last_accessed_at"], unique=False)
        b.create_index("ix_characters_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "character_aliases",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("alias_type", sa.String(length=40), nullable=False, server_default="Alias"),
        sa.Column("value", sa.String(length=160), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_secret", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_aliases", schema=None) as b:
        b.create_index("ix_character_aliases_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_aliases_value", ["value"], unique=False)

    op.create_table(
        "character_appearance",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("height", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("weight", sa.String(length=80), nullable=False, server_default=""),
        sa.Column("body_type", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("skin_tone", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("hair_colour", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("hair_style", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("eye_colour", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("facial_features", sa.Text(), nullable=False, server_default=""),
        sa.Column("distinguishing_marks", sa.Text(), nullable=False, server_default=""),
        sa.Column("scars", sa.Text(), nullable=False, server_default=""),
        sa.Column("tattoos", sa.Text(), nullable=False, server_default=""),
        sa.Column("clothing_style", sa.Text(), nullable=False, server_default=""),
        sa.Column("accessories", sa.Text(), nullable=False, server_default=""),
        sa.Column("general_description", sa.Text(), nullable=False, server_default=""),
        sa.Column("custom_notes_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )

    op.create_table(
        "character_personality",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("primary_traits_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("secondary_traits_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("strengths_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("weaknesses_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("fears_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("desires_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("motivations_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("ambitions_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("beliefs_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("values_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("moral_alignment", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("emotional_tendencies_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("temperament", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("habits_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("quirks_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("likes_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("dislikes_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("insecurities_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("internal_conflicts_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("external_conflicts_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("detailed_description", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )

    op.create_table(
        "character_psychology",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("decision_making_style", sa.Text(), nullable=False, server_default=""),
        sa.Column("reaction_under_pressure", sa.Text(), nullable=False, server_default=""),
        sa.Column("response_to_danger", sa.Text(), nullable=False, server_default=""),
        sa.Column("response_to_betrayal", sa.Text(), nullable=False, server_default=""),
        sa.Column("response_to_authority", sa.Text(), nullable=False, server_default=""),
        sa.Column("attitude_towards_power", sa.Text(), nullable=False, server_default=""),
        sa.Column("attitude_towards_death", sa.Text(), nullable=False, server_default=""),
        sa.Column("attitude_towards_relationships", sa.Text(), nullable=False, server_default=""),
        sa.Column("social_behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("conflict_resolution_style", sa.Text(), nullable=False, server_default=""),
        sa.Column("emotional_expression", sa.Text(), nullable=False, server_default=""),
        sa.Column("psychological_vulnerabilities", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )

    op.create_table(
        "character_background",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("childhood", sa.Text(), nullable=False, server_default=""),
        sa.Column("family_background", sa.Text(), nullable=False, server_default=""),
        sa.Column("education_training", sa.Text(), nullable=False, server_default=""),
        sa.Column("childhood_events", sa.Text(), nullable=False, server_default=""),
        sa.Column("past_experiences", sa.Text(), nullable=False, server_default=""),
        sa.Column("major_achievements", sa.Text(), nullable=False, server_default=""),
        sa.Column("major_failures", sa.Text(), nullable=False, server_default=""),
        sa.Column("traumatic_experiences", sa.Text(), nullable=False, server_default=""),
        sa.Column("previous_affiliations", sa.Text(), nullable=False, server_default=""),
        sa.Column("previous_occupations", sa.Text(), nullable=False, server_default=""),
        sa.Column("significant_historical_events", sa.Text(), nullable=False, server_default=""),
        sa.Column("personal_history_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("biography", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )

    op.create_table(
        "character_abilities",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("power_source", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("strengths", sa.Text(), nullable=False, server_default=""),
        sa.Column("limitations", sa.Text(), nullable=False, server_default=""),
        sa.Column("weaknesses", sa.Text(), nullable=False, server_default=""),
        sa.Column("known_applications", sa.Text(), nullable=False, server_default=""),
        sa.Column("restrictions", sa.Text(), nullable=False, server_default=""),
        sa.Column("current_mastery", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("acquisition_method", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("canon_status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_abilities", schema=None) as b:
        b.create_index("ix_character_abilities_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_abilities_name", ["name"], unique=False)

    op.create_table(
        "character_skills",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Custom"),
        sa.Column("proficiency", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_skills", schema=None) as b:
        b.create_index("ix_character_skills_character_id", ["character_id"], unique=False)

    op.create_table(
        "character_dialogue_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("speaking_style", sa.Text(), nullable=False, server_default=""),
        sa.Column("vocabulary_complexity", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("sentence_length", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("tone", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("accent_dialect", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("humour_style", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("common_expressions_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("speech_habits_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("frequent_phrases_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("avoided_phrases_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("argument_behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("emotional_conversation_behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("lying_behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("authority_speech_behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("friend_speech_behaviour", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )

    op.create_table(
        "character_dialogue_samples",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("context_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("sample_text", sa.Text(), nullable=False),
        sa.Column("tone_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_reference_only", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_dialogue_samples", schema=None) as b:
        b.create_index("ix_character_dialogue_samples_character_id", ["character_id"], unique=False)

    op.create_table(
        "character_goals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("primary_goal", sa.Text(), nullable=False, server_default=""),
        sa.Column("secondary_goals_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("long_term_ambitions", sa.Text(), nullable=False, server_default=""),
        sa.Column("short_term_objectives", sa.Text(), nullable=False, server_default=""),
        sa.Column("personal_mission", sa.Text(), nullable=False, server_default=""),
        sa.Column("wants", sa.Text(), nullable=False, server_default=""),
        sa.Column("needs", sa.Text(), nullable=False, server_default=""),
        sa.Column("obstacles", sa.Text(), nullable=False, server_default=""),
        sa.Column("willing_to_sacrifice", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )

    op.create_table(
        "character_development",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("entry_type", sa.String(length=80), nullable=False, server_default="Milestone"),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("state_layer", sa.String(length=40), nullable=False, server_default="Historical"),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("series_id", sa.Integer(), nullable=True),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("part_id", sa.Integer(), nullable=True),
        sa.Column("timeline_reference", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["series_id"], ["series.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_development", schema=None) as b:
        b.create_index("ix_character_development_character_id", ["character_id"], unique=False)

    op.create_table(
        "character_project_associations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("series_id", sa.Integer(), nullable=True),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("role_note", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("appearance_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["series_id"], ["series.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id", "project_id", name="uq_char_project"),
    )
    with op.batch_alter_table("character_project_associations", schema=None) as b:
        b.create_index("ix_character_project_associations_character_id", ["character_id"], unique=False)
        b.create_index("ix_character_project_associations_series_id", ["series_id"], unique=False)
        b.create_index("ix_character_project_associations_project_id", ["project_id"], unique=False)


def downgrade() -> None:
    for table in (
        "character_project_associations",
        "character_development",
        "character_goals",
        "character_dialogue_samples",
        "character_dialogue_profiles",
        "character_skills",
        "character_abilities",
        "character_background",
        "character_psychology",
        "character_personality",
        "character_appearance",
        "character_aliases",
        "characters",
    ):
        op.drop_table(table)
