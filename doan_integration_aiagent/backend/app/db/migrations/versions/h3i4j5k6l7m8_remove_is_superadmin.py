"""remove_is_superadmin

Revision ID: h3i4j5k6l7m8
Revises: a7b8c9d0e1f2
Create Date: 2026-03-08 20:00:00.000000

- Remove is_superadmin column from users table
- Access to GlobalConfig write and MultiOrg Analytics is now guarded by role=ADMIN
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "h3i4j5k6l7m8"
down_revision: Union[str, None] = "a7b8c9d0e1f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("users", "is_superadmin")


def downgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_superadmin",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
    )
