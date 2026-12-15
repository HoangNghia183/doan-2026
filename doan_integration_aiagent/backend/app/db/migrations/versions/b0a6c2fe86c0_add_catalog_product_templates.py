"""Add tenant product templates and independently stored product attributes."""

from alembic import context, op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b0a6c2fe86c0"
down_revision = "461bc5a751de"
branch_labels = None
depends_on = None


def upgrade():
    existing = set() if context.is_offline_mode() else set(sa.inspect(op.get_bind()).get_table_names())
    if "catalog_product_templates" not in existing:
        op.create_table(
            "catalog_product_templates",
            sa.Column("organization_id", postgresql.UUID(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("id", postgresql.UUID(), primary_key=True),
            sa.Column("definition", postgresql.JSONB(), nullable=False),
            sa.Column("revision", sa.Integer(), nullable=False),
        )
    if "catalog_product_attributes" not in existing:
        op.create_table(
            "catalog_product_attributes",
            sa.Column("organization_id", postgresql.UUID(), sa.ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("external_id", sa.String(255), primary_key=True),
            sa.Column("data", postgresql.JSONB(), nullable=False),
            sa.Column("revision", sa.Integer(), nullable=False),
        )


def downgrade():
    op.drop_table("catalog_product_attributes")
    op.drop_table("catalog_product_templates")
