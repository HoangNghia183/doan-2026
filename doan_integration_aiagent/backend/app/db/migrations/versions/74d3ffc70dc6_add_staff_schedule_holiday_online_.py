"""add_staff_schedule_holiday_online_session

Revision ID: 74d3ffc70dc6
Revises: c7a63ad5ae8a
Create Date: 2026-02-08 17:53:33.658871

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '74d3ffc70dc6'
down_revision: Union[str, None] = 'c7a63ad5ae8a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add with server_default for existing data
    op.add_column('users', sa.Column('is_online', sa.Boolean(), server_default='false', nullable=False))
    op.add_column('users', sa.Column('last_online_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column('users', 'last_online_at')
    op.drop_column('users', 'is_online')
