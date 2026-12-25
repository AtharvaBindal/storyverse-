"""Add Storyverse V0.9 Search & Continuity Engine tables and global FTS5 index.

Non-destructive migration: creates 7 normalized tables + global_search_fts virtual
table; all V0.1–V0.8 tables and records remain untouched.

Revision ID: 0009_v09_search_continuity_engine
Revises: 0008_v08_story_chapter_manager
Create Date: 2026-12-25 18:10:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0009_v09_search_continuity_engine"
down_revision: Union[str, None] = "0008_v08_story_chapter_manager"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "continuity_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("scope_type", sa.String(length=40), nullable=False, server_default="all"),
        sa.Column("scope_id", sa.Integer(), nullable=True),
        sa.Column("categories_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("rules_executed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("entities_examined", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("issues_found", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("severity_breakdown_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("errors_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("continuity_runs") as b:
        b.create_index("ix_continuity_runs_created_at", ["created_at"])

    op.create_table(
        "continuity_issues",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("run_id", sa.Integer(), nullable=True),
        sa.Column("fingerprint", sa.String(length=240), nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("rule_code", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=260), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False, server_default=""),
        sa.Column("severity", sa.String(length=30), nullable=False, server_default="Medium"),
        sa.Column("confidence", sa.String(length=60), nullable=False, server_default="Possible conflict"),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="New"),
        sa.Column("conflicting_values", sa.Text(), nullable=False, server_default=""),
        sa.Column("suggested_steps", sa.Text(), nullable=False, server_default=""),
        sa.Column("investigation_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("intentional_explanation", sa.Text(), nullable=False, server_default=""),
        sa.Column("affected_entities_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["continuity_runs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fingerprint"),
    )
    with op.batch_alter_table("continuity_issues") as b:
        b.create_index("ix_continuity_issues_run_id", ["run_id"])
        b.create_index("ix_continuity_issues_fingerprint", ["fingerprint"])
        b.create_index("ix_continuity_issues_universe_id", ["universe_id"])
        b.create_index("ix_continuity_issues_category", ["category"])
        b.create_index("ix_continuity_issues_rule_code", ["rule_code"])
        b.create_index("ix_continuity_issues_severity", ["severity"])
        b.create_index("ix_continuity_issues_status", ["status"])
        b.create_index("ix_continuity_issues_updated_at", ["updated_at"])

    op.create_table(
        "issue_evidence",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("issue_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("entity_label", sa.String(length=240), nullable=False),
        sa.Column("evidence_role", sa.String(length=100), nullable=False, server_default="Source Record"),
        sa.Column("excerpt", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["issue_id"], ["continuity_issues.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("issue_evidence") as b:
        b.create_index("ix_issue_evidence_issue_id", ["issue_id"])

    op.create_table(
        "issue_status_history",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("issue_id", sa.Integer(), nullable=False),
        sa.Column("status_before", sa.String(length=40), nullable=False, server_default=""),
        sa.Column("status_after", sa.String(length=40), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["issue_id"], ["continuity_issues.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("issue_status_history") as b:
        b.create_index("ix_issue_status_history_issue_id", ["issue_id"])

    op.create_table(
        "plot_threads",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("category", sa.String(length=60), nullable=False, server_default="Mystery"),
        sa.Column("importance", sa.String(length=40), nullable=False, server_default="Secondary"),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="Planned"),
        sa.Column("first_introduction", sa.String(length=220), nullable=False, server_default=""),
        sa.Column("expected_payoff", sa.Text(), nullable=False, server_default=""),
        sa.Column("actual_resolution", sa.Text(), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("plot_threads") as b:
        b.create_index("ix_plot_threads_universe_id", ["universe_id"])
        b.create_index("ix_plot_threads_name", ["name"])
        b.create_index("ix_plot_threads_category", ["category"])
        b.create_index("ix_plot_threads_status", ["status"])
        b.create_index("ix_plot_threads_updated_at", ["updated_at"])

    op.create_table(
        "plot_thread_links",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("thread_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("role_note", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["thread_id"], ["plot_threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("plot_thread_links") as b:
        b.create_index("ix_plot_thread_links_thread_id", ["thread_id"])

    op.create_table(
        "entity_merge_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("kept_entity_id", sa.Integer(), nullable=False),
        sa.Column("merged_entity_id", sa.Integer(), nullable=False),
        sa.Column("snapshot_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )

    op.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS global_search_fts USING fts5(
            entity_type UNINDEXED,
            entity_id UNINDEXED,
            universe_id UNINDEXED,
            canon_status UNINDEXED,
            title,
            body,
            tags
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS global_search_fts")
    for tbl in (
        "entity_merge_logs",
        "plot_thread_links",
        "plot_threads",
        "issue_status_history",
        "issue_evidence",
        "continuity_issues",
        "continuity_runs",
    ):
        op.drop_table(tbl)
