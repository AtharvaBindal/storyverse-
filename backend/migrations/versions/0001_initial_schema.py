"""Initial Storyverse V0.1 schema (universes, projects, application_settings).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-25 16:48:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "universes",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("cover_image_path", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("universes", schema=None) as batch_op:
        batch_op.create_index("ix_universes_name", ["name"], unique=False)
        batch_op.create_index("ix_universes_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "projects",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("project_type", sa.String(length=40), nullable=False, server_default="Novel"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "project_type IN ('Novel', 'Series', 'Short Story', 'Worldbuilding')",
            name="ck_projects_project_type",
        ),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("projects", schema=None) as batch_op:
        batch_op.create_index("ix_projects_title", ["title"], unique=False)
        batch_op.create_index("ix_projects_universe_id", ["universe_id"], unique=False)
        batch_op.create_index("ix_projects_updated_at", ["updated_at"], unique=False)

    op.create_table(
        "application_settings",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("theme", sa.String(length=40), nullable=False, server_default="cosmic"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "theme IN ('cosmic', 'nebula', 'eclipse')",
            name="ck_application_settings_theme",
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("application_settings")
    with op.batch_alter_table("projects", schema=None) as batch_op:
        batch_op.drop_index("ix_projects_updated_at")
        batch_op.drop_index("ix_projects_universe_id")
        batch_op.drop_index("ix_projects_title")
    op.drop_table("projects")
    with op.batch_alter_table("universes", schema=None) as batch_op:
        batch_op.drop_index("ix_universes_updated_at")
        batch_op.drop_index("ix_universes_name")
    op.drop_table("universes")
