"""merge_heads (linearized: add_model_type_column now runs before 6d82963bd7f8)

Revision ID: d5e1f8366329
Revises: 6d82963bd7f8
Create Date: 2026-02-08 00:22:27.850999

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd5e1f8366329'
down_revision: Union[str, None] = "6d82963bd7f8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
