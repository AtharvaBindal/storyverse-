"""Pydantic schemas for Storyverse V0.3 Character Studio."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CustomNoteItem(BaseModel):
    label: str = Field(..., min_length=1, max_length=120)
    value: str = Field(default="", max_length=2000)


# ---------- Core Character ----------

class CharacterCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=200)
    universe_id: int | None = None
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)
    species: str = Field(default="", max_length=120)
    gender: str = Field(default="", max_length=80)
    age: str = Field(default="", max_length=80)
    date_of_birth: str = Field(default="", max_length=120)
    place_of_birth: str = Field(default="", max_length=200)
    original_location: str = Field(default="", max_length=200)
    current_location: str = Field(default="", max_length=200)
    category: str = Field(default="Supporting", max_length=80)
    original_status: str | None = Field(default=None, max_length=80)
    status: str = Field(default="Alive", max_length=80)
    importance: str = Field(default="Secondary", max_length=60)
    canon_status: str = Field(default="Confirmed", max_length=40)
    short_description: str = Field(default="", max_length=5000)
    is_mystery: bool = False

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Character name cannot be empty.")
        return cleaned


class CharacterUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=200)
    universe_id: int | None = None
    unassign_universe: bool = False
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    species: str | None = Field(default=None, max_length=120)
    gender: str | None = Field(default=None, max_length=80)
    age: str | None = Field(default=None, max_length=80)
    date_of_birth: str | None = Field(default=None, max_length=120)
    place_of_birth: str | None = Field(default=None, max_length=200)
    original_location: str | None = Field(default=None, max_length=200)
    current_location: str | None = Field(default=None, max_length=200)
    category: str | None = Field(default=None, max_length=80)
    original_status: str | None = Field(default=None, max_length=80)
    status: str | None = Field(default=None, max_length=80)
    importance: str | None = Field(default=None, max_length=60)
    canon_status: str | None = Field(default=None, max_length=40)
    short_description: str | None = Field(default=None, max_length=5000)
    is_mystery: bool | None = None

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Character name cannot be empty.")
        return cleaned


# ---------- Sub-entities ----------

class AliasCreate(BaseModel):
    alias_type: str = Field(default="Alias", max_length=40)
    value: str = Field(..., min_length=1, max_length=160)
    notes: str = Field(default="", max_length=1000)
    is_secret: bool = False

    @field_validator("value")
    @classmethod
    def strip_value(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Alias value cannot be empty.")
        return cleaned


class AliasRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alias_type: str
    value: str
    notes: str
    is_secret: bool
    created_at: datetime


class AppearanceSchema(BaseModel):
    height: str = ""
    weight: str = ""
    body_type: str = ""
    skin_tone: str = ""
    hair_colour: str = ""
    hair_style: str = ""
    eye_colour: str = ""
    facial_features: str = ""
    distinguishing_marks: str = ""
    scars: str = ""
    tattoos: str = ""
    clothing_style: str = ""
    accessories: str = ""
    general_description: str = ""
    custom_notes: list[CustomNoteItem] = Field(default_factory=list)


class PersonalitySchema(BaseModel):
    primary_traits: list[str] = Field(default_factory=list)
    secondary_traits: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    fears: list[str] = Field(default_factory=list)
    desires: list[str] = Field(default_factory=list)
    motivations: list[str] = Field(default_factory=list)
    ambitions: list[str] = Field(default_factory=list)
    beliefs: list[str] = Field(default_factory=list)
    values: list[str] = Field(default_factory=list)
    moral_alignment: str = ""
    emotional_tendencies: list[str] = Field(default_factory=list)
    temperament: str = ""
    habits: list[str] = Field(default_factory=list)
    quirks: list[str] = Field(default_factory=list)
    likes: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)
    insecurities: list[str] = Field(default_factory=list)
    internal_conflicts: list[str] = Field(default_factory=list)
    external_conflicts: list[str] = Field(default_factory=list)
    detailed_description: str = ""


class PsychologySchema(BaseModel):
    decision_making_style: str = ""
    reaction_under_pressure: str = ""
    response_to_danger: str = ""
    response_to_betrayal: str = ""
    response_to_authority: str = ""
    attitude_towards_power: str = ""
    attitude_towards_death: str = ""
    attitude_towards_relationships: str = ""
    social_behaviour: str = ""
    conflict_resolution_style: str = ""
    emotional_expression: str = ""
    psychological_vulnerabilities: str = ""
    notes: str = ""


class BackgroundSchema(BaseModel):
    childhood: str = ""
    family_background: str = ""
    education_training: str = ""
    childhood_events: str = ""
    past_experiences: str = ""
    major_achievements: str = ""
    major_failures: str = ""
    traumatic_experiences: str = ""
    previous_affiliations: str = ""
    previous_occupations: str = ""
    significant_historical_events: str = ""
    personal_history_summary: str = ""
    biography: str = ""


class AbilityCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    category: str = Field(default="", max_length=100)
    description: str = ""
    power_source: str = Field(default="", max_length=160)
    strengths: str = ""
    limitations: str = ""
    weaknesses: str = ""
    known_applications: str = ""
    restrictions: str = ""
    current_mastery: str = Field(default="", max_length=120)
    acquisition_method: str = ""
    is_active: bool = True
    canon_status: str = Field(default="Confirmed", max_length=40)


class AbilityUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    category: str | None = Field(default=None, max_length=100)
    description: str | None = None
    power_source: str | None = Field(default=None, max_length=160)
    strengths: str | None = None
    limitations: str | None = None
    weaknesses: str | None = None
    known_applications: str | None = None
    restrictions: str | None = None
    current_mastery: str | None = Field(default=None, max_length=120)
    acquisition_method: str | None = None
    is_active: bool | None = None
    canon_status: str | None = Field(default=None, max_length=40)


class AbilityRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str
    description: str
    power_source: str
    strengths: str
    limitations: str
    weaknesses: str
    known_applications: str
    restrictions: str
    current_mastery: str
    acquisition_method: str
    is_active: bool
    canon_status: str
    created_at: datetime
    updated_at: datetime


class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(default="Custom", max_length=80)
    proficiency: str = Field(default="", max_length=100)
    notes: str = ""


class SkillUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, max_length=80)
    proficiency: str | None = Field(default=None, max_length=100)
    notes: str | None = None


class SkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    category: str
    proficiency: str
    notes: str
    created_at: datetime
    updated_at: datetime


class DialogueProfileSchema(BaseModel):
    speaking_style: str = ""
    vocabulary_complexity: str = ""
    sentence_length: str = ""
    tone: str = ""
    accent_dialect: str = ""
    humour_style: str = ""
    common_expressions: list[str] = Field(default_factory=list)
    speech_habits: list[str] = Field(default_factory=list)
    frequent_phrases: list[str] = Field(default_factory=list)
    avoided_phrases: list[str] = Field(default_factory=list)
    argument_behaviour: str = ""
    emotional_conversation_behaviour: str = ""
    lying_behaviour: str = ""
    authority_speech_behaviour: str = ""
    friend_speech_behaviour: str = ""


class DialogueSampleCreate(BaseModel):
    context_label: str = Field(default="", max_length=160)
    sample_text: str = Field(..., min_length=1, max_length=5000)
    tone_notes: str = ""
    is_reference_only: bool = True


class DialogueSampleUpdate(BaseModel):
    context_label: str | None = Field(default=None, max_length=160)
    sample_text: str | None = Field(default=None, min_length=1, max_length=5000)
    tone_notes: str | None = None
    is_reference_only: bool | None = None


class DialogueSampleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    context_label: str
    sample_text: str
    tone_notes: str
    is_reference_only: bool
    created_at: datetime
    updated_at: datetime


class GoalSchema(BaseModel):
    primary_goal: str = ""
    secondary_goals: list[str] = Field(default_factory=list)
    long_term_ambitions: str = ""
    short_term_objectives: str = ""
    personal_mission: str = ""
    wants: str = ""
    needs: str = ""
    obstacles: str = ""
    willing_to_sacrifice: str = ""


class DevelopmentCreate(BaseModel):
    entry_type: str = Field(default="Milestone", max_length=80)
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    state_layer: str = Field(default="Historical", max_length=40)
    universe_id: int | None = None
    series_id: int | None = None
    project_id: int | None = None
    part_id: int | None = None
    timeline_reference: str = Field(default="", max_length=200)
    canon_status: str = Field(default="Confirmed", max_length=40)


class DevelopmentUpdate(BaseModel):
    entry_type: str | None = Field(default=None, max_length=80)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    state_layer: str | None = Field(default=None, max_length=40)
    universe_id: int | None = None
    series_id: int | None = None
    project_id: int | None = None
    part_id: int | None = None
    timeline_reference: str | None = Field(default=None, max_length=200)
    canon_status: str | None = Field(default=None, max_length=40)


class DevelopmentRead(BaseModel):
    id: int
    entry_type: str
    title: str
    description: str
    state_layer: str
    universe_id: int | None = None
    universe_name: str | None = None
    series_id: int | None = None
    series_name: str | None = None
    project_id: int | None = None
    project_title: str | None = None
    part_id: int | None = None
    part_title: str | None = None
    timeline_reference: str
    canon_status: str
    created_at: datetime
    updated_at: datetime


class AssociationCreate(BaseModel):
    series_id: int | None = None
    project_id: int | None = None
    role_note: str = Field(default="", max_length=160)
    appearance_note: str = ""


class AssociationRead(BaseModel):
    id: int
    series_id: int | None = None
    series_name: str | None = None
    project_id: int | None = None
    project_title: str | None = None
    project_type: str | None = None
    role_note: str
    appearance_note: str
    created_at: datetime


# ---------- Directory & Full Profile Responses ----------

class CharacterSummaryRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    full_name: str
    species: str
    category: str
    status: str
    importance: str
    canon_status: str
    profile_image_path: str | None = None
    short_description: str
    is_mystery: bool
    aliases: list[str] = Field(default_factory=list)
    ability_count: int = 0
    skill_count: int = 0
    development_count: int = 0
    association_count: int = 0
    last_accessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class CharacterListResponse(BaseModel):
    total: int
    items: list[CharacterSummaryRead]


class CharacterFullRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    full_name: str
    first_name: str
    last_name: str
    species: str
    gender: str
    age: str
    date_of_birth: str
    place_of_birth: str
    original_location: str
    current_location: str
    category: str
    original_status: str
    status: str
    importance: str
    canon_status: str
    profile_image_path: str | None = None
    short_description: str
    is_mystery: bool
    last_accessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    aliases: list[AliasRead] = Field(default_factory=list)
    appearance: AppearanceSchema = Field(default_factory=AppearanceSchema)
    personality: PersonalitySchema = Field(default_factory=PersonalitySchema)
    psychology: PsychologySchema = Field(default_factory=PsychologySchema)
    background: BackgroundSchema = Field(default_factory=BackgroundSchema)
    abilities: list[AbilityRead] = Field(default_factory=list)
    skills: list[SkillRead] = Field(default_factory=list)
    dialogue_profile: DialogueProfileSchema = Field(default_factory=DialogueProfileSchema)
    dialogue_samples: list[DialogueSampleRead] = Field(default_factory=list)
    goals: GoalSchema = Field(default_factory=GoalSchema)
    developments: list[DevelopmentRead] = Field(default_factory=list)
    associations: list[AssociationRead] = Field(default_factory=list)
    ai_context_note: str = (
        "Structured character record ready for future Master AI retrieval. "
        "Dialogue samples are reference material only unless explicitly marked canon."
    )
    meta: dict[str, Any] = Field(default_factory=dict)
