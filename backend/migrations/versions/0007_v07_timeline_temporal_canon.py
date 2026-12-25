"""Add Storyverse V0.7 Timeline & Temporal Canon tables.

Non-destructive migration: creates 12 normalized timeline/chronology tables;
all V0.1–V0.6 tables and records remain untouched.

Revision ID: 0007_v07_timeline_temporal_canon
Revises: 0006_v06_relationships_bloodlines
Create Date: 2026-12-25 18:00:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007_v07_timeline_temporal_canon"
down_revision: Union[str, None] = "0006_v06_relationships_bloodlines"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "time_systems",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("parent_time_system_id", sa.Integer(), nullable=True),
        sa.Column("scope_entity_type", sa.String(length=60), nullable=False, server_default="Universe"),
        sa.Column("scope_entity_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("calendar_name", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("calendar_type", sa.String(length=60), nullable=False, server_default="Standard"),
        sa.Column("is_complete", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("year_length_note", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("day_length_note", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("months_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("epoch_reference", sa.String(length=240), nullable=False, server_default=""),
        sa.Column("date_format_pattern", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["parent_time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("time_systems") as b:
        b.create_index("ix_time_systems_universe_id", ["universe_id"])
        b.create_index("ix_time_systems_name", ["name"])

    op.create_table(
        "time_units",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("time_system_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("plural_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("symbol", sa.String(length=30), nullable=False, server_default=""),
        sa.Column("order_index", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("units_per_parent", sa.Float(), nullable=True),
        sa.Column("parent_unit_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["time_system_id"], ["time_systems.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("time_units") as b:
        b.create_index("ix_time_units_time_system_id", ["time_system_id"])

    op.create_table(
        "time_conversions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_time_system_id", sa.Integer(), nullable=False),
        sa.Column("target_time_system_id", sa.Integer(), nullable=False),
        sa.Column("source_quantity", sa.Float(), nullable=False, server_default="1"),
        sa.Column("source_unit", sa.String(length=80), nullable=False, server_default="hour"),
        sa.Column("target_quantity", sa.Float(), nullable=False, server_default="1"),
        sa.Column("target_unit", sa.String(length=80), nullable=False, server_default="hour"),
        sa.Column("direction_mode", sa.String(length=40), nullable=False, server_default="bidirectional"),
        sa.Column("conversion_type", sa.String(length=40), nullable=False, server_default="constant"),
        sa.Column("temporal_condition", sa.String(length=80), nullable=False, server_default="Normal"),
        sa.Column("location_id", sa.Integer(), nullable=True),
        sa.Column("validity_period", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("condition_rules", sa.Text(), nullable=False, server_default=""),
        sa.Column("exceptions", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_ambiguous", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["source_time_system_id"], ["time_systems.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_time_system_id"], ["time_systems.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("time_conversions") as b:
        b.create_index("ix_time_conversions_source_time_system_id", ["source_time_system_id"])
        b.create_index("ix_time_conversions_target_time_system_id", ["target_time_system_id"])

    op.create_table(
        "timelines",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("parent_timeline_id", sa.Integer(), nullable=True),
        sa.Column("primary_time_system_id", sa.Integer(), nullable=True),
        sa.Column("branch_origin_event_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("timeline_type", sa.String(length=60), nullable=False, server_default="Main"),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("branch_origin_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["parent_timeline_id"], ["timelines.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["primary_time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("timelines") as b:
        b.create_index("ix_timelines_universe_id", ["universe_id"])
        b.create_index("ix_timelines_name", ["name"])
        b.create_index("ix_timelines_status", ["status"])
        b.create_index("ix_timelines_updated_at", ["updated_at"])

    op.create_table(
        "events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("series_id", sa.Integer(), nullable=True),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("part_id", sa.Integer(), nullable=True),
        sa.Column("primary_time_system_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=240), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=80), nullable=False, server_default="Historical"),
        sa.Column("importance", sa.String(length=40), nullable=False, server_default="Secondary"),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="Confirmed"),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Unconfirmed"),
        sa.Column("duration_type", sa.String(length=40), nullable=False, server_default="Instantaneous"),
        sa.Column("duration_note", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("repetition_rule", sa.String(length=240), nullable=False, server_default=""),
        sa.Column("date_precision", sa.String(length=60), nullable=False, server_default="Unknown"),
        sa.Column("primary_date_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("sort_order_num", sa.Float(), nullable=True),
        sa.Column("earliest_date_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("latest_date_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("estimated_date_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("confidence_level", sa.String(length=40), nullable=False, server_default="Unknown"),
        sa.Column("uncertainty_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_temporal_anomaly", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["series_id"], ["series.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["primary_time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("events") as b:
        b.create_index("ix_events_universe_id", ["universe_id"])
        b.create_index("ix_events_name", ["name"])
        b.create_index("ix_events_category", ["category"])
        b.create_index("ix_events_canon_status", ["canon_status"])
        b.create_index("ix_events_date_precision", ["date_precision"])
        b.create_index("ix_events_sort_order_num", ["sort_order_num"])
        b.create_index("ix_events_updated_at", ["updated_at"])

    op.create_table(
        "timeline_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("timeline_id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("display_note", sa.String(length=240), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["timeline_id"], ["timelines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("timeline_id", "event_id", name="uq_timeline_event"),
    )
    with op.batch_alter_table("timeline_events") as b:
        b.create_index("ix_timeline_events_timeline_id", ["timeline_id"])
        b.create_index("ix_timeline_events_event_id", ["event_id"])

    op.create_table(
        "event_timestamps",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("time_system_id", sa.Integer(), nullable=True),
        sa.Column("clock_role", sa.String(length=60), nullable=False, server_default="Primary Story-World"),
        sa.Column("character_id", sa.Integer(), nullable=True),
        sa.Column("location_id", sa.Integer(), nullable=True),
        sa.Column("date_label", sa.String(length=200), nullable=False),
        sa.Column("end_date_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("elapsed_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("precision", sa.String(length=60), nullable=False, server_default="Approximate Date"),
        sa.Column("source_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("is_disputed", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_primary_display", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("event_timestamps") as b:
        b.create_index("ix_event_timestamps_event_id", ["event_id"])

    op.create_table(
        "event_participants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=80), nullable=False, server_default="Participant"),
        sa.Column("custom_role_note", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_id", "entity_type", "entity_id", "role", name="uq_event_participant"),
    )
    with op.batch_alter_table("event_participants") as b:
        b.create_index("ix_event_participants_event_id", ["event_id"])
        b.create_index("ix_event_participants_entity_type", ["entity_type"])
        b.create_index("ix_event_participants_entity_id", ["entity_id"])

    op.create_table(
        "event_relationships",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_event_id", sa.Integer(), nullable=False),
        sa.Column("target_event_id", sa.Integer(), nullable=False),
        sa.Column("relation_type", sa.String(length=80), nullable=False, server_default="Before"),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Confirmed Canon"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["source_event_id"], ["events.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_event_id", "target_event_id", "relation_type", name="uq_event_rel"),
    )
    with op.batch_alter_table("event_relationships") as b:
        b.create_index("ix_event_relationships_source_event_id", ["source_event_id"])
        b.create_index("ix_event_relationships_target_event_id", ["target_event_id"])

    op.create_table(
        "chronology_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=60), nullable=False, server_default="Manual"),
        sa.Column("source_record_id", sa.Integer(), nullable=True),
        sa.Column("source_label", sa.String(length=240), nullable=False),
        sa.Column("proposed_date_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("reliability_note", sa.String(length=240), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Unconfirmed"),
        sa.Column("excerpt_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("chronology_sources") as b:
        b.create_index("ix_chronology_sources_event_id", ["event_id"])

    op.create_table(
        "character_experienced_time",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("birth_date_label", sa.String(length=180), nullable=False, server_default=""),
        sa.Column("birth_time_system_id", sa.Integer(), nullable=True),
        sa.Column("chronological_age_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("subjective_age_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("current_story_age_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("time_in_other_dimensions", sa.Text(), nullable=False, server_default=""),
        sa.Column("time_in_stasis", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("temporal_anomaly_delta", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("known_absences", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_unknown_age", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_estimated", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("calculation_basis", sa.Text(), nullable=False, server_default=""),
        sa.Column("author_override_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["birth_time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("character_id"),
    )
    with op.batch_alter_table("character_experienced_time") as b:
        b.create_index("ix_character_experienced_time_character_id", ["character_id"])

    op.create_table(
        "character_knowledge_records",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("event_id", sa.Integer(), nullable=True),
        sa.Column("information_title", sa.String(length=240), nullable=False),
        sa.Column("learned_date_label", sa.String(length=180), nullable=False, server_default=""),
        sa.Column("time_system_id", sa.Integer(), nullable=True),
        sa.Column("how_learned", sa.String(length=80), nullable=False, server_default="Unknown"),
        sa.Column("informed_by_character_id", sa.Integer(), nullable=True),
        sa.Column("informed_by_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("is_accurate", sa.String(length=40), nullable=False, server_default="Unknown"),
        sa.Column("completeness", sa.String(length=40), nullable=False, server_default="Unknown"),
        sa.Column("character_belief", sa.Text(), nullable=False, server_default=""),
        sa.Column("was_later_corrected", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("correction_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("evidence_source", sa.String(length=240), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["informed_by_character_id"], ["characters.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_knowledge_records") as b:
        b.create_index("ix_character_knowledge_records_character_id", ["character_id"])
        b.create_index("ix_character_knowledge_records_event_id", ["event_id"])


def downgrade() -> None:
    for tbl in (
        "character_knowledge_records",
        "character_experienced_time",
        "chronology_sources",
        "event_relationships",
        "event_participants",
        "event_timestamps",
        "timeline_events",
        "events",
        "timelines",
        "time_conversions",
        "time_units",
        "time_systems",
    ):
        op.drop_table(tbl)
