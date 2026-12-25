"""Pydantic schemas for Storyverse V0.7: Timeline & Temporal Canon."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ==================== TIME SYSTEMS & UNITS ====================


class MonthDef(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    days: int | None = None
    notes: str = ""


class TimeUnitCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    plural_name: str = ""
    symbol: str = ""
    order_index: int = 1
    units_per_parent: float | None = None
    parent_unit_name: str = ""
    notes: str = ""


class TimeUnitRead(TimeUnitCreate):
    id: int
    time_system_id: int


class TimeSystemCreate(BaseModel):
    universe_id: int | None = None
    parent_time_system_id: int | None = None
    scope_entity_type: str = "Universe"
    scope_entity_id: int | None = None
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    calendar_name: str = ""
    calendar_type: str = "Standard"
    is_complete: bool = False
    year_length_note: str = ""
    day_length_note: str = ""
    months: list[MonthDef] = Field(default_factory=list)
    epoch_reference: str = ""
    date_format_pattern: str = ""
    canon_status: str = "Confirmed Canon"
    notes: str = ""


class TimeSystemUpdate(BaseModel):
    universe_id: int | None = None
    parent_time_system_id: int | None = None
    scope_entity_type: str | None = None
    scope_entity_id: int | None = None
    name: str | None = None
    description: str | None = None
    calendar_name: str | None = None
    calendar_type: str | None = None
    is_complete: bool | None = None
    year_length_note: str | None = None
    day_length_note: str | None = None
    months: list[MonthDef] | None = None
    epoch_reference: str | None = None
    date_format_pattern: str | None = None
    canon_status: str | None = None
    notes: str | None = None


class TimeSystemRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    parent_time_system_id: int | None = None
    parent_time_system_name: str | None = None
    scope_entity_type: str
    scope_entity_id: int | None = None
    name: str
    description: str
    calendar_name: str
    calendar_type: str
    is_complete: bool
    year_length_note: str
    day_length_note: str
    months: list[MonthDef] = Field(default_factory=list)
    epoch_reference: str
    date_format_pattern: str
    canon_status: str
    notes: str
    units: list[TimeUnitRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


# ==================== TIME CONVERSIONS ====================


class TimeConversionCreate(BaseModel):
    source_time_system_id: int
    target_time_system_id: int
    source_quantity: float = Field(default=1.0, gt=0)
    source_unit: str = Field(default="hour", min_length=1, max_length=80)
    target_quantity: float = Field(default=1.0, gt=0)
    target_unit: str = Field(default="hour", min_length=1, max_length=80)
    direction_mode: str = "bidirectional"
    conversion_type: str = "constant"
    temporal_condition: str = "Normal"
    location_id: int | None = None
    validity_period: str = ""
    condition_rules: str = ""
    exceptions: str = ""
    is_ambiguous: bool = False
    canon_status: str = "Confirmed Canon"
    notes: str = ""


class TimeConversionRead(TimeConversionCreate):
    id: int
    source_time_system_name: str
    target_time_system_name: str
    location_name: str | None = None
    created_at: datetime
    updated_at: datetime


class TimeConvertCalcRequest(BaseModel):
    conversion_id: int
    input_value: float
    direction: str = "forward"  # "forward" (source->target) | "reverse" (target->source)


class TimeConvertCalcResponse(BaseModel):
    conversion_id: int
    direction: str
    input_clock_name: str
    input_value: float
    input_unit: str
    output_clock_name: str
    output_value: float | None = None
    output_unit: str
    temporal_condition: str
    conversion_type: str
    is_exact: bool
    warnings: list[str] = Field(default_factory=list)


# ==================== TIMELINES ====================


class TimelineCreate(BaseModel):
    universe_id: int | None = None
    parent_timeline_id: int | None = None
    primary_time_system_id: int | None = None
    branch_origin_event_id: int | None = None
    name: str = Field(..., min_length=1, max_length=200)
    timeline_type: str = "Main"
    description: str = ""
    status: str = "Confirmed"
    branch_origin_note: str = ""
    canon_status: str = "Confirmed Canon"
    tags: str = ""
    notes: str = ""


class TimelineUpdate(BaseModel):
    universe_id: int | None = None
    parent_timeline_id: int | None = None
    primary_time_system_id: int | None = None
    branch_origin_event_id: int | None = None
    name: str | None = None
    timeline_type: str | None = None
    description: str | None = None
    status: str | None = None
    branch_origin_note: str | None = None
    canon_status: str | None = None
    tags: str | None = None
    notes: str | None = None


class TimelineRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    parent_timeline_id: int | None = None
    parent_timeline_name: str | None = None
    primary_time_system_id: int | None = None
    primary_time_system_name: str | None = None
    branch_origin_event_id: int | None = None
    name: str
    timeline_type: str
    description: str
    status: str
    branch_origin_note: str
    canon_status: str
    tags: str
    notes: str
    event_count: int = 0
    created_at: datetime
    updated_at: datetime


# ==================== EVENTS, CLOCKS, PARTICIPANTS, SOURCES ====================


class EventTimestampCreate(BaseModel):
    time_system_id: int | None = None
    clock_role: str = "Primary Story-World"
    character_id: int | None = None
    location_id: int | None = None
    date_label: str = Field(..., min_length=1, max_length=200)
    end_date_label: str = ""
    elapsed_label: str = ""
    precision: str = "Approximate Date"
    source_label: str = ""
    is_disputed: bool = False
    is_primary_display: bool = False
    notes: str = ""


class EventTimestampRead(EventTimestampCreate):
    id: int
    event_id: int
    time_system_name: str | None = None
    character_name: str | None = None
    location_name: str | None = None
    created_at: datetime


class EventParticipantCreate(BaseModel):
    entity_type: str = Field(..., min_length=1, max_length=60)
    entity_id: int
    role: str = "Participant"
    custom_role_note: str = ""
    notes: str = ""


class EventParticipantRead(EventParticipantCreate):
    id: int
    event_id: int
    entity_label: str = ""
    created_at: datetime


class EventRelationshipCreate(BaseModel):
    source_event_id: int
    target_event_id: int
    relation_type: str = "Before"
    canon_status: str = "Confirmed Canon"
    notes: str = ""


class EventRelationshipRead(EventRelationshipCreate):
    id: int
    source_event_name: str
    target_event_name: str
    created_at: datetime


class ChronologySourceCreate(BaseModel):
    source_type: str = "Manual"
    source_record_id: int | None = None
    source_label: str = Field(..., min_length=1, max_length=240)
    proposed_date_label: str = ""
    reliability_note: str = ""
    canon_status: str = "Unconfirmed"
    excerpt_notes: str = ""


class ChronologySourceRead(ChronologySourceCreate):
    id: int
    event_id: int
    created_at: datetime


class EventCreate(BaseModel):
    universe_id: int | None = None
    series_id: int | None = None
    project_id: int | None = None
    part_id: int | None = None
    primary_time_system_id: int | None = None
    timeline_ids: list[int] = Field(default_factory=list)
    name: str = Field(..., min_length=1, max_length=240)
    description: str = ""
    category: str = "Historical"
    importance: str = "Secondary"
    status: str = "Confirmed"
    canon_status: str = "Unconfirmed"
    duration_type: str = "Instantaneous"
    duration_note: str = ""
    repetition_rule: str = ""
    date_precision: str = "Unknown"
    primary_date_label: str = ""
    sort_order_num: float | None = None
    earliest_date_label: str = ""
    latest_date_label: str = ""
    estimated_date_label: str = ""
    confidence_level: str = "Unknown"
    uncertainty_notes: str = ""
    is_temporal_anomaly: bool = False
    tags: str = ""
    notes: str = ""


class EventUpdate(BaseModel):
    universe_id: int | None = None
    series_id: int | None = None
    project_id: int | None = None
    part_id: int | None = None
    primary_time_system_id: int | None = None
    name: str | None = None
    description: str | None = None
    category: str | None = None
    importance: str | None = None
    status: str | None = None
    canon_status: str | None = None
    duration_type: str | None = None
    duration_note: str | None = None
    repetition_rule: str | None = None
    date_precision: str | None = None
    primary_date_label: str | None = None
    sort_order_num: float | None = None
    earliest_date_label: str | None = None
    latest_date_label: str | None = None
    estimated_date_label: str | None = None
    confidence_level: str | None = None
    uncertainty_notes: str | None = None
    is_temporal_anomaly: bool | None = None
    tags: str | None = None
    notes: str | None = None


class EventSummaryRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    series_id: int | None = None
    project_id: int | None = None
    project_title: str | None = None
    part_id: int | None = None
    primary_time_system_id: int | None = None
    primary_time_system_name: str | None = None
    name: str
    description: str
    category: str
    importance: str
    status: str
    canon_status: str
    duration_type: str
    duration_note: str
    repetition_rule: str
    date_precision: str
    primary_date_label: str
    sort_order_num: float | None = None
    confidence_level: str
    is_temporal_anomaly: bool
    tags: str
    timeline_ids: list[int] = Field(default_factory=list)
    timeline_names: list[str] = Field(default_factory=list)
    participant_count: int = 0
    timestamp_count: int = 0
    disputed_timestamp_count: int = 0
    source_count: int = 0
    created_at: datetime
    updated_at: datetime


class EventDetailRead(EventSummaryRead):
    earliest_date_label: str
    latest_date_label: str
    estimated_date_label: str
    uncertainty_notes: str
    notes: str
    timestamps: list[EventTimestampRead] = Field(default_factory=list)
    participants: list[EventParticipantRead] = Field(default_factory=list)
    outgoing_relations: list[EventRelationshipRead] = Field(default_factory=list)
    incoming_relations: list[EventRelationshipRead] = Field(default_factory=list)
    sources: list[ChronologySourceRead] = Field(default_factory=list)
    knowledge_records_count: int = 0


# ==================== CHARACTER EXPERIENCED TIME & KNOWLEDGE ====================


class ExperiencedTimeUpsert(BaseModel):
    birth_date_label: str = ""
    birth_time_system_id: int | None = None
    chronological_age_label: str = ""
    subjective_age_label: str = ""
    current_story_age_label: str = ""
    time_in_other_dimensions: str = ""
    time_in_stasis: str = ""
    temporal_anomaly_delta: str = ""
    known_absences: str = ""
    is_unknown_age: bool = False
    is_estimated: bool = False
    calculation_basis: str = ""
    author_override_note: str = ""


class ExperiencedTimeRead(ExperiencedTimeUpsert):
    character_id: int
    character_name: str
    birth_time_system_name: str | None = None
    updated_at: datetime | None = None


class KnowledgeRecordCreate(BaseModel):
    character_id: int
    event_id: int | None = None
    information_title: str = Field(..., min_length=1, max_length=240)
    learned_date_label: str = ""
    time_system_id: int | None = None
    how_learned: str = "Unknown"
    informed_by_character_id: int | None = None
    informed_by_label: str = ""
    is_accurate: str = "Unknown"
    completeness: str = "Unknown"
    character_belief: str = ""
    was_later_corrected: bool = False
    correction_note: str = ""
    evidence_source: str = ""
    notes: str = ""


class KnowledgeRecordRead(KnowledgeRecordCreate):
    id: int
    character_name: str
    event_name: str | None = None
    time_system_name: str | None = None
    informed_by_character_name: str | None = None
    created_at: datetime
    updated_at: datetime


class ChronologyWarning(BaseModel):
    severity: str  # "warning" | "error" | "info"
    code: str
    message: str
    entity_type: str
    entity_ids: list[int] = Field(default_factory=list)


class TimelineCompareResponse(BaseModel):
    timeline_a: TimelineRead
    timeline_b: TimelineRead
    shared_events: list[EventSummaryRead] = Field(default_factory=list)
    only_in_a: list[EventSummaryRead] = Field(default_factory=list)
    only_in_b: list[EventSummaryRead] = Field(default_factory=list)


class CharacterTimelineSummary(BaseModel):
    character_id: int
    character_name: str
    experienced_time: ExperiencedTimeRead
    events: list[EventSummaryRead] = Field(default_factory=list)
    knowledge_records: list[KnowledgeRecordRead] = Field(default_factory=list)
