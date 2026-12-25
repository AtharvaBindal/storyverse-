"""Pydantic schemas for Storyverse V0.5 Lore Database & Canon Management."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CustomFieldDefinition(BaseModel):
    key: str = Field(..., min_length=1, max_length=80)
    label: str = Field(..., min_length=1, max_length=120)
    type: str = Field(default="text", max_length=20)  # "text" | "textarea"


class LoreCategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    description: str = ""
    field_definitions: list[CustomFieldDefinition] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Category name cannot be empty.")
        return c


class LoreCategoryRead(BaseModel):
    id: int
    name: str
    description: str
    is_custom: bool
    field_definitions: list[CustomFieldDefinition] = Field(default_factory=list)


class LoreCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    universe_id: int | None = None
    category: str = Field(default="Power System", max_length=120)
    short_summary: str = ""
    description: str = ""
    origin: str = ""
    history: str = ""
    tags: str = ""
    # Defaults to Unconfirmed — never auto-promoted to Confirmed Canon!
    canon_status: str = "Unconfirmed"
    canon_change_reason: str = ""
    references_notes: str = ""
    details: dict[str, Any] = Field(default_factory=dict)
    rule_scope: str = ""
    rule_exceptions: str = ""
    rule_conflicts_note: str = ""

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        c = v.strip()
        if not c:
            raise ValueError("Lore name cannot be empty.")
        return c


class LoreUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    universe_id: int | None = None
    unassign_universe: bool = False
    category: str | None = Field(default=None, max_length=120)
    short_summary: str | None = None
    description: str | None = None
    origin: str | None = None
    history: str | None = None
    tags: str | None = None
    canon_status: str | None = None
    canon_change_reason: str | None = None
    references_notes: str | None = None
    details: dict[str, Any] | None = None
    rule_scope: str | None = None
    rule_exceptions: str | None = None
    rule_conflicts_note: str | None = None
    change_reason: str = ""


class LoreRelationshipCreate(BaseModel):
    target_lore_id: int
    relation_type: str = Field(default="Related To", max_length=100)
    notes: str = ""


class LoreRelationshipRead(BaseModel):
    id: int
    direction: str  # "out" | "in"
    other_lore_id: int
    other_lore_name: str
    other_lore_category: str
    other_lore_canon_status: str
    relation_type: str
    notes: str


class LoreReferenceCreate(BaseModel):
    source_type: str = Field(default="Manual", max_length=60)
    source_record_id: int | None = None
    reference_label: str = Field(..., min_length=1, max_length=240)
    excerpt_notes: str = ""
    canon_status: str = "Unconfirmed"


class LoreReferenceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    source_type: str
    source_record_id: int | None = None
    reference_label: str
    excerpt_notes: str
    canon_status: str
    created_at: datetime


class LoreVersionRead(BaseModel):
    id: int
    version_number: int
    snapshot: dict[str, Any]
    change_reason: str
    created_at: datetime


class LoreAssociationCreate(BaseModel):
    entity_type: str = Field(..., max_length=60)
    entity_id: int
    role_note: str = ""


class LoreAssociationRead(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    entity_name: str
    entity_subtitle: str = ""
    role_note: str = ""


class ArtifactHistoryCreate(BaseModel):
    owner_label: str = ""
    location_label: str = ""
    era_reference: str = ""
    notes: str = ""


class ArtifactHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_label: str
    location_label: str
    era_reference: str
    notes: str
    created_at: datetime


class LoreSummaryRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    category: str
    is_custom_category: bool
    name: str
    short_summary: str
    description: str
    tags: str
    canon_status: str
    rule_scope: str = ""
    version_number: int
    relationship_count: int = 0
    reference_count: int = 0
    association_count: int = 0
    associated_locations: list[str] = Field(default_factory=list)
    updated_at: datetime


class LoreDetailRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    category: str
    is_custom_category: bool
    name: str
    short_summary: str
    description: str
    origin: str
    history: str
    tags: str
    canon_status: str
    canon_change_reason: str
    references_notes: str
    details: dict[str, Any] = Field(default_factory=dict)
    rule_scope: str = ""
    rule_exceptions: str = ""
    rule_conflicts_note: str = ""
    version_number: int
    relationships: list[LoreRelationshipRead] = Field(default_factory=list)
    references: list[LoreReferenceRead] = Field(default_factory=list)
    associations: list[LoreAssociationRead] = Field(default_factory=list)
    artifact_history: list[ArtifactHistoryRead] = Field(default_factory=list)
    version_count: int = 0
    created_at: datetime
    updated_at: datetime
    ai_note: str = (
        "Canon status must be checked before treating this entry as established fact. "
        "Rumours, Theories, Disputed, and Deprecated entries are not Confirmed Canon."
    )
