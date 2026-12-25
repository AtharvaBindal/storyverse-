"""Pydantic schemas for Part endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PartStatus = Literal["Planning", "Outlining", "Writing", "Completed", "On Hold"]


class PartCreate(BaseModel):
    project_id: int
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    part_number: int | None = Field(default=None, ge=1)
    status: PartStatus = "Planning"

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Part title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str) -> str:
        return value.strip()


class PartUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    part_number: int | None = Field(default=None, ge=1)
    status: PartStatus | None = None

    @field_validator("title")
    @classmethod
    def strip_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Part title cannot be empty.")
        return cleaned

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str | None) -> str | None:
        return None if value is None else value.strip()


class PartRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    project_title: str | None = None
    series_id: int | None = None
    series_name: str | None = None
    universe_id: int | None = None
    universe_name: str | None = None
    title: str
    description: str
    part_number: int
    status: str
    created_at: datetime
    updated_at: datetime


class PartReorderRequest(BaseModel):
    part_ids: list[int] = Field(..., min_length=1)
