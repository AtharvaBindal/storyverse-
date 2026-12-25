"""Pydantic schemas for Storyverse V0.8: Story & Chapter Manager."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class StructureLabelsSchema(BaseModel):
    book_label: str = "Book"
    part_label: str = "Part"
    chapter_label: str = "Chapter"
    scene_label: str = "Scene"


class TreatmentTemplateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=140)
    description: str = ""
    sections: list[dict[str, str]] = Field(default_factory=list)


class TreatmentTemplateRead(TreatmentTemplateCreate):
    id: int
    created_at: datetime


class ChapterContentSchema(BaseModel):
    synopsis: str = ""
    prose_html: str = ""
    prose_text: str = ""
    author_notes: str = ""
    continuity_notes: str = ""
    revision_notes: str = ""
    expected_version_seq: int | None = None


class ChapterContentRead(BaseModel):
    chapter_id: int
    synopsis: str = ""
    prose_html: str = ""
    prose_text: str = ""
    author_notes: str = ""
    continuity_notes: str = ""
    revision_notes: str = ""
    word_count: int = 0
    char_count: int = 0
    version_seq: int = 1
    updated_at: datetime | None = None


class ChapterTreatmentSchema(BaseModel):
    template_name: str = "Standard Treatment"
    one_paragraph_outline: str = ""
    detailed_treatment: str = ""
    scene_by_scene_treatment: str = ""
    character_focus_treatment: str = ""
    plot_focus_treatment: str = ""
    conflict_resolution: str = ""
    objectives: str = ""
    setup_payoff: str = ""
    foreshadowing: str = ""
    revelations: str = ""
    emotional_progression: str = ""
    consequences: str = ""
    custom_sections: list[dict[str, str]] = Field(default_factory=list)


class ChapterCreate(BaseModel):
    project_id: int
    part_id: int | None = None
    chapter_code: str = ""
    title: str = Field(..., min_length=1, max_length=240)
    chapter_number: int | None = None
    reading_order_num: float | None = None
    description: str = ""
    summary: str = ""
    status: str = "Planned"
    importance: str = "Standard"
    canon_status: str = "Unconfirmed"
    tags: str = ""
    pov_mode: str = "Third Person Limited"
    narrative_perspective: str = ""
    tense: str = "Past"
    narrator_label: str = ""
    tone: str = ""
    primary_character_id: int | None = None
    timeline_id: int | None = None
    chronology_label: str = ""
    narrative_type: str = "Standard"
    is_nonlinear: bool = False


class ChapterUpdate(BaseModel):
    part_id: int | None = None
    chapter_code: str | None = None
    title: str | None = None
    chapter_number: int | None = None
    reading_order_num: float | None = None
    description: str | None = None
    summary: str | None = None
    status: str | None = None
    importance: str | None = None
    canon_status: str | None = None
    tags: str | None = None
    pov_mode: str | None = None
    narrative_perspective: str | None = None
    tense: str | None = None
    narrator_label: str | None = None
    tone: str | None = None
    primary_character_id: int | None = None
    timeline_id: int | None = None
    chronology_label: str | None = None
    narrative_type: str | None = None
    is_nonlinear: bool | None = None


class SceneParticipantCreate(BaseModel):
    character_id: int
    role: str = "Main Participant"
    custom_role_note: str = ""
    is_first_appearance: bool = False
    is_mentioned_only: bool = False
    notes: str = ""


class SceneParticipantRead(SceneParticipantCreate):
    id: int
    scene_id: int
    character_name: str
    character_status: str = ""


class SceneCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=240)
    scene_number: int | None = None
    summary: str = ""
    purpose: str = ""
    location_id: int | None = None
    event_id: int | None = None
    time_system_id: int | None = None
    time_label: str = ""
    chronology_type: str = "Standard"
    pov_character_id: int | None = None
    narrative_perspective: str = ""
    tense: str = ""
    narrator_label: str = ""
    tone: str = ""
    status: str = "Planned"
    draft_html: str = ""
    draft_text: str = ""
    notes: str = ""


class SceneUpdate(BaseModel):
    chapter_id: int | None = None
    title: str | None = None
    scene_number: int | None = None
    summary: str | None = None
    purpose: str | None = None
    location_id: int | None = None
    event_id: int | None = None
    time_system_id: int | None = None
    time_label: str | None = None
    chronology_type: str | None = None
    pov_character_id: int | None = None
    narrative_perspective: str | None = None
    tense: str | None = None
    narrator_label: str | None = None
    tone: str | None = None
    status: str | None = None
    draft_html: str | None = None
    draft_text: str | None = None
    notes: str | None = None
    expected_version_seq: int | None = None


class SceneRead(BaseModel):
    id: int
    chapter_id: int
    scene_number: int
    title: str
    summary: str
    purpose: str
    location_id: int | None = None
    location_name: str | None = None
    event_id: int | None = None
    event_name: str | None = None
    time_system_id: int | None = None
    time_system_name: str | None = None
    time_label: str
    chronology_type: str
    pov_character_id: int | None = None
    pov_character_name: str | None = None
    narrative_perspective: str
    tense: str
    narrator_label: str
    tone: str
    status: str
    draft_html: str
    draft_text: str
    word_count: int
    notes: str
    version_seq: int
    participants: list[SceneParticipantRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class StoryEntityLinkCreate(BaseModel):
    scope_type: str = "chapter"  # "chapter" | "scene"
    scope_id: int
    entity_type: str
    entity_id: int
    link_role: str = "Referenced"
    notes: str = ""


class StoryEntityLinkRead(StoryEntityLinkCreate):
    id: int
    entity_label: str
    canon_status: str = ""
    created_at: datetime


class StoryRevisionCreate(BaseModel):
    scope_type: str = "chapter"
    scope_id: int
    revision_label: str = ""
    is_alternate_draft: bool = False
    revision_notes: str = ""


class StoryRevisionRead(BaseModel):
    id: int
    scope_type: str
    scope_id: int
    revision_number: int
    revision_label: str
    is_alternate_draft: bool
    content_html: str
    content_text: str
    word_count: int
    revision_notes: str
    created_at: datetime


class ChapterSummaryRead(BaseModel):
    id: int
    project_id: int
    project_title: str = ""
    part_id: int | None = None
    part_title: str | None = None
    chapter_code: str
    title: str
    chapter_number: int
    reading_order_num: float | None = None
    description: str
    summary: str
    status: str
    importance: str
    canon_status: str
    tags: str
    word_count: int
    char_count: int
    pov_mode: str
    tense: str
    primary_character_id: int | None = None
    primary_character_name: str | None = None
    timeline_id: int | None = None
    timeline_name: str | None = None
    chronology_label: str
    narrative_type: str
    is_nonlinear: bool
    scene_count: int = 0
    revision_count: int = 0
    version_seq: int = 1
    created_at: datetime
    updated_at: datetime


class ChapterDetailRead(ChapterSummaryRead):
    narrative_perspective: str
    narrator_label: str
    tone: str
    content: ChapterContentRead
    treatment: ChapterTreatmentSchema
    scenes: list[SceneRead] = Field(default_factory=list)
    entity_links: list[StoryEntityLinkRead] = Field(default_factory=list)
    prev_chapter_id: int | None = None
    next_chapter_id: int | None = None


class ReorderIdsRequest(BaseModel):
    ids: list[int]


class SceneSplitRequest(BaseModel):
    split_index: int | None = None
    new_title: str = ""


class SceneCombineRequest(BaseModel):
    other_scene_id: int


class ChapterContinuityWarning(BaseModel):
    severity: str
    code: str
    message: str


class ChapterContinuityResponse(BaseModel):
    chapter_id: int
    chapter_title: str
    characters: list[dict[str, Any]] = Field(default_factory=list)
    events: list[dict[str, Any]] = Field(default_factory=list)
    locations: list[dict[str, Any]] = Field(default_factory=list)
    lore: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[ChapterContinuityWarning] = Field(default_factory=list)


class StoryProgressResponse(BaseModel):
    scope: str
    scope_id: int | None = None
    total_chapters: int = 0
    planned_chapters: int = 0
    outlined_chapters: int = 0
    drafted_chapters: int = 0
    finalized_chapters: int = 0
    awaiting_revision: int = 0
    total_words: int = 0
    average_chapter_words: int = 0
    scene_count: int = 0
    completion_pct: float = 0.0
    recent_chapters: list[ChapterSummaryRead] = Field(default_factory=list)


class ImportChapterTextRequest(BaseModel):
    project_id: int
    part_id: int | None = None
    filename: str = "chapter.md"
    content: str
    title: str = ""
    commit: bool = False
    duplicate_strategy: str = "skip"  # "skip" | "rename"
