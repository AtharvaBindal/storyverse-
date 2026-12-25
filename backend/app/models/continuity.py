"""SQLAlchemy ORM models for Storyverse V0.9: Search & Continuity Engine.

Every continuity finding persists full evidence traceability and status history
so dismissed or intentional mysteries are never lost from the audit trail.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.utils.time_utils import utc_now


class ContinuityRun(Base):
    __tablename__ = "continuity_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope_type: Mapped[str] = mapped_column(String(40), nullable=False, default="all")
    scope_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    categories_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    rules_executed: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    entities_examined: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    issues_found: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    severity_breakdown_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    errors_note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)


class ContinuityIssue(Base):
    __tablename__ = "continuity_issues"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("continuity_runs.id", ondelete="SET NULL"), nullable=True, index=True
    )
    fingerprint: Mapped[str] = mapped_column(String(240), nullable=False, unique=True, index=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    rule_code: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(260), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    severity: Mapped[str] = mapped_column(String(30), nullable=False, default="Medium", index=True)
    confidence: Mapped[str] = mapped_column(String(60), nullable=False, default="Possible conflict")
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="New", index=True)
    conflicting_values: Mapped[str] = mapped_column(Text, nullable=False, default="")
    suggested_steps: Mapped[str] = mapped_column(Text, nullable=False, default="")
    investigation_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    intentional_explanation: Mapped[str] = mapped_column(Text, nullable=False, default="")
    affected_entities_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )


class IssueEvidence(Base):
    __tablename__ = "issue_evidence"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("continuity_issues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    entity_label: Mapped[str] = mapped_column(String(240), nullable=False)
    evidence_role: Mapped[str] = mapped_column(String(100), nullable=False, default="Source Record")
    excerpt: Mapped[str] = mapped_column(Text, nullable=False, default="")
    canon_status: Mapped[str] = mapped_column(String(60), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class IssueStatusHistory(Base):
    __tablename__ = "issue_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("continuity_issues.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status_before: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    status_after: Mapped[str] = mapped_column(String(40), nullable=False)
    note: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class PlotThread(Base):
    __tablename__ = "plot_threads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    universe_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("universes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(60), nullable=False, default="Mystery", index=True)
    importance: Mapped[str] = mapped_column(String(40), nullable=False, default="Secondary")
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="Planned", index=True)
    first_introduction: Mapped[str] = mapped_column(String(220), nullable=False, default="")
    expected_payoff: Mapped[str] = mapped_column(Text, nullable=False, default="")
    actual_resolution: Mapped[str] = mapped_column(Text, nullable=False, default="")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now, index=True
    )


class PlotThreadLink(Base):
    __tablename__ = "plot_thread_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    thread_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("plot_threads.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    role_note: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class EntityMergeLog(Base):
    __tablename__ = "entity_merge_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    kept_entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    merged_entity_id: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
