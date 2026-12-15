"""remove dimension from prompt templates embedding

Revision ID: a1ece036f637
Revises: f5d2ff7e22c1
Create Date: 2026-05-01 16:53:41.527938

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1ece036f637'
down_revision: Union[str, None] = 'f5d2ff7e22c1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Change column type to vector (no dimension specified) so it can accept 768 or 1536
    op.execute("ALTER TABLE prompt_templates ALTER COLUMN embedding TYPE vector;")


def downgrade() -> None:
    op.execute("ALTER TABLE prompt_templates ALTER COLUMN embedding TYPE vector(1536);")
