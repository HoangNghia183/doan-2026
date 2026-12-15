"""remove user availability and max conversations

Revision ID: r1s2t3u4v5w6
Revises: p5q6r7s8t9u0
Create Date: 2026-04-25
"""

from alembic import op
import sqlalchemy as sa


revision = "r1s2t3u4v5w6"
down_revision = "p5q6r7s8t9u0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("users", "is_available")
    op.drop_column("users", "max_conversations")


def downgrade() -> None:
    op.add_column("users", sa.Column("max_conversations", sa.Integer(), nullable=False, server_default="5"))
    op.add_column("users", sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.alter_column("users", "max_conversations", server_default=None)
    op.alter_column("users", "is_available", server_default=None)

