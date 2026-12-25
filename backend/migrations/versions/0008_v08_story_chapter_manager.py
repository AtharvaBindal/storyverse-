"""Add Storyverse V0.8 Story & Chapter Manager tables.

Non-destructive migration: creates 9 normalized story/chapter/scene tables;
all V0.1–V0.7 tables and records remain untouched.

Revision ID: 0008_v08_story_chapter_manager
Revises: 0007_v07_timeline_temporal_canon
Create Date: 2026-12-25 18:06:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0008_v08_story_chapter_manager"
down_revision: Union[str, None] = "0007_v07_timeline_temporal_canon"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "project_structure_labels",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("book_label", sa.String(length=60), nullable=False, server_default="Book"),
        sa.Column("part_label", sa.String(length=60), nullable=False, server_default="Part"),
        sa.Column("chapter_label", sa.String(length=60), nullable=False, server_default="Chapter"),
        sa.Column("scene_label", sa.String(length=60), nullable=False, server_default="Scene"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id"),
    )
    with op.batch_alter_table("project_structure_labels") as b:
        b.create_index("ix_project_structure_labels_project_id", ["project_id"])

    op.create_table(
        "chapters",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("part_id", sa.Integer(), nullable=True),
        sa.Column("chapter_code", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("chapter_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("reading_order_num", sa.Float(), nullable=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=60), nullable=False, server_default="Planned"),
        sa.Column("importance", sa.String(length=40), nullable=False, server_default="Standard"),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Unconfirmed"),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("char_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("pov_mode", sa.String(length=80), nullable=False, server_default="Third Person Limited"),
        sa.Column("narrative_perspective", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("tense", sa.String(length=40), nullable=False, server_default="Past"),
        sa.Column("narrator_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("tone", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("primary_character_id", sa.Integer(), nullable=True),
        sa.Column("timeline_id", sa.Integer(), nullable=True),
        sa.Column("chronology_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("narrative_type", sa.String(length=60), nullable=False, server_default="Standard"),
        sa.Column("is_nonlinear", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("version_seq", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["part_id"], ["parts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["primary_character_id"], ["characters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["timeline_id"], ["timelines.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("chapters") as b:
        b.create_index("ix_chapters_project_id", ["project_id"])
        b.create_index("ix_chapters_part_id", ["part_id"])
        b.create_index("ix_chapters_title", ["title"])
        b.create_index("ix_chapters_chapter_number", ["chapter_number"])
        b.create_index("ix_chapters_reading_order_num", ["reading_order_num"])
        b.create_index("ix_chapters_status", ["status"])
        b.create_index("ix_chapters_canon_status", ["canon_status"])
        b.create_index("ix_chapters_updated_at", ["updated_at"])

    op.create_table(
        "chapter_content",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("synopsis", sa.Text(), nullable=False, server_default=""),
        sa.Column("prose_html", sa.Text(), nullable=False, server_default=""),
        sa.Column("prose_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("author_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("continuity_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("revision_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chapter_id"),
    )
    with op.batch_alter_table("chapter_content") as b:
        b.create_index("ix_chapter_content_chapter_id", ["chapter_id"])

    op.create_table(
        "chapter_treatments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("template_name", sa.String(length=120), nullable=False, server_default="Standard Treatment"),
        sa.Column("one_paragraph_outline", sa.Text(), nullable=False, server_default=""),
        sa.Column("detailed_treatment", sa.Text(), nullable=False, server_default=""),
        sa.Column("scene_by_scene_treatment", sa.Text(), nullable=False, server_default=""),
        sa.Column("character_focus_treatment", sa.Text(), nullable=False, server_default=""),
        sa.Column("plot_focus_treatment", sa.Text(), nullable=False, server_default=""),
        sa.Column("conflict_resolution", sa.Text(), nullable=False, server_default=""),
        sa.Column("objectives", sa.Text(), nullable=False, server_default=""),
        sa.Column("setup_payoff", sa.Text(), nullable=False, server_default=""),
        sa.Column("foreshadowing", sa.Text(), nullable=False, server_default=""),
        sa.Column("revelations", sa.Text(), nullable=False, server_default=""),
        sa.Column("emotional_progression", sa.Text(), nullable=False, server_default=""),
        sa.Column("consequences", sa.Text(), nullable=False, server_default=""),
        sa.Column("custom_sections_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("chapter_id"),
    )
    with op.batch_alter_table("chapter_treatments") as b:
        b.create_index("ix_chapter_treatments_chapter_id", ["chapter_id"])

    op.create_table(
        "treatment_templates",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("sections_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "scenes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("chapter_id", sa.Integer(), nullable=False),
        sa.Column("scene_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("purpose", sa.Text(), nullable=False, server_default=""),
        sa.Column("location_id", sa.Integer(), nullable=True),
        sa.Column("event_id", sa.Integer(), nullable=True),
        sa.Column("time_system_id", sa.Integer(), nullable=True),
        sa.Column("time_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("chronology_type", sa.String(length=60), nullable=False, server_default="Standard"),
        sa.Column("pov_character_id", sa.Integer(), nullable=True),
        sa.Column("narrative_perspective", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("tense", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("narrator_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("tone", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=60), nullable=False, server_default="Planned"),
        sa.Column("draft_html", sa.Text(), nullable=False, server_default=""),
        sa.Column("draft_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("version_seq", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["location_id"], ["locations.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["event_id"], ["events.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["time_system_id"], ["time_systems.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["pov_character_id"], ["characters.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("scenes") as b:
        b.create_index("ix_scenes_chapter_id", ["chapter_id"])
        b.create_index("ix_scenes_scene_number", ["scene_number"])

    op.create_table(
        "scene_participants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scene_id", sa.Integer(), nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=80), nullable=False, server_default="Main Participant"),
        sa.Column("custom_role_note", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("is_first_appearance", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_mentioned_only", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["scene_id"], ["scenes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scene_id", "character_id", "role", name="uq_scene_participant"),
    )
    with op.batch_alter_table("scene_participants") as b:
        b.create_index("ix_scene_participants_scene_id", ["scene_id"])
        b.create_index("ix_scene_participants_character_id", ["character_id"])

    op.create_table(
        "story_entity_links",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scope_type", sa.String(length=20), nullable=False),
        sa.Column("scope_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("link_role", sa.String(length=80), nullable=False, server_default="Referenced"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("scope_type", "scope_id", "entity_type", "entity_id", name="uq_story_entity_link"),
    )
    with op.batch_alter_table("story_entity_links") as b:
        b.create_index("ix_story_entity_links_scope_type", ["scope_type"])
        b.create_index("ix_story_entity_links_scope_id", ["scope_id"])
        b.create_index("ix_story_entity_links_entity_type", ["entity_type"])
        b.create_index("ix_story_entity_links_entity_id", ["entity_id"])

    op.create_table(
        "story_revisions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scope_type", sa.String(length=20), nullable=False),
        sa.Column("scope_id", sa.Integer(), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("revision_label", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("is_alternate_draft", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("content_html", sa.Text(), nullable=False, server_default=""),
        sa.Column("content_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("revision_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("story_revisions") as b:
        b.create_index("ix_story_revisions_scope_type", ["scope_type"])
        b.create_index("ix_story_revisions_scope_id", ["scope_id"])


def downgrade() -> None:
    for tbl in (
        "story_revisions",
        "story_entity_links",
        "scene_participants",
        "scenes",
        "treatment_templates",
        "chapter_treatments",
        "chapter_content",
        "chapters",
        "project_structure_labels",
    ):
        op.drop_table(tbl)
