"""Pydantic schemas for Storyverse V0.6: Relationships & Bloodlines."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CharacterMini(BaseModel):
    id: int
    full_name: str
    category: str = ""
    status: str = ""
    species: str = ""
    universe_id: int | None = None
    profile_image_path: str | None = None


class RelationshipTypeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    reverse_name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(default="Custom", max_length=40)
    is_bidirectional: bool = True
    is_ancestry: bool = False


class RelationshipTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    reverse_name: str
    category: str
    is_bidirectional: bool
    is_ancestry: bool
    is_custom: bool


class RelationshipHistoryCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    state_before: str = Field(default="", max_length=120)
    state_after: str = Field(default="", max_length=120)
    project_id: int | None = None
    timeline_reference: str = Field(default="", max_length=160)


class RelationshipHistoryRead(BaseModel):
    id: int
    relationship_id: int
    title: str
    description: str
    state_before: str
    state_after: str
    project_id: int | None = None
    project_title: str | None = None
    timeline_reference: str
    created_at: datetime


class RelationshipCreate(BaseModel):
    source_character_id: int
    target_character_id: int
    relationship_type: str = Field(..., min_length=1, max_length=100)
    reverse_label: str = Field(default="", max_length=100)
    category: str = Field(default="", max_length=40)
    is_mutual: bool | None = None
    is_ancestry: bool | None = None
    lineage_kind: str = Field(default="", max_length=40)
    status: str = Field(default="Active", max_length=40)
    importance: str = Field(default="Secondary", max_length=40)
    description: str = ""
    start_ref: str = Field(default="", max_length=160)
    end_ref: str = Field(default="", max_length=160)
    faction_lore_id: int | None = None
    canon_status: str = Field(default="Confirmed Canon", max_length=60)
    notes: str = ""


class RelationshipUpdate(BaseModel):
    relationship_type: str | None = Field(default=None, min_length=1, max_length=100)
    reverse_label: str | None = Field(default=None, max_length=100)
    category: str | None = Field(default=None, max_length=40)
    is_mutual: bool | None = None
    lineage_kind: str | None = Field(default=None, max_length=40)
    status: str | None = Field(default=None, max_length=40)
    importance: str | None = Field(default=None, max_length=40)
    description: str | None = None
    start_ref: str | None = Field(default=None, max_length=160)
    end_ref: str | None = Field(default=None, max_length=160)
    faction_lore_id: int | None = None
    canon_status: str | None = Field(default=None, max_length=60)
    notes: str | None = None


class RelationshipRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    source_character_id: int
    target_character_id: int
    source_character: CharacterMini
    target_character: CharacterMini
    relationship_type: str
    reverse_label: str
    category: str
    is_mutual: bool
    is_ancestry: bool
    lineage_kind: str
    status: str
    importance: str
    description: str
    start_ref: str
    end_ref: str
    faction_lore_id: int | None = None
    faction_lore_name: str | None = None
    canon_status: str
    notes: str
    history_count: int = 0
    created_at: datetime
    updated_at: datetime


class RelationshipDetailRead(RelationshipRead):
    history: list[RelationshipHistoryRead] = Field(default_factory=list)


class CharacterConnectionItem(BaseModel):
    relationship_id: int
    other_character: CharacterMini
    display_label: str
    direction: str  # "outgoing" | "incoming" | "mutual"
    category: str
    lineage_kind: str = ""
    status: str
    importance: str
    description: str = ""
    start_ref: str = ""
    end_ref: str = ""
    canon_status: str = "Confirmed Canon"


class FamilyTreeNode(BaseModel):
    character: CharacterMini
    relationship_id: int | None = None
    relation_label: str = ""
    lineage_kind: str = ""
    status: str = ""
    is_inferred_sibling: bool = False
    children: list["FamilyTreeNode"] = Field(default_factory=list)


FamilyTreeNode.model_rebuild()


class FamilyTreeResponse(BaseModel):
    root: CharacterMini
    parents: list[FamilyTreeNode] = Field(default_factory=list)
    children: list[FamilyTreeNode] = Field(default_factory=list)
    siblings: list[FamilyTreeNode] = Field(default_factory=list)
    spouses: list[FamilyTreeNode] = Field(default_factory=list)
    grandparents: list[FamilyTreeNode] = Field(default_factory=list)
    grandchildren: list[FamilyTreeNode] = Field(default_factory=list)
    ancestors: list[FamilyTreeNode] = Field(default_factory=list)
    descendants: list[FamilyTreeNode] = Field(default_factory=list)
    other_family: list[CharacterConnectionItem] = Field(default_factory=list)


class BloodlineCreate(BaseModel):
    universe_id: int | None = None
    name: str = Field(..., min_length=1, max_length=200)
    alt_names: str = Field(default="", max_length=400)
    description: str = ""
    origin: str = ""
    founding_ancestor_id: int | None = None
    primary_location_id: int | None = None
    civilization_id: int | None = None
    species_id: int | None = None
    historical_background: str = ""
    special_characteristics: str = ""
    political_significance: str = ""
    status: str = Field(default="Active", max_length=60)
    canon_status: str = Field(default="Confirmed Canon", max_length=60)
    tags: str = ""
    notes: str = ""


class BloodlineUpdate(BaseModel):
    universe_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    alt_names: str | None = Field(default=None, max_length=400)
    description: str | None = None
    origin: str | None = None
    founding_ancestor_id: int | None = None
    primary_location_id: int | None = None
    civilization_id: int | None = None
    species_id: int | None = None
    historical_background: str | None = None
    special_characteristics: str | None = None
    political_significance: str | None = None
    status: str | None = Field(default=None, max_length=60)
    canon_status: str | None = Field(default=None, max_length=60)
    tags: str | None = None
    notes: str | None = None


class BloodlineBranchCreate(BaseModel):
    parent_branch_id: int | None = None
    founding_character_id: int | None = None
    primary_location_id: int | None = None
    name: str = Field(..., min_length=1, max_length=200)
    origin: str = ""
    description: str = ""
    historical_background: str = ""
    distinguishing_traits: str = ""
    status: str = Field(default="Active", max_length=60)
    notes: str = ""


class BloodlineBranchUpdate(BaseModel):
    parent_branch_id: int | None = None
    founding_character_id: int | None = None
    primary_location_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    origin: str | None = None
    description: str | None = None
    historical_background: str | None = None
    distinguishing_traits: str | None = None
    status: str | None = Field(default=None, max_length=60)
    notes: str | None = None


class BloodlineBranchRead(BaseModel):
    id: int
    bloodline_id: int
    parent_branch_id: int | None = None
    parent_branch_name: str | None = None
    founding_character_id: int | None = None
    founding_character_name: str | None = None
    primary_location_id: int | None = None
    primary_location_name: str | None = None
    name: str
    origin: str
    description: str
    historical_background: str
    distinguishing_traits: str
    status: str
    notes: str
    member_count: int = 0
    created_at: datetime
    updated_at: datetime


class BloodlineMembershipCreate(BaseModel):
    character_id: int
    branch_id: int | None = None
    lineage_type: str = Field(default="Biological", max_length=40)
    generation_label: str = Field(default="", max_length=100)
    is_confirmed: bool = True
    notes: str = ""


class BloodlineMembershipRead(BaseModel):
    id: int
    bloodline_id: int
    branch_id: int | None = None
    branch_name: str | None = None
    character: CharacterMini
    lineage_type: str
    generation_label: str
    is_confirmed: bool
    notes: str
    created_at: datetime


class InheritedTraitCreate(BaseModel):
    universe_id: int | None = None
    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="Physical", max_length=80)
    description: str = ""
    origin: str = ""
    inheritance_conditions: str = ""
    known_exceptions: str = ""
    linked_lore_id: int | None = None
    canon_status: str = Field(default="Confirmed Canon", max_length=60)
    notes: str = ""


class InheritedTraitUpdate(BaseModel):
    universe_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=80)
    description: str | None = None
    origin: str | None = None
    inheritance_conditions: str | None = None
    known_exceptions: str | None = None
    linked_lore_id: int | None = None
    canon_status: str | None = Field(default=None, max_length=60)
    notes: str | None = None


class InheritedTraitRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    name: str
    category: str
    description: str
    origin: str
    inheritance_conditions: str
    known_exceptions: str
    linked_lore_id: int | None = None
    linked_lore_name: str | None = None
    canon_status: str
    notes: str
    bloodline_count: int = 0
    expression_count: int = 0
    created_at: datetime
    updated_at: datetime


class BloodlineTraitLinkCreate(BaseModel):
    trait_id: int
    branch_id: int | None = None
    notes: str = ""


class BloodlineTraitLinkRead(BaseModel):
    id: int
    bloodline_id: int
    branch_id: int | None = None
    branch_name: str | None = None
    trait: InheritedTraitRead
    notes: str


class CharacterTraitExpressionCreate(BaseModel):
    trait_id: int
    bloodline_id: int | None = None
    expression_status: str = Field(default="Expressed", max_length=40)
    notes: str = ""


class CharacterTraitExpressionRead(BaseModel):
    id: int
    character_id: int
    character_name: str
    trait_id: int
    trait_name: str
    trait_category: str
    bloodline_id: int | None = None
    bloodline_name: str | None = None
    expression_status: str
    notes: str
    updated_at: datetime


class BloodlineEventCreate(BaseModel):
    branch_id: int | None = None
    event_type: str = Field(default="Other", max_length=60)
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    location_id: int | None = None
    timeline_reference: str = Field(default="", max_length=160)
    status_before: str = Field(default="", max_length=60)
    status_after: str = Field(default="", max_length=60)
    relevant_character_ids: list[int] = Field(default_factory=list)
    lore_refs: list[dict[str, Any]] = Field(default_factory=list)
    notes: str = ""
    apply_status_to_bloodline: bool = False


class BloodlineEventRead(BaseModel):
    id: int
    bloodline_id: int
    branch_id: int | None = None
    branch_name: str | None = None
    event_type: str
    name: str
    description: str
    location_id: int | None = None
    location_name: str | None = None
    timeline_reference: str
    status_before: str
    status_after: str
    relevant_character_ids: list[int] = Field(default_factory=list)
    relevant_characters: list[CharacterMini] = Field(default_factory=list)
    lore_refs: list[dict[str, Any]] = Field(default_factory=list)
    notes: str
    created_at: datetime


class BloodlineSummaryRead(BaseModel):
    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    name: str
    alt_names: str
    description: str
    origin: str
    founding_ancestor_id: int | None = None
    founding_ancestor_name: str | None = None
    primary_location_id: int | None = None
    primary_location_name: str | None = None
    civilization_id: int | None = None
    civilization_name: str | None = None
    species_id: int | None = None
    species_name: str | None = None
    status: str
    canon_status: str
    tags: str
    branch_count: int = 0
    member_count: int = 0
    trait_count: int = 0
    event_count: int = 0
    created_at: datetime
    updated_at: datetime


class BloodlineDetailRead(BloodlineSummaryRead):
    historical_background: str
    special_characteristics: str
    political_significance: str
    notes: str
    branches: list[BloodlineBranchRead] = Field(default_factory=list)
    memberships: list[BloodlineMembershipRead] = Field(default_factory=list)
    traits: list[BloodlineTraitLinkRead] = Field(default_factory=list)
    events: list[BloodlineEventRead] = Field(default_factory=list)


class BloodlineLineageResponse(BaseModel):
    bloodline: BloodlineSummaryRead
    branches: list[dict[str, Any]] = Field(default_factory=list)
    members: list[dict[str, Any]] = Field(default_factory=list)
    ancestry_edges: list[dict[str, Any]] = Field(default_factory=list)
    traits: list[BloodlineTraitLinkRead] = Field(default_factory=list)


class CharacterConnectionsSummary(BaseModel):
    character_id: int
    character_name: str
    total_relationships: int = 0
    family: list[CharacterConnectionItem] = Field(default_factory=list)
    social: list[CharacterConnectionItem] = Field(default_factory=list)
    romantic: list[CharacterConnectionItem] = Field(default_factory=list)
    political: list[CharacterConnectionItem] = Field(default_factory=list)
    custom: list[CharacterConnectionItem] = Field(default_factory=list)
    bloodlines: list[dict[str, Any]] = Field(default_factory=list)
    trait_expressions: list[CharacterTraitExpressionRead] = Field(default_factory=list)


class RelationshipSearchResult(BaseModel):
    entity_type: str  # "relationship" | "bloodline" | "branch" | "trait" | "event"
    id: int
    parent_id: int | None = None
    title: str
    subtitle: str
    status: str = ""
    category: str = ""
    universe_name: str | None = None
