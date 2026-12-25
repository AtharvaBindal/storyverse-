"""ApplicationSettings ORM model.

Stores single-row user preferences (such as the active UI theme) locally in
SQLite so preferences persist cleanly across restarts and backups.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.config import DEFAULT_THEME
from app.database import Base
from app.utils.time_utils import utc_now


class ApplicationSettings(Base):
    __tablename__ = "application_settings"
    __table_args__ = (
        CheckConstraint(
            "theme IN ('cosmic', 'nebula', 'eclipse')",
            name="ck_application_settings_theme",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    theme: Mapped[str] = mapped_column(String(40), nullable=False, default=DEFAULT_THEME)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
