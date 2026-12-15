"""merge leave_requests and remove_is_superadmin heads

Revision ID: m1n2o3p4q5r6
Revises: g2h3i4j5k6l7, h3i4j5k6l7m8
Create Date: 2026-03-18 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "m1n2o3p4q5r6"
down_revision: Union[str, None] = ("g2h3i4j5k6l7", "h3i4j5k6l7m8")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
