"""kb_documents: organization_id, tags, is_active; drop knowledge_base_id

Revision ID: c8d9e0f1a2b3
Revises: b7c9d1e3f5a7
Create Date: 2026-03-28

Aligns DB with KBDocument model (org-scoped docs, tags, is_active).
Backfills organization_id from knowledge_bases; rows without a valid KB parent are removed.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c8d9e0f1a2b3"
down_revision: Union[str, None] = "b7c9d1e3f5a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("kb_documents")}

    # Already migrated (model uses organization_id; old column gone)
    if "knowledge_base_id" not in cols:
        return

    op.add_column(
        "kb_documents",
        sa.Column("organization_id", sa.UUID(), nullable=True),
    )
    op.add_column(
        "kb_documents",
        sa.Column(
            "tags",
            postgresql.ARRAY(sa.String()),
            nullable=False,
            server_default=sa.text("ARRAY[]::varchar[]"),
        ),
    )
    op.add_column(
        "kb_documents",
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )

    op.execute(
        """
        UPDATE kb_documents AS kd
        SET organization_id = kb.organization_id
        FROM knowledge_bases AS kb
        WHERE kd.knowledge_base_id = kb.id
        """
    )

    op.execute("DELETE FROM kb_documents WHERE organization_id IS NULL")

    op.alter_column(
        "kb_documents",
        "organization_id",
        existing_type=sa.UUID(),
        nullable=False,
    )

    op.create_foreign_key(
        "fk_kb_documents_organization_id",
        "kb_documents",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="CASCADE",
    )

    op.execute(
        "ALTER TABLE kb_documents DROP CONSTRAINT IF EXISTS kb_documents_knowledge_base_id_fkey"
    )
    op.drop_index("ix_kb_documents_knowledge_base_id", table_name="kb_documents")
    op.drop_column("kb_documents", "knowledge_base_id")

    op.create_index(
        op.f("ix_kb_documents_organization_id"),
        "kb_documents",
        ["organization_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_kb_documents_organization_id"), table_name="kb_documents")
    op.drop_constraint("fk_kb_documents_organization_id", "kb_documents", type_="foreignkey")

    op.add_column(
        "kb_documents",
        sa.Column("knowledge_base_id", sa.UUID(), nullable=True),
    )
    op.create_foreign_key(
        "kb_documents_knowledge_base_id_fkey",
        "kb_documents",
        "knowledge_bases",
        ["knowledge_base_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "ix_kb_documents_knowledge_base_id",
        "kb_documents",
        ["knowledge_base_id"],
        unique=False,
    )

    op.drop_column("kb_documents", "organization_id")
    op.drop_column("kb_documents", "tags")
    op.drop_column("kb_documents", "is_active")
