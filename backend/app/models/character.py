"""Character Studio ORM models (V0.3).

Structured across modular tables so future Relationship Graphs, Timeline Engines,
and Master AI writers can retrieve individual sections cleanly without loading
entire character databases at once.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.utils.time_utils import utc_now

if TYPE_CHECKING:
    from app.models.part import Part
    from app.models.project import Project
    from app.models.series import Series
    from app.models.universe import Universe


class Character(Base):
    __tablename__ = "characters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("universes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    last_name: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    species: Mapped[str] = mapped_column(String(120), nullable=False, default="", index=True)
    gender: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    age: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    date_of_birth: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    place_of_birth: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    original_location: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    current_location: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Supporting", index=True)
    original_status: Mapped[str] = mapped_column(String(80), nullable=False, default="Alive")
    status: Mapped[str] = mapped_column(String(80), nullable=False, default="Alive", index=True)
    importance: Mapped[str] = mapped_column(String(60), nullable=False, default="Secondary", index=True)
    canon_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    profile_image_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    short_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_mystery: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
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

    universe: Mapped["Universe | None"] = relationship("Universe")
    aliases: Mapped[list["CharacterAlias"]] = relationship(
        "CharacterAlias", back_populates="character", cascade="all, delete-orphan"
    )
    appearance: Mapped["CharacterAppearance | None"] = relationship(
        "CharacterAppearance", back_populates="character", uselist=False, cascade="all, delete-orphan"
    )
    personality: Mapped["CharacterPersonality | None"] = relationship(
        "CharacterPersonality", back_populates="character", uselist=False, cascade="all, delete-orphan"
    )
    psychology: Mapped["CharacterPsychology | None"] = relationship(
        "CharacterPsychology", back_populates="character", uselist=False, cascade="all, delete-orphan"
    )
    background: Mapped["CharacterBackground | None"] = relationship(
        "CharacterBackground", back_populates="character", uselist=False, cascade="all, delete-orphan"
    )
    abilities: Mapped[list["CharacterAbility"]] = relationship(
        "CharacterAbility", back_populates="character", cascade="all, delete-orphan"
    )
    skills: Mapped[list["CharacterSkill"]] = relationship(
        "CharacterSkill", back_populates="character", cascade="all, delete-orphan"
    )
    dialogue_profile: Mapped["CharacterDialogueProfile | None"] = relationship(
        "CharacterDialogueProfile", back_populates="character", uselist=False, cascade="all, delete-orphan"
    )
    dialogue_samples: Mapped[list["CharacterDialogueSample"]] = relationship(
        "CharacterDialogueSample", back_populates="character", cascade="all, delete-orphan"
    )
    goals: Mapped["CharacterGoal | None"] = relationship(
        "CharacterGoal", back_populates="character", uselist=False, cascade="all, delete-orphan"
    )
    developments: Mapped[list["CharacterDevelopment"]] = relationship(
        "CharacterDevelopment", back_populates="character", cascade="all, delete-orphan"
    )
    associations: Mapped[list["CharacterProjectAssociation"]] = relationship(
        "CharacterProjectAssociation", back_populates="character", cascade="all, delete-orphan"
    )


class CharacterAlias(Base):
    __tablename__ = "character_aliases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    alias_type: Mapped[str] = mapped_column(String(40), nullable=False, default="Alias")
    value: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_secret: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="aliases")


class CharacterAppearance(Base):
    __tablename__ = "character_appearance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    height: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    weight: Mapped[str] = mapped_column(String(80), nullable=False, default="")
    body_type: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    skin_tone: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    hair_colour: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    hair_style: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    eye_colour: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    facial_features: Mapped[str] = mapped_column(Text, nullable=False, default="")
    distinguishing_marks: Mapped[str] = mapped_column(Text, nullable=False, default="")
    scars: Mapped[str] = mapped_column(Text, nullable=False, default="")
    tattoos: Mapped[str] = mapped_column(Text, nullable=False, default="")
    clothing_style: Mapped[str] = mapped_column(Text, nullable=False, default="")
    accessories: Mapped[str] = mapped_column(Text, nullable=False, default="")
    general_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    custom_notes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="appearance")


class CharacterPersonality(Base):
    __tablename__ = "character_personality"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    primary_traits_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    secondary_traits_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    strengths_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    weaknesses_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    fears_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    desires_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    motivations_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    ambitions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    beliefs_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    values_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    moral_alignment: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    emotional_tendencies_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    temperament: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    habits_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    quirks_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    likes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    dislikes_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    insecurities_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    internal_conflicts_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    external_conflicts_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    detailed_description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="personality")


class CharacterPsychology(Base):
    __tablename__ = "character_psychology"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    decision_making_style: Mapped[str] = mapped_column(Text, nullable=False, default="")
    reaction_under_pressure: Mapped[str] = mapped_column(Text, nullable=False, default="")
    response_to_danger: Mapped[str] = mapped_column(Text, nullable=False, default="")
    response_to_betrayal: Mapped[str] = mapped_column(Text, nullable=False, default="")
    response_to_authority: Mapped[str] = mapped_column(Text, nullable=False, default="")
    attitude_towards_power: Mapped[str] = mapped_column(Text, nullable=False, default="")
    attitude_towards_death: Mapped[str] = mapped_column(Text, nullable=False, default="")
    attitude_towards_relationships: Mapped[str] = mapped_column(Text, nullable=False, default="")
    social_behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    conflict_resolution_style: Mapped[str] = mapped_column(Text, nullable=False, default="")
    emotional_expression: Mapped[str] = mapped_column(Text, nullable=False, default="")
    psychological_vulnerabilities: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="psychology")


class CharacterBackground(Base):
    __tablename__ = "character_background"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    childhood: Mapped[str] = mapped_column(Text, nullable=False, default="")
    family_background: Mapped[str] = mapped_column(Text, nullable=False, default="")
    education_training: Mapped[str] = mapped_column(Text, nullable=False, default="")
    childhood_events: Mapped[str] = mapped_column(Text, nullable=False, default="")
    past_experiences: Mapped[str] = mapped_column(Text, nullable=False, default="")
    major_achievements: Mapped[str] = mapped_column(Text, nullable=False, default="")
    major_failures: Mapped[str] = mapped_column(Text, nullable=False, default="")
    traumatic_experiences: Mapped[str] = mapped_column(Text, nullable=False, default="")
    previous_affiliations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    previous_occupations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    significant_historical_events: Mapped[str] = mapped_column(Text, nullable=False, default="")
    personal_history_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    biography: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="background")


class CharacterAbility(Base):
    __tablename__ = "character_abilities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    power_source: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    strengths: Mapped[str] = mapped_column(Text, nullable=False, default="")
    limitations: Mapped[str] = mapped_column(Text, nullable=False, default="")
    weaknesses: Mapped[str] = mapped_column(Text, nullable=False, default="")
    known_applications: Mapped[str] = mapped_column(Text, nullable=False, default="")
    restrictions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    current_mastery: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    acquisition_method: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    canon_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="abilities")


class CharacterSkill(Base):
    __tablename__ = "character_skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Custom")
    proficiency: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="skills")


class CharacterDialogueProfile(Base):
    __tablename__ = "character_dialogue_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    speaking_style: Mapped[str] = mapped_column(Text, nullable=False, default="")
    vocabulary_complexity: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    sentence_length: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    tone: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    accent_dialect: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    humour_style: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    common_expressions_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    speech_habits_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    frequent_phrases_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    avoided_phrases_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    argument_behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    emotional_conversation_behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    lying_behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    authority_speech_behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    friend_speech_behaviour: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="dialogue_profile")


class CharacterDialogueSample(Base):
    __tablename__ = "character_dialogue_samples"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    context_label: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    sample_text: Mapped[str] = mapped_column(Text, nullable=False)
    tone_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Reference material for future AI writing — NOT automatically treated as canon dialogue.
    is_reference_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="dialogue_samples")


class CharacterGoal(Base):
    __tablename__ = "character_goals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    primary_goal: Mapped[str] = mapped_column(Text, nullable=False, default="")
    secondary_goals_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    long_term_ambitions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    short_term_objectives: Mapped[str] = mapped_column(Text, nullable=False, default="")
    personal_mission: Mapped[str] = mapped_column(Text, nullable=False, default="")
    wants: Mapped[str] = mapped_column(Text, nullable=False, default="")
    needs: Mapped[str] = mapped_column(Text, nullable=False, default="")
    obstacles: Mapped[str] = mapped_column(Text, nullable=False, default="")
    willing_to_sacrifice: Mapped[str] = mapped_column(Text, nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="goals")


class CharacterDevelopment(Base):
    __tablename__ = "character_development"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entry_type: Mapped[str] = mapped_column(String(80), nullable=False, default="Milestone")
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    state_layer: Mapped[str] = mapped_column(String(40), nullable=False, default="Historical")
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True
    )
    series_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("series.id", ondelete="SET NULL"), nullable=True
    )
    project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    part_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("parts.id", ondelete="SET NULL"), nullable=True
    )
    timeline_reference: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(40), nullable=False, default="Confirmed")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="developments")
    universe: Mapped["Universe | None"] = relationship("Universe")
    series: Mapped["Series | None"] = relationship("Series")
    project: Mapped["Project | None"] = relationship("Project")
    part: Mapped["Part | None"] = relationship("Part")


class CharacterProjectAssociation(Base):
    __tablename__ = "character_project_associations"
    __table_args__ = (
        UniqueConstraint("character_id", "project_id", name="uq_char_project"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    series_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("series.id", ondelete="CASCADE"), nullable=True, index=True
    )
    project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    role_note: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    appearance_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now
    )

    character: Mapped["Character"] = relationship("Character", back_populates="associations")
    series: Mapped["Series | None"] = relationship("Series")
    project: Mapped["Project | None"] = relationship("Project")
