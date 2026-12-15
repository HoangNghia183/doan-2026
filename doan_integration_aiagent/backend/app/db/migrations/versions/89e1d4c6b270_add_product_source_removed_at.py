"""Track when a product disappears from its source catalog."""

from alembic import op
import sqlalchemy as sa

revision = "89e1d4c6b270"
down_revision = "f7d08c72b419"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("source_removed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("products", sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("products", "deleted_at")
    op.drop_column("products", "source_removed_at")
