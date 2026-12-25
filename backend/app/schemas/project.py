"""Pydantic schemas for Project (Book / Standalone Project) endpoints."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ProjectType = Literal["Novel", "Book", "Series", "Short Story", "Worldbuilding", "Other"]
ProjectStatus = Literal["Planning", "Outlining", "Writing", "Editing", "Completed", "On Hold"]


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    universe_id: int | None = None
    series_id: int | None = None
    book_number: int | None = Field(default=None, ge=1)
    project_type: ProjectType = "Novel"
    status: ProjectStatus = "Planning"
    genre: str = Field(default="", max_length=100)
    tags: str = Field(default="", max_length=500)
    start_date: date | None = None
    target_completion_date: date | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title cannot be empty.")
        return cleaned

    @field_validator("description", "genre", "tags")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class ProjectUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    universe_id: int | None = None
    unassign_universe: bool = False
    series_id: int | None = None
    detach_series: bool = False
    book_number: int | None = Field(default=None, ge=1)
    project_type: ProjectType | None = None
    status: ProjectStatus | None = None
    genre: str | None = Field(default=None, max_length=100)
    tags: str | None = Field(default=None, max_length=500)
    start_date: date | None = None
    clear_start_date: bool = False
    target_completion_date: date | None = None
    clear_target_completion_date: bool = False

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Project title cannot be empty.")
        return cleaned

    @field_validator("description", "genre", "tags")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return None if value is None else value.strip()


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    universe_id: int | None = None
    universe_name: str | None = None
    series_id: int | None = None
    series_name: str | None = None
    book_number: int | None = None
    title: str
    description: str
    project_type: str
    status: str = "Planning"
    cover_image_path: str | None = None
    genre: str = ""
    tags: str = ""
    start_date: date | None = None
    target_completion_date: date | None = None
    part_count: int = 0
    is_series_book: bool = False
    last_accessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
