"""Pydantic schemas for unified cross-hierarchy search."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

EntityKind = Literal["universe", "series", "book", "project", "part"]


class SearchResultItem(BaseModel):
    entity_type: EntityKind
    display_type: str
    id: int
    title: str
    description: str = ""
    status: str | None = None
    project_type: str | None = None
    universe_id: int | None = None
    universe_name: str | None = None
    series_id: int | None = None
    series_name: str | None = None
    project_id: int | None = None
    project_title: str | None = None
    number_label: str | None = None
    updated_at: datetime


class SearchResponse(BaseModel):
    query: str
    total: int
    items: list[SearchResultItem]
