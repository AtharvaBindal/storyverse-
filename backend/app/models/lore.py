"""Lore Database & Canon Management ORM models (V0.5)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time_utils import utc_now

if TYPE_CHECKING:
    from app.models.universe import Universe


class LoreCategory(Base):
    __tablename__ = "lore_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # JSON list of {"key": "...", "label": "...", "type": "text|textarea"}
    field_definitions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class LoreEntry(Base):
    __tablename__ = "lore_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[str] = mapped_column(String(120), nullable=False, default="Power System", index=True)
    is_custom_category: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    short_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    origin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    history: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Defaults to Unconfirmed — never auto-promoted to Confirmed Canon!
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Unconfirmed", index=True)
    canon_change_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    references_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Structured category-specific attributes (validated JSON dict)
    details_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    # Dedicated scope metadata for Universal Law rules
    rule_scope: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    rule_exceptions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    rule_conflicts_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    version_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )

    universe: Mapped["Universe | None"] = relationship("Universe")
    relationships_out: Mapped[list["LoreRelationship"]] = relationship(
        "LoreRelationship", foreign_keys="LoreRelationship.source_lore_id", cascade="all, delete-orphan"
    )
    relationships_in: Mapped[list["LoreRelationship"]] = relationship(
        "LoreRelationship", foreign_keys="LoreRelationship.target_lore_id", cascade="all, delete-orphan"
    )
    references: Mapped[list["LoreReference"]] = relationship(
        "LoreReference", back_populates="lore_entry", cascade="all, delete-orphan"
    )
    versions: Mapped[list["LoreVersion"]] = relationship(
        "LoreVersion", back_populates="lore_entry", cascade="all, delete-orphan"
    )
    associations: Mapped[list["LoreEntityAssociation"]] = relationship(
        "LoreEntityAssociation", back_populates="lore_entry", cascade="all, delete-orphan"
    )
    artifact_history: Mapped[list["ArtifactHistoryEvent"]] = relationship(
        "ArtifactHistoryEvent", back_populates="lore_entry", cascade="all, delete-orphan"
    )


class LoreRelationship(Base):
    __tablename__ = "lore_relationships"
    __table_args__ = (
        UniqueConstraint("source_lore_id", "target_lore_id", "relation_type", name="uq_lore_rel"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_lore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_lore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relation_type: Mapped[str] = mapped_column(String(100), nullable=False, default="Related To")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class LoreReference(Base):
    __tablename__ = "lore_references"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Manual")
    source_record_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reference_label: Mapped[str] = mapped_column(String(240), nullable=False)
    excerpt_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Unconfirmed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    lore_entry: Mapped["LoreEntry"] = relationship("LoreEntry", back_populates="references")


class LoreVersion(Base):
    __tablename__ = "lore_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False)
    change_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    lore_entry: Mapped["LoreEntry"] = relationship("LoreEntry", back_populates="versions")


class LoreEntityAssociation(Base):
    __tablename__ = "lore_entity_associations"
    __table_args__ = (
        UniqueConstraint("lore_id", "entity_type", "entity_id", name="uq_lore_entity_assoc"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    role_note: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    lore_entry: Mapped["LoreEntry"] = relationship("LoreEntry", back_populates="associations")


class ArtifactHistoryEvent(Base):
    __tablename__ = "artifact_history_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lore_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    owner_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    location_label: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    era_reference: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    lore_entry: Mapped["LoreEntry"] = relationship("LoreEntry", back_populates="artifact_history")
