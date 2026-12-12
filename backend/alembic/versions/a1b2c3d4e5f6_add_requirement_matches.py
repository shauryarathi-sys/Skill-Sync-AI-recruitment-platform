"""add requirement_matches to applications

Revision ID: a1b2c3d4e5f6
Revises: 9571951d059a
Create Date: 2026-12-12
"""
from alembic import op
import sqlalchemy as sa

revision = "a1b2c3d4e5f6"
down_revision = "9571951d059a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "applications",
        sa.Column("requirement_matches", sa.JSON(), nullable=False, server_default="[]"),
    )


def downgrade() -> None:
    op.drop_column("applications", "requirement_matches")
