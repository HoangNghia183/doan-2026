"""add user profile columns

Revision ID: z2a3b4c5d6e7
Revises: a1ece036f637
Create Date: 2026-11-14

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "z2a3b4c5d6e7"
down_revision: Union[str, None] = "a1ece036f637"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("phone", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("address", sa.Text(), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("facebook_url", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "users",
        sa.Column("avatar_url", sa.String(length=1000), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "avatar_url")
    op.drop_column("users", "facebook_url")
    op.drop_column("users", "address")
    op.drop_column("users", "phone")
