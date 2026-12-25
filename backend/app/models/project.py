"""Project ORM model (supports Standalone Projects and Series Books).

A Project may belong to a Universe (`universe_id`, nullable for safe deletion)
and optionally to a Series (`series_id`, nullable for standalone projects).
Projects can contain zero or more ordered Parts.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time_utils import utc_now

if TYPE_CHECKING:
    from app.models.part import Part
    from app.models.series import Series
    from app.models.universe import Universe


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint(
            "project_type IN ('Novel', 'Book', 'Series', 'Short Story', 'Worldbuilding', 'Other')",
            name="ck_projects_project_type",
        ),
        CheckConstraint(
            "status IN ('Planning', 'Outlining', 'Writing', 'Editing', 'Completed', 'On Hold')",
            name="ck_projects_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("universes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    series_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("series.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    book_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    project_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Novel")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Planning")
    cover_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    genre: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    start_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_completion_date: Mapped[date | None] = mapped_column(Date, nullable=True)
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

    universe: Mapped["Universe | None"] = relationship("Universe", back_populates="projects")
    series: Mapped["Series | None"] = relationship("Series", back_populates="books")
    parts: Mapped[list["Part"]] = relationship(
        "Part",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="Part.part_number.asc(), Part.id.asc()",
    )
