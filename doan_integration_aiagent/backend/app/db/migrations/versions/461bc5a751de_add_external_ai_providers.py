"""Add Groq and Cloudflare Workers AI providers."""

from alembic import op


revision = "461bc5a751de"
down_revision = "3ca7cf672c21"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TYPE aiprovider ADD VALUE IF NOT EXISTS 'GROQ'")
    op.execute("ALTER TYPE aiprovider ADD VALUE IF NOT EXISTS 'CLOUDFLARE'")


def downgrade():
    # PostgreSQL enum members can stay on downgrade without rewriting existing API keys and usage history.
    pass
