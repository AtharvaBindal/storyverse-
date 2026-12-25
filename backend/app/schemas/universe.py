"""Pydantic schemas for Universe endpoints and hierarchy tree."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UniverseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=160)
    description: str = Field(default="", max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Universe name cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str) -> str:
        return value.strip()


class UniverseUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Universe name cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str | None) -> str | None:
        return None if value is None else value.strip()


class UniverseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    cover_image_path: str | None = None
    project_count: int = 0
    series_count: int = 0
    book_count: int = 0
    standalone_count: int = 0
    part_count: int = 0
    last_accessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class UniverseDeleteRequest(BaseModel):
    """Explicit safe-deletion options when removing a universe."""

    mode: Literal["unassign", "reassign", "delete_projects"] = "unassign"
    target_universe_id: int | None = None
    confirm: bool = False


class UniverseDeleteResponse(BaseModel):
    deleted_universe_id: int
    deleted_universe_name: str
    mode: str
    affected_projects: int
    affected_series: int = 0
    target_universe_id: int | None = None
    message: str


class TreePartNode(BaseModel):
    id: int
    title: str
    part_number: int
    status: str
    description: str


class TreeProjectNode(BaseModel):
    id: int
    title: str
    project_type: str
    status: str
    book_number: int | None = None
    part_count: int = 0
    parts: list[TreePartNode] = Field(default_factory=list)


class TreeSeriesNode(BaseModel):
    id: int
    name: str
    series_order: int
    status: str
    book_count: int = 0
    books: list[TreeProjectNode] = Field(default_factory=list)


class UniverseTreeResponse(BaseModel):
    universe: UniverseRead
    series: list[TreeSeriesNode] = Field(default_factory=list)
    standalone_projects: list[TreeProjectNode] = Field(default_factory=list)
