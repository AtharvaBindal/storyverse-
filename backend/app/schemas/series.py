"""Pydantic schemas for Series endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

SeriesStatus = Literal["Planning", "In Progress", "On Hold", "Completed"]


class SeriesCreate(BaseModel):
    universe_id: int
    name: str = Field(..., min_length=1, max_length=160)
    description: str = Field(default="", max_length=5000)
    series_order: int | None = Field(default=None, ge=1)
    status: SeriesStatus = "Planning"

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Series name cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str) -> str:
        return value.strip()


class SeriesUpdate(BaseModel):
    universe_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=5000)
    series_order: int | None = Field(default=None, ge=1)
    status: SeriesStatus | None = None

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Series name cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str | None) -> str | None:
        return None if value is None else value.strip()


class SeriesRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    universe_id: int
    universe_name: str | None = None
    name: str
    description: str
    cover_image_path: str | None = None
    series_order: int
    status: str
    book_count: int = 0
    part_count: int = 0
    last_accessed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class SeriesBookReorderRequest(BaseModel):
    project_ids: list[int] = Field(..., min_length=1)


class SeriesAttachBookRequest(BaseModel):
    project_id: int
    book_number: int | None = Field(default=None, ge=1)


class SeriesDeleteRequest(BaseModel):
    mode: Literal["detach_books", "move_books", "delete_books"] = "detach_books"
    target_series_id: int | None = None
    confirm: bool = False


class SeriesDeleteResponse(BaseModel):
    deleted_series_id: int
    deleted_series_name: str
    mode: str
    affected_books: int
    target_series_id: int | None = None
    message: str
