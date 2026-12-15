"""add_global_config_and_superadmin

Revision ID: a7b8c9d0e1f2
Revises: f1a2b3c4d5e6
Create Date: 2026-03-08 18:00:00.000000

- Create global_config table (system-level defaults, super admin only)
- Add is_superadmin column to users table
- Seed default GlobalConfig keys
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# revision identifiers, used by Alembic.
revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Create global_config table ──────────────────────────────────────
    op.create_table(
        "global_config",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column("key", sa.String(100), nullable=False),
        sa.Column("value", postgresql.JSONB(), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "updated_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_global_config_key", "global_config", ["key"], unique=True)

    # ── 2. Add is_superadmin to users ───────────────────────────────────────
    op.add_column(
        "users",
        sa.Column("is_superadmin", sa.Boolean(), nullable=False, server_default="false"),
    )

    # ── 3. Seed default GlobalConfig keys ──────────────────────────────────
    op.execute(
        sa.text(
            """
            INSERT INTO global_config (id, key, value, description)
            VALUES
              (gen_random_uuid(), 'default_llm_provider',    '"openai"',          'Default AI provider for all orgs'),
              (gen_random_uuid(), 'default_llm_model',       '"gpt-4o-mini"',     'Default LLM model name'),
              (gen_random_uuid(), 'default_embedding_model', '"text-embedding-3-small"', 'Default embedding model'),
              (gen_random_uuid(), 'max_tokens_per_chat',     '2000',              'Max tokens per chat completion'),
              (gen_random_uuid(), 'default_sync_interval',   '60',                'Product sync interval in minutes'),
              (gen_random_uuid(), 'default_business_hours',  '{"start": "08:00", "end": "17:00", "timezone": "Asia/Ho_Chi_Minh"}', 'Default business hours'),
              (gen_random_uuid(), 'default_currency',        '"VND"',             'Default currency code'),
              (gen_random_uuid(), 'default_timezone',        '"Asia/Ho_Chi_Minh"','Default timezone'),
              (gen_random_uuid(), 'prompt_similarity_threshold', '0.75',          'Similarity threshold for prompt matching')
            ON CONFLICT (key) DO NOTHING
            """
        )
    )


def downgrade() -> None:
    op.drop_column("users", "is_superadmin")
    op.drop_index("ix_global_config_key", table_name="global_config")
    op.drop_table("global_config")
