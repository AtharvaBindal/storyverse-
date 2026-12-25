"""SQLAlchemy ORM models for Storyverse V0.6: Relationships & Bloodlines.

Normalized relational tables keeping biological, adoptive, social, romantic,
political, and custom connections distinct, preserving relationship and
bloodline history (including extinct/resurrected/transcended lineages), and
explicitly separating inherited trait definitions from character expressions.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time_utils import utc_now


class RelationshipType(Base):
    __tablename__ = "relationship_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    reverse_name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="Custom", index=True)
    is_bidirectional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_ancestry: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_custom: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CharacterRelationship(Base):
    __tablename__ = "character_relationships"
    __table_args__ = (
        UniqueConstraint(
            "source_character_id", "target_character_id", "relationship_type",
            name="uq_char_rel_pair_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relationship_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    reverse_label: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="Social", index=True)
    is_mutual: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_ancestry: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    lineage_kind: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="Active", index=True)
    importance: Mapped[str] = mapped_column(String(40), nullable=False, default="Secondary")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    start_ref: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    end_ref: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    faction_lore_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="SET NULL"), nullable=True
    )
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )

    history: Mapped[list["RelationshipHistory"]] = relationship(
        "RelationshipHistory",
        back_populates="rel",
        cascade="all, delete-orphan",
        order_by="RelationshipHistory.created_at.desc()",
    )


class RelationshipHistory(Base):
    __tablename__ = "relationship_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    relationship_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("character_relationships.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    state_before: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    state_after: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    timeline_reference: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    rel: Mapped["CharacterRelationship"] = relationship("CharacterRelationship", back_populates="history")


class Bloodline(Base):
    __tablename__ = "bloodlines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    alt_names: Mapped[str] = mapped_column(String(400), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    origin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    founding_ancestor_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="SET NULL"), nullable=True
    )
    primary_location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    civilization_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("civilizations.id", ondelete="SET NULL"), nullable=True
    )
    species_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("species.id", ondelete="SET NULL"), nullable=True
    )
    historical_background: Mapped[str] = mapped_column(Text, nullable=False, default="")
    special_characteristics: Mapped[str] = mapped_column(Text, nullable=False, default="")
    political_significance: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(60), nullable=False, default="Active", index=True)
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    tags: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )


class BloodlineBranch(Base):
    __tablename__ = "bloodline_branches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bloodline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bloodlines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    parent_branch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("bloodline_branches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    founding_character_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="SET NULL"), nullable=True
    )
    primary_location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    origin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    historical_background: Mapped[str] = mapped_column(Text, nullable=False, default="")
    distinguishing_traits: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(60), nullable=False, default="Active", index=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class BloodlineMembership(Base):
    __tablename__ = "bloodline_memberships"
    __table_args__ = (
        UniqueConstraint("bloodline_id", "character_id", "branch_id", name="uq_bloodline_member_branch"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bloodline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bloodlines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    branch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("bloodline_branches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    lineage_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Biological")
    generation_label: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    is_confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class InheritedTrait(Base):
    __tablename__ = "inherited_traits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Physical", index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    origin: Mapped[str] = mapped_column(Text, nullable=False, default="")
    inheritance_conditions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    known_exceptions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    linked_lore_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("lore_entries.id", ondelete="SET NULL"), nullable=True
    )
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="Confirmed Canon")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class BloodlineTrait(Base):
    __tablename__ = "bloodline_traits"
    __table_args__ = (
        UniqueConstraint("bloodline_id", "branch_id", "trait_id", name="uq_bloodline_trait_link"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bloodline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bloodlines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    branch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("bloodline_branches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    trait_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("inherited_traits.id", ondelete="CASCADE"), nullable=False, index=True
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class CharacterTraitExpression(Base):
    __tablename__ = "character_trait_expressions"
    __table_args__ = (
        UniqueConstraint("character_id", "trait_id", name="uq_char_trait_expr"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    trait_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("inherited_traits.id", ondelete="CASCADE"), nullable=False, index=True
    )
    bloodline_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("bloodlines.id", ondelete="SET NULL"), nullable=True
    )
    expression_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Expressed")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )


class BloodlineHistoricalEvent(Base):
    __tablename__ = "bloodline_historical_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    bloodline_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("bloodlines.id", ondelete="CASCADE"), nullable=False, index=True
    )
    branch_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("bloodline_branches.id", ondelete="SET NULL"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(60), nullable=False, default="Other", index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    location_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("locations.id", ondelete="SET NULL"), nullable=True
    )
    timeline_reference: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    status_before: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    status_after: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    relevant_character_ids_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    lore_refs_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
