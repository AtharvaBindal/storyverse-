"""SQLAlchemy ORM models for Storyverse V0.7: Timeline & Temporal Canon.

Normalized tables supporting:
- Multiple fictional time systems, calendars, and custom units (no Earth hardcoding).
- Constant, variable, conditional, stasis, and reversed temporal conversions.
- Parallel, branching, hypothetical, and time-loop timelines.
- Events with multiple clocks, uncertain/disputed dates, and chronology sources.
- Character experienced vs chronological age (never auto-guessed when missing).
- Character knowledge records (an event happening never implies a character knows it).
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.utils.time_utils import utc_now


class TimeSystem(Base):
    __tablename__ = "time_systems"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    parent_time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    scope_entity_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Universe")
    scope_entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    calendar_name: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    calendar_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Standard")
    is_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    year_length_note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    day_length_note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    months_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    epoch_reference: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    date_format_pattern: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class TimeUnit(Base):
    __tablename__ = "time_units"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    time_system_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    plural_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    symbol: Mapped[str] = mapped_column(String(30), nullable=False, default="")
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    units_per_parent: Mapped[float | None] = mapped_column(Float, nullable=True)
    parent_unit_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class TimeConversion(Base):
    __tablename__ = "time_conversions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_time_system_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_time_system_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_quantity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    source_unit: Mapped[str] = mapped_column(String(80), nullable=False, default="hour")
    target_quantity: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    target_unit: Mapped[str] = mapped_column(String(80), nullable=False, default="hour")
    direction_mode: Mapped[str] = mapped_column(String(40), nullable=False, default="bidirectional")
    conversion_type: Mapped[str] = mapped_column(String(40), nullable=False, default="constant")
    temporal_condition: Mapped[str] = mapped_column(String(80), nullable=False, default="Normal")
    location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    validity_period: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    condition_rules: Mapped[str] = mapped_column(Text, nullable=False, default="")
    exceptions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_ambiguous: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class Timeline(Base):
    __tablename__ = "timelines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    parent_timeline_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("timelines.id", ondelete="SET NULL"), nullable=True
    )
    primary_time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    branch_origin_event_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    timeline_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Main")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed", index=True)
    branch_origin_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    series_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("series.id", ondelete="SET NULL"), nullable=True
    )
    project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    part_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("parts.id", ondelete="SET NULL"), nullable=True
    )
    primary_time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(240), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Historical", index=True)
    importance: Mapped[str] = mapped_column(String(40), nullable=False, default="Secondary")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Unconfirmed", index=True)
    duration_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Instantaneous")
    duration_note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    repetition_rule: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    date_precision: Mapped[str] = mapped_column(String(60), nullable=False, default="Unknown", index=True)
    primary_date_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    sort_order_num: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    earliest_date_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    latest_date_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    estimated_date_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    confidence_level: Mapped[str] = mapped_column(String(40), nullable=False, default="Unknown")
    uncertainty_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_temporal_anomaly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )


class TimelineEvent(Base):
    __tablename__ = "timeline_events"
    __table_args__ = (UniqueConstraint("timeline_id", "event_id", name="uq_timeline_event"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timeline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("timelines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    display_note: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class EventTimestamp(Base):
    __tablename__ = "event_timestamps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    clock_role: Mapped[str] = mapped_column(String(60), nullable=False, default="Primary Story-World")
    character_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="SET NULL"), nullable=True
    )
    location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    date_label: Mapped[str] = mapped_column(String(200), nullable=False)
    end_date_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    elapsed_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    precision: Mapped[str] = mapped_column(String(60), nullable=False, default="Approximate Date")
    source_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    is_disputed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_primary_display: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class EventParticipant(Base):
    __tablename__ = "event_participants"
    __table_args__ = (
        UniqueConstraint("event_id", "entity_type", "entity_id", "role", name="uq_event_participant"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(80), nullable=False, default="Participant")
    custom_role_note: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class EventRelationship(Base):
    __tablename__ = "event_relationships"
    __table_args__ = (
        UniqueConstraint("source_event_id", "target_event_id", "relation_type", name="uq_event_rel"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relation_type: Mapped[str] = mapped_column(String(80), nullable=False, default="Before")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class ChronologySource(Base):
    __tablename__ = "chronology_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Manual")
    source_record_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_label: Mapped[str] = mapped_column(String(240), nullable=False)
    proposed_date_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    reliability_note: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Unconfirmed")
    excerpt_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CharacterExperiencedTime(Base):
    __tablename__ = "character_experienced_time"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    birth_date_label: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    birth_time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    chronological_age_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    subjective_age_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    current_story_age_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    time_in_other_dimensions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    time_in_stasis: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    temporal_anomaly_delta: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    known_absences: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_unknown_age: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_estimated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    calculation_basis: Mapped[str] = mapped_column(Text, nullable=False, default="")
    author_override_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class CharacterKnowledgeRecord(Base):
    __tablename__ = "character_knowledge_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="SET NULL"), nullable=True, index=True
    )
    information_title: Mapped[str] = mapped_column(String(240), nullable=False)
    learned_date_label: Mapped[str] = mapped_column(String(180), nullable=False, default="")
    time_system_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("time_systems.id", ondelete="SET NULL"), nullable=True
    )
    how_learned: Mapped[str] = mapped_column(String(80), nullable=False, default="Unknown")
    informed_by_character_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="SET NULL"), nullable=True
    )
    informed_by_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    is_accurate: Mapped[str] = mapped_column(String(40), nullable=False, default="Unknown")
    completeness: Mapped[str] = mapped_column(String(40), nullable=False, default="Unknown")
    character_belief: Mapped[str] = mapped_column(Text, nullable=False, default="")
    was_later_corrected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    correction_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    evidence_source: Mapped[str] = mapped_column(String(240), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )
