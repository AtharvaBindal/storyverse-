"""Pydantic schemas for Storyverse V0.9: Search & Continuity Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class GlobalSearchHit(BaseModel):
    entity_type: str
    entity_id: int
    title: str
    excerpt: str
    universe_id: int | None = None
    universe_name: str | None = None
    canon_status: str = ""
    route_hint: str = "dashboard"
    tags: str = ""


class GlobalSearchResponse(BaseModel):
    query: str
    total: int
    engine: str = "fts5"
    items: list[GlobalSearchHit] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str  # e.g. "character:1"
    entity_type: str
    entity_id: int
    label: str
    subtitle: str = ""
    canon_status: str = ""


class GraphEdge(BaseModel):
    source: str
    target: str
    label: str
    edge_kind: str = "link"


class KnowledgeGraphResponse(BaseModel):
    focus: str | None = None
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    isolated_entities: list[GraphNode] = Field(default_factory=list)


class ContinuityScanRequest(BaseModel):
    scope_type: str = "all"  # "all" | "universe" | "project" | "chapter"
    scope_id: int | None = None
    categories: list[str] = Field(default_factory=lambda: ["Character", "Knowledge", "Timeline", "World", "Lore", "Story"])


class IssueEvidenceRead(BaseModel):
    id: int
    entity_type: str
    entity_id: int
    entity_label: str
    evidence_role: str
    excerpt: str
    canon_status: str


class IssueHistoryRead(BaseModel):
    id: int
    status_before: str
    status_after: str
    note: str
    created_at: datetime


class ContinuityIssueRead(BaseModel):
    id: int
    run_id: int | None = None
    universe_id: int | None = None
    category: str
    rule_code: str
    title: str
    explanation: str
    severity: str
    confidence: str
    status: str
    conflicting_values: str
    suggested_steps: str
    investigation_notes: str
    intentional_explanation: str
    affected_entities: list[dict[str, Any]] = Field(default_factory=list)
    evidence: list[IssueEvidenceRead] = Field(default_factory=list)
    history: list[IssueHistoryRead] = Field(default_factory=list)
    detected_at: datetime
    updated_at: datetime


class IssueUpdateRequest(BaseModel):
    status: str | None = None
    investigation_notes: str | None = None
    intentional_explanation: str | None = None
    note: str = ""


class ContinuityRunRead(BaseModel):
    id: int
    scope_type: str
    scope_id: int | None = None
    categories: list[str] = Field(default_factory=list)
    rules_executed: int
    entities_examined: int
    issues_found: int
    severity_breakdown: dict[str, int] = Field(default_factory=dict)
    errors_note: str
    created_at: datetime


class PlotThreadCreate(BaseModel):
    universe_id: int | None = None
    name: str = Field(..., min_length=1, max_length=220)
    description: str = ""
    category: str = "Mystery"
    importance: str = "Secondary"
    status: str = "Planned"
    first_introduction: str = ""
    expected_payoff: str = ""
    actual_resolution: str = ""
    notes: str = ""


class PlotThreadUpdate(BaseModel):
    universe_id: int | None = None
    name: str | None = None
    description: str | None = None
    category: str | None = None
    importance: str | None = None
    status: str | None = None
    first_introduction: str | None = None
    expected_payoff: str | None = None
    actual_resolution: str | None = None
    notes: str | None = None


class PlotThreadLinkCreate(BaseModel):
    entity_type: str
    entity_id: int
    role_note: str = ""


class PlotThreadRead(PlotThreadCreate):
    id: int
    universe_name: str | None = None
    links: list[dict[str, Any]] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
