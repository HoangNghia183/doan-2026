"""Store independently deployable versions of customer catalog vectors."""

import sqlalchemy as sa
from alembic import context, op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects.postgresql import UUID

revision = "aa5c7b3196e4"
down_revision = "b0a6c2fe86c0"
branch_labels = None
depends_on = None


def upgrade():
    if not context.is_offline_mode() and sa.inspect(op.get_bind()).has_table("catalog_vectors"):
        return
    op.create_table(
        "catalog_vectors",
        sa.Column("organization_id", UUID(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("version", sa.String(64), primary_key=True),
        sa.Column("product_id", UUID(), sa.ForeignKey("products.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("input_hash", sa.String(64), nullable=False),
        sa.Column("dimensions", sa.Integer(), nullable=False),
        sa.Column("embedding", Vector(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade():
    op.drop_table("catalog_vectors")
