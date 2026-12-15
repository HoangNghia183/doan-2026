"""Add needs_products and needs_knowledge_base to prompt_templates

Revision ID: d0e1f2a3b4c5
Revises: c8d9e0f1a2b3
Create Date: 2026-03-28

Model PromptTemplate already defined these; align DB for Alembic-managed databases.
Idempotent: skips columns that already exist (e.g. added via /migrate-intent-columns).
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d0e1f2a3b4c5"
down_revision: Union[str, None] = "c8d9e0f1a2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("prompt_templates")}

    if "needs_products" not in cols:
        op.add_column(
            "prompt_templates",
            sa.Column(
                "needs_products",
                sa.Boolean(),
                server_default=sa.text("true"),
                nullable=False,
            ),
        )
    if "needs_knowledge_base" not in cols:
        op.add_column(
            "prompt_templates",
            sa.Column(
                "needs_knowledge_base",
                sa.Boolean(),
                server_default=sa.text("false"),
                nullable=False,
            ),
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("prompt_templates")}

    if "needs_knowledge_base" in cols:
        op.drop_column("prompt_templates", "needs_knowledge_base")
    if "needs_products" in cols:
        op.drop_column("prompt_templates", "needs_products")
