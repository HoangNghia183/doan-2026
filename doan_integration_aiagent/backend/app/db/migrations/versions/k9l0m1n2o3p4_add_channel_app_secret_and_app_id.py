"""add channel_app_id and app_secret_encrypted to channel_connections

Revision ID: k9l0m1n2o3p4
Revises: j8k9l0m1n2o3
Create Date: 2026-04-04

- Meta App ID + App Secret (encrypted) for Facebook webhook X-Hub-Signature-256
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "k9l0m1n2o3p4"
down_revision: Union[str, None] = "j8k9l0m1n2o3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "channel_connections",
        sa.Column("channel_app_id", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "channel_connections",
        sa.Column("app_secret_encrypted", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("channel_connections", "app_secret_encrypted")
    op.drop_column("channel_connections", "channel_app_id")
