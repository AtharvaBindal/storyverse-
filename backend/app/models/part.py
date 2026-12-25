"""Part ORM model.

A Part represents a high-level structural division inside a Book or Standalone
Project (e.g., Part 1, Part 2). Chapter and scene management arrive in a later version.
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


class Part(Base):
    __tablename__ = "parts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('Planning', 'Outlining', 'Writing', 'Completed', 'On Hold')",
            name="ck_parts_status",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    part_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Planning")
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

    project: Mapped["Project"] = relationship("Project", back_populates="parts")
