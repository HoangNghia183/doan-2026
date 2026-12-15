"""delete prompt_templates with type user (only system + assistant supported)

Revision ID: u3v4w5x6y7z8
Revises: t2u3v4w5x6y7
Create Date: 2026-04-26
"""
from alembic import op

revision = "u3v4w5x6y7z8"
down_revision = "t2u3v4w5x6y7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM prompt_templates WHERE type = 'user'")


def downgrade() -> None:
    # User-type prompts are not restored; re-seed if needed.
    pass
