"""Series ORM model.

A Series belongs to a Universe and groups zero or more ordered Books (Projects).
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time_utils import utc_now

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.universe import Universe


class Series(Base):
    __tablename__ = "series"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Planning', 'In Progress', 'On Hold', 'Completed')",
            name="ck_series_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("universes.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    cover_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    series_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Planning")
    last_accessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
        index=True,
    )

    universe: Mapped["Universe"] = relationship("Universe", back_populates="series")
    books: Mapped[list["Project"]] = relationship(
        "Project",
        back_populates="series",
        passive_deletes=True,
    )
