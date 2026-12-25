"""SQLAlchemy ORM models for Storyverse V0.8: Story & Chapter Manager.

Core architectural guarantee:
Book structure (publication order), narrative/reading order, and fictional
story chronology are stored as three independent concepts.
Synopsis, treatment, prose draft, and notes remain separate columns/tables.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.utils.time_utils import utc_now


class ProjectStructureLabel(Base):
    __tablename__ = "project_structure_labels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    book_label: Mapped[str] = mapped_column(String(60), nullable=False, default="Book")
    part_label: Mapped[str] = mapped_column(String(60), nullable=False, default="Part")
    chapter_label: Mapped[str] = mapped_column(String(60), nullable=False, default="Chapter")
    scene_label: Mapped[str] = mapped_column(String(60), nullable=False, default="Scene")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class Chapter(Base):
    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    part_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("parts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    chapter_code: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    title: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    chapter_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, index=True)
    reading_order_num: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(60), nullable=False, default="Planned", index=True)
    importance: Mapped[str] = mapped_column(String(40), nullable=False, default="Standard")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Unconfirmed", index=True)
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    char_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Narrative / POV configuration
    pov_mode: Mapped[str] = mapped_column(String(80), nullable=False, default="Third Person Limited")
    narrative_perspective: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    tense: Mapped[str] = mapped_column(String(40), nullable=False, default="Past")
    narrator_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    tone: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    primary_character_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="SET NULL"), nullable=True
    )
    # Independent fictional chronology reference
    timeline_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("timelines.id", ondelete="SET NULL"), nullable=True
    )
    chronology_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    narrative_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Standard")
    is_nonlinear: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Optimistic concurrency guard for safe autosave
    version_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )


class ChapterContent(Base):
    __tablename__ = "chapter_content"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chapter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    synopsis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    prose_html: Mapped[str] = mapped_column(Text, nullable=False, default="")
    prose_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    author_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    continuity_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    revision_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class ChapterTreatment(Base):
    __tablename__ = "chapter_treatments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chapter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    template_name: Mapped[str] = mapped_column(String(120), nullable=False, default="Standard Treatment")
    one_paragraph_outline: Mapped[str] = mapped_column(Text, nullable=False, default="")
    detailed_treatment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    scene_by_scene_treatment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    character_focus_treatment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    plot_focus_treatment: Mapped[str] = mapped_column(Text, nullable=False, default="")
    conflict_resolution: Mapped[str] = mapped_column(Text, nullable=False, default="")
    objectives: Mapped[str] = mapped_column(Text, nullable=False, default="")
    setup_payoff: Mapped[str] = mapped_column(Text, nullable=False, default="")
    foreshadowing: Mapped[str] = mapped_column(Text, nullable=False, default="")
    revelations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    emotional_progression: Mapped[str] = mapped_column(Text, nullable=False, default="")
    consequences: Mapped[str] = mapped_column(Text, nullable=False, default="")
    custom_sections_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class TreatmentTemplate(Base):
    __tablename__ = "treatment_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(140), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    sections_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class Scene(Base):
    __tablename__ = "scenes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chapter_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    scene_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1, index=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    purpose: Mapped[str] = mapped_column(Text, nullable=False, default="")
    location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    event_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True
    )
    time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    time_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    chronology_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Standard")
    pov_character_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="SET NULL"), nullable=True
    )
    narrative_perspective: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    tense: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    narrator_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    tone: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(60), nullable=False, default="Planned")
    draft_html: Mapped[str] = mapped_column(Text, nullable=False, default="")
    draft_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    version_seq: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class SceneParticipant(Base):
    __tablename__ = "scene_participants"
    __table_args__ = (
        UniqueConstraint("scene_id", "character_id", "role", name="uq_scene_participant"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scene_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("scenes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(80), nullable=False, default="Main Participant")
    custom_role_note: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    is_first_appearance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_mentioned_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class StoryEntityLink(Base):
    __tablename__ = "story_entity_links"
    __table_args__ = (
        UniqueConstraint("scope_type", "scope_id", "entity_type", "entity_id", name="uq_story_entity_link"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # "chapter" | "scene"
    scope_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    link_role: Mapped[str] = mapped_column(String(80), nullable=False, default="Referenced")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class StoryRevision(Base):
    __tablename__ = "story_revisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # "chapter" | "scene"
    scope_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    revision_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    is_alternate_draft: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    content_html: Mapped[str] = mapped_column(Text, nullable=False, default="")
    content_text: Mapped[str] = mapped_column(Text, nullable=False, default="")
    word_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    revision_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
