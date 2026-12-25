"""SQLAlchemy ORM models for Storyverse V1.0: Master AI Integration Ready.

AI sessions, generated drafts, context packages, and proposals are ALWAYS
stored separately from confirmed Storyverse canon. Nothing becomes canon until
the author explicitly approves a proposal.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.utils.time_utils import utc_now


class AIProviderConfig(Base):
    __tablename__ = "ai_provider_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    provider_type: Mapped[str] = mapped_column(String(40), nullable=False, default="ollama")
    base_url: Mapped[str] = mapped_column(String(300), nullable=False, default="http://127.0.0.1:11434")
    api_key_note: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    selected_model: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    context_window_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=4096)
    max_output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=1024)
    temperature: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    stream_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    external_consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class CharacterAIProfile(Base):
    __tablename__ = "character_ai_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    character_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("characters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    behavior_mode: Mapped[str] = mapped_column(String(80), nullable=False, default="Normal Dialogue")
    label: Mapped[str] = mapped_column(String(160), nullable=False, default="Default")
    compiled_instruction: Mapped[str] = mapped_column(Text, nullable=False, default="")
    voice_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    canon_restrictions: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_author_edited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class AISession(Base):
    __tablename__ = "ai_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    mode: Mapped[str] = mapped_column(String(60), nullable=False, default="master_ai")
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    chapter_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    scene_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("scenes.id", ondelete="SET NULL"), nullable=True
    )
    is_non_canon: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True)


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ai_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="user")  # user | assistant | system
    provider_used: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    model_used: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    is_canon: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    estimated_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AIContextPackage(Base):
    __tablename__ = "ai_context_packages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    task_label: Mapped[str] = mapped_column(String(240), nullable=False)
    mode: Mapped[str] = mapped_column(String(60), nullable=False, default="scene_generation")
    context_limit_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=4096)
    estimated_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_token_estimate_approx: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    over_budget: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    package_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    missing_info_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AIContextSource(Base):
    __tablename__ = "ai_context_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    package_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ai_context_packages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    entity_label: Mapped[str] = mapped_column(String(240), nullable=False)
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    approx_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=5)


class AIProposal(Base):
    __tablename__ = "ai_proposals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("ai_sessions.id", ondelete="SET NULL"), nullable=True
    )
    proposal_type: Mapped[str] = mapped_column(String(60), nullable=False, default="save_draft")
    target_entity_type: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    target_entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    proposed_content: Mapped[str] = mapped_column(Text, nullable=False, default="")
    proposed_metadata_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    is_non_canon: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending", index=True)
    continuity_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class AIApprovalHistory(Base):
    __tablename__ = "ai_approval_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    proposal_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ai_proposals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(30), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    applied_entity_type: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    applied_entity_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AIRetrievalLog(Base):
    __tablename__ = "ai_retrieval_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    endpoint: Mapped[str] = mapped_column(String(160), nullable=False)
    summary: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    approx_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
