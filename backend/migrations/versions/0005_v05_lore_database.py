"""Add Storyverse V0.5 Lore Database, Canon Management, Version History, and FTS5.

Non-destructive migration: creates lore tables + FTS5 index only; all V0.1–V0.4
tables remain untouched.

Revision ID: 0005_v05_lore_database
Revises: 0004_v04_world_builder
Create Date: 2026-12-25 17:36:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0005_v05_lore_database"
down_revision: Union[str, None] = "0004_v04_world_builder"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "lore_categories",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_custom", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("field_definitions_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    with op.batch_alter_table("lore_categories", schema=None) as b:
        b.create_index("ix_lore_categories_name", ["name"], unique=False)

    op.create_table(
        "lore_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=120), nullable=False, server_default="Power System"),
        sa.Column("is_custom_category", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("short_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("origin", sa.Text(), nullable=False, server_default=""),
        sa.Column("history", sa.Text(), nullable=False, server_default=""),
        sa.Column("tags", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Unconfirmed"),
        sa.Column("canon_change_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("references_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("details_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("rule_scope", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("rule_exceptions", sa.Text(), nullable=False, server_default=""),
        sa.Column("rule_conflicts_note", sa.Text(), nullable=False, server_default=""),
        sa.Column("version_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("lore_entries", schema=None) as b:
        b.create_index("ix_lore_entries_universe_id", ["universe_id"], unique=False)
        b.create_index("ix_lore_entries_category", ["category"], unique=False)
        b.create_index("ix_lore_entries_name", ["name"], unique=False)
        b.create_index("ix_lore_entries_canon_status", ["canon_status"], unique=False)
        b.create_index("ix_lore_entries_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "lore_relationships",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("source_lore_id", sa.Integer(), nullable=False),
        sa.Column("target_lore_id", sa.Integer(), nullable=False),
        sa.Column("relation_type", sa.String(length=100), nullable=False, server_default="Related To"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["source_lore_id"], ["lore_entries.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_lore_id"], ["lore_entries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_lore_id", "target_lore_id", "relation_type", name="uq_lore_rel"),
    )
    with op.batch_alter_table("lore_relationships", schema=None) as b:
        b.create_index("ix_lore_relationships_source_lore_id", ["source_lore_id"], unique=False)
        b.create_index("ix_lore_relationships_target_lore_id", ["target_lore_id"], unique=False)

    op.create_table(
        "lore_references",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lore_id", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=60), nullable=False, server_default="Manual"),
        sa.Column("source_record_id", sa.Integer(), nullable=True),
        sa.Column("reference_label", sa.String(length=240), nullable=False),
        sa.Column("excerpt_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("canon_status", sa.String(length=60), nullable=False, server_default="Unconfirmed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lore_id"], ["lore_entries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("lore_references", schema=None) as b:
        b.create_index("ix_lore_references_lore_id", ["lore_id"], unique=False)

    op.create_table(
        "lore_versions",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lore_id", sa.Integer(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("snapshot_json", sa.Text(), nullable=False),
        sa.Column("change_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lore_id"], ["lore_entries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("lore_versions", schema=None) as b:
        b.create_index("ix_lore_versions_lore_id", ["lore_id"], unique=False)

    op.create_table(
        "lore_entity_associations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lore_id", sa.Integer(), nullable=False),
        sa.Column("entity_type", sa.String(length=60), nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("role_note", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lore_id"], ["lore_entries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("lore_id", "entity_type", "entity_id", name="uq_lore_entity_assoc"),
    )
    with op.batch_alter_table("lore_entity_associations", schema=None) as b:
        b.create_index("ix_lore_entity_associations_lore_id", ["lore_id"], unique=False)
        b.create_index("ix_lore_entity_associations_entity_type", ["entity_type"], unique=False)
        b.create_index("ix_lore_entity_associations_entity_id", ["entity_id"], unique=False)

    op.create_table(
        "artifact_history_events",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("lore_id", sa.Integer(), nullable=False),
        sa.Column("owner_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("location_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("era_reference", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["lore_id"], ["lore_entries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("artifact_history_events", schema=None) as b:
        b.create_index("ix_artifact_history_events_lore_id", ["lore_id"], unique=False)

    # Create SQLite FTS5 full-text search virtual table
    op.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS lore_fts USING fts5(
            lore_id UNINDEXED,
            name,
            category,
            short_summary,
            description,
            origin,
            history,
            tags,
            details_text,
            rule_scope
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS lore_fts")
    for tbl in (
        "artifact_history_events",
        "lore_entity_associations",
        "lore_versions",
        "lore_references",
        "lore_relationships",
        "lore_entries",
        "lore_categories",
    ):
        op.drop_table(tbl)
