"""Persist FAQ suggestions and review decisions.

Revision ID: 3ca7cf672c21
Revises: 89e1d4c6b270
"""

from alembic import context, op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "3ca7cf672c21"
down_revision = "89e1d4c6b270"
branch_labels = None
depends_on = None


def upgrade():
    if not context.is_offline_mode() and sa.inspect(op.get_bind()).has_table("faq_suggestions"):
        return
    op.create_table(
        "faq_suggestions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("suggested_answer", sa.Text(), nullable=False),
        sa.Column("frequency", sa.Integer(), nullable=False),
        sa.Column("cluster_questions", postgresql.ARRAY(sa.Text()), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.UniqueConstraint("organization_id", "fingerprint", name="uq_faq_suggestion_org_fingerprint"),
    )


def downgrade():
    op.drop_table("faq_suggestions")
