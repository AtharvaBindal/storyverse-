"""Add Storyverse V1.0 Master AI Integration tables.

Non-destructive migration: creates 9 normalized AI infrastructure tables;
all V0.1–V0.9 tables and records remain untouched.

Revision ID: 0010_v10_master_ai_integration
Revises: 0009_v09_search_continuity_engine
Create Date: 2026-12-25 18:16:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0010_v10_master_ai_integration"
down_revision: Union[str, None] = "0009_v09_search_continuity_engine"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_provider_configs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("provider_type", sa.String(length=40), nullable=False, server_default="ollama"),
        sa.Column("base_url", sa.String(length=300), nullable=False, server_default="http://127.0.0.1:11434"),
        sa.Column("api_key_note", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("selected_model", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("context_window_tokens", sa.Integer(), nullable=False, server_default="4096"),
        sa.Column("max_output_tokens", sa.Integer(), nullable=False, server_default="1024"),
        sa.Column("temperature", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("stream_enabled", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("external_consent_given", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "character_ai_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("character_id", sa.Integer(), nullable=False),
        sa.Column("behavior_mode", sa.String(length=80), nullable=False, server_default="Normal Dialogue"),
        sa.Column("label", sa.String(length=160), nullable=False, server_default="Default"),
        sa.Column("compiled_instruction", sa.Text(), nullable=False, server_default=""),
        sa.Column("voice_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_restrictions", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_author_edited", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["character_id"], ["characters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("character_ai_profiles") as b:
        b.create_index("ix_character_ai_profiles_character_id", ["character_id"])

    op.create_table(
        "ai_sessions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("mode", sa.String(length=60), nullable=False, server_default="master_ai"),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("project_id", sa.Integer(), nullable=True),
        sa.Column("chapter_id", sa.Integer(), nullable=True),
        sa.Column("scene_id", sa.Integer(), nullable=True),
        sa.Column("is_non_canon", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["scene_id"], ["scenes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("ai_sessions") as b:
        b.create_index("ix_ai_sessions_universe_id", ["universe_id"])
        b.create_index("ix_ai_sessions_updated_at", ["updated_at"])

    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False, server_default="user"),
        sa.Column("provider_used", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("model_used", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("content", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_canon", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("estimated_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["ai_sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("ai_messages") as b:
        b.create_index("ix_ai_messages_session_id", ["session_id"])

    op.create_table(
        "ai_context_packages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("task_label", sa.String(length=240), nullable=False),
        sa.Column("mode", sa.String(length=60), nullable=False, server_default="scene_generation"),
        sa.Column("context_limit_tokens", sa.Integer(), nullable=False, server_default="4096"),
        sa.Column("estimated_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_token_estimate_approx", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("over_budget", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("package_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("missing_info_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "ai_context_sources",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("package_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("entity_label", sa.String(length=240), nullable=False),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("approx_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("priority", sa.Integer(), nullable=False, server_default="5"),
        sa.ForeignKeyConstraint(["package_id"], ["ai_context_packages.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("ai_context_sources") as b:
        b.create_index("ix_ai_context_sources_package_id", ["package_id"])

    op.create_table(
        "ai_proposals",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("session_id", sa.Integer(), nullable=True),
        sa.Column("proposal_type", sa.String(length=60), nullable=False, server_default="save_draft"),
        sa.Column("target_entity_type", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("target_entity_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("proposed_content", sa.Text(), nullable=False, server_default=""),
        sa.Column("proposed_metadata_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("is_non_canon", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending"),
        sa.Column("continuity_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["ai_sessions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("ai_proposals") as b:
        b.create_index("ix_ai_proposals_status", ["status"])

    op.create_table(
        "ai_approval_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("proposal_id", sa.Integer(), nullable=False),
        sa.Column("decision", sa.String(length=30), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("applied_entity_type", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("applied_entity_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["proposal_id"], ["ai_proposals.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("ai_approval_history") as b:
        b.create_index("ix_ai_approval_history_proposal_id", ["proposal_id"])

    op.create_table(
        "ai_retrieval_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("endpoint", sa.String(length=160), nullable=False),
        sa.Column("summary", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("approx_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    for tbl in (
        "ai_retrieval_logs",
        "ai_approval_history",
        "ai_proposals",
        "ai_context_sources",
        "ai_context_packages",
        "ai_messages",
        "ai_sessions",
        "character_ai_profiles",
        "ai_provider_configs",
    ):
        op.drop_table(tbl)
