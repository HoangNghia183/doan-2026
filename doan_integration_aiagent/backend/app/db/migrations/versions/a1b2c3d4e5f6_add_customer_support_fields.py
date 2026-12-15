"""add_customer_support_fields

Revision ID: a1b2c3d4e5f6
Revises: f1a2b3c4d5e6
Create Date: 2026-03-08 14:00:00.000000

- Add handoff fields to conversations table (needs_human_review, handoff_reason, handoff_at)
- Add CSAT fields (csat_score, csat_comment, csat_submitted_at)
- Add language detection field (detected_language)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "f1a2b3c4d5e6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("conversations", sa.Column(
        "needs_human_review", sa.Boolean(), nullable=False, server_default="false"
    ))
    op.add_column("conversations", sa.Column(
        "handoff_reason", sa.Text(), nullable=True
    ))
    op.add_column("conversations", sa.Column(
        "handoff_at", sa.DateTime(timezone=True), nullable=True
    ))
    op.add_column("conversations", sa.Column(
        "csat_score", sa.Integer(), nullable=True
    ))
    op.add_column("conversations", sa.Column(
        "csat_comment", sa.Text(), nullable=True
    ))
    op.add_column("conversations", sa.Column(
        "csat_submitted_at", sa.DateTime(timezone=True), nullable=True
    ))
    op.add_column("conversations", sa.Column(
        "detected_language", sa.String(10), nullable=True
    ))
    op.create_index("ix_conversations_needs_human_review", "conversations", ["needs_human_review"])


def downgrade() -> None:
    op.drop_index("ix_conversations_needs_human_review", table_name="conversations")
    op.drop_column("conversations", "detected_language")
    op.drop_column("conversations", "csat_submitted_at")
    op.drop_column("conversations", "csat_comment")
    op.drop_column("conversations", "csat_score")
    op.drop_column("conversations", "handoff_at")
    op.drop_column("conversations", "handoff_reason")
    op.drop_column("conversations", "needs_human_review")
