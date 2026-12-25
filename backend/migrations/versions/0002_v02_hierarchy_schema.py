"""Upgrade V0.1 schema to V0.2 hierarchy (series, extended projects, parts).

Non-destructive migration: preserves all existing universes, projects, and settings.

Revision ID: 0002_v02_hierarchy_schema
Revises: 0001_initial_schema
Create Date: 2026-12-25 17:10:00
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_v02_hierarchy_schema"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add last_accessed_at to universes
    with op.batch_alter_table("universes", schema=None) as batch_op:
        batch_op.add_column(sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_index("ix_universes_last_accessed_at", ["last_accessed_at"], unique=False)

    # 2. Create series table
    op.create_table(
        "series",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("universe_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("cover_image_path", sa.String(length=500), nullable=True),
        sa.Column("series_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="Planning"),
        sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('Planning', 'In Progress', 'On Hold', 'Completed')",
            name="ck_series_status",
        ),
        sa.ForeignKeyConstraint(["universe_id"], ["universes.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("series", schema=None) as batch_op:
        batch_op.create_index("ix_series_universe_id", ["universe_id"], unique=False)
        batch_op.create_index("ix_series_name", ["name"], unique=False)
        batch_op.create_index("ix_series_updated_at", ["updated_at"], unique=False)
        batch_op.create_index("ix_series_last_accessed_at", ["last_accessed_at"], unique=False)

    # 3. Extend projects table non-destructively (SQLite batch recreate preserves all rows)
    with op.batch_alter_table("projects", schema=None) as batch_op:
        batch_op.drop_constraint("ck_projects_project_type", type_="check")
        batch_op.add_column(sa.Column("series_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("book_number", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column("status", sa.String(length=40), nullable=False, server_default="Planning")
        )
        batch_op.add_column(sa.Column("cover_image_path", sa.String(length=500), nullable=True))
        batch_op.add_column(sa.Column("genre", sa.String(length=100), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("tags", sa.Text(), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("start_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("target_completion_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("last_accessed_at", sa.DateTime(timezone=True), nullable=True))
        batch_op.create_foreign_key(
            "fk_projects_series_id_series",
            "series",
            ["series_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_check_constraint(
            "ck_projects_project_type",
            "project_type IN ('Novel', 'Book', 'Series', 'Short Story', 'Worldbuilding', 'Other')",
        )
        batch_op.create_check_constraint(
            "ck_projects_status",
            "status IN ('Planning', 'Outlining', 'Writing', 'Editing', 'Completed', 'On Hold')",
        )
        batch_op.create_index("ix_projects_series_id", ["series_id"], unique=False)
        batch_op.create_index("ix_projects_last_accessed_at", ["last_accessed_at"], unique=False)

    # 4. Create parts table
    op.create_table(
        "parts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("part_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("status", sa.String(length=40), nullable=False, server_default="Planning"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('Planning', 'Outlining', 'Writing', 'Completed', 'On Hold')",
            name="ck_parts_status",
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("parts", schema=None) as batch_op:
        batch_op.create_index("ix_parts_project_id", ["project_id"], unique=False)
        batch_op.create_index("ix_parts_title", ["title"], unique=False)
        batch_op.create_index("ix_parts_updated_at", ["updated_at"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("parts", schema=None) as batch_op:
        batch_op.drop_index("ix_parts_updated_at")
        batch_op.drop_index("ix_parts_title")
        batch_op.drop_index("ix_parts_project_id")
    op.drop_table("parts")

    with op.batch_alter_table("projects", schema=None) as batch_op:
        batch_op.drop_index("ix_projects_last_accessed_at")
        batch_op.drop_index("ix_projects_series_id")
        batch_op.drop_constraint("ck_projects_status", type_="check")
        batch_op.drop_constraint("ck_projects_project_type", type_="check")
        batch_op.drop_constraint("fk_projects_series_id_series", type_="foreignkey")
        batch_op.drop_column("last_accessed_at")
        batch_op.drop_column("target_completion_date")
        batch_op.drop_column("start_date")
        batch_op.drop_column("tags")
        batch_op.drop_column("genre")
        batch_op.drop_column("cover_image_path")
        batch_op.drop_column("status")
        batch_op.drop_column("book_number")
        batch_op.drop_column("series_id")
        batch_op.create_check_constraint(
            "ck_projects_project_type",
            "project_type IN ('Novel', 'Series', 'Short Story', 'Worldbuilding')",
        )

    with op.batch_alter_table("series", schema=None) as batch_op:
        batch_op.drop_index("ix_series_last_accessed_at")
        batch_op.drop_index("ix_series_updated_at")
        batch_op.drop_index("ix_series_name")
        batch_op.drop_index("ix_series_universe_id")
    op.drop_table("series")

    with op.batch_alter_table("universes", schema=None) as batch_op:
        batch_op.drop_index("ix_universes_last_accessed_at")
        batch_op.drop_column("last_accessed_at")
