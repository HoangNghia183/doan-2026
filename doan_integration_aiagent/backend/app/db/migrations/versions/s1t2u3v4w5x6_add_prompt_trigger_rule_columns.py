"""Add trigger_mode, trigger_intent, priority to prompt_templates

Revision ID: s1t2u3v4w5x6
Revises: r1s2t3u4v5w6
Create Date: 2026-04-25

Adds rule-based selection columns to prompt_templates table:
- trigger_mode: 'semantic' (default) or 'intent_exact'
- trigger_intent: intent slug (e.g. 'greeting', 'product_query') for intent_exact mode
- priority: lower = higher priority when multiple rules match

Backfills existing rows to trigger_mode='semantic', priority=100.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "s1t2u3v4w5x6"
down_revision: Union[str, None] = "r1s2t3u4v5w6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("prompt_templates")}

    if "trigger_mode" not in cols:
        op.add_column(
            "prompt_templates",
            sa.Column(
                "trigger_mode",
                sa.String(50),
                server_default=sa.text("'semantic'"),
                nullable=False,
            ),
        )

    if "trigger_intent" not in cols:
        op.add_column(
            "prompt_templates",
            sa.Column("trigger_intent", sa.String(100), nullable=True),
        )
        op.create_index(
            "ix_prompt_templates_trigger_intent",
            "prompt_templates",
            ["trigger_intent"],
        )

    if "priority" not in cols:
        op.add_column(
            "prompt_templates",
            sa.Column(
                "priority",
                sa.Integer(),
                server_default=sa.text("100"),
                nullable=False,
            ),
        )

    # Composite index for fast intent_exact lookup
    existing_indexes = {idx["name"] for idx in inspector.get_indexes("prompt_templates")}
    if "ix_pt_org_type_trigger_intent_priority" not in existing_indexes:
        op.create_index(
            "ix_pt_org_type_trigger_intent_priority",
            "prompt_templates",
            ["organization_id", "type", "trigger_intent", "priority"],
        )


def downgrade() -> None:
    conn = op.get_bind()
    inspector = sa.inspect(conn)
    cols = {c["name"] for c in inspector.get_columns("prompt_templates")}
    existing_indexes = {idx["name"] for idx in inspector.get_indexes("prompt_templates")}

    if "ix_pt_org_type_trigger_intent_priority" in existing_indexes:
        op.drop_index(
            "ix_pt_org_type_trigger_intent_priority", table_name="prompt_templates"
        )

    if "priority" in cols:
        op.drop_column("prompt_templates", "priority")

    if "trigger_intent" in cols:
        if "ix_prompt_templates_trigger_intent" in existing_indexes:
            op.drop_index(
                "ix_prompt_templates_trigger_intent", table_name="prompt_templates"
            )
        op.drop_column("prompt_templates", "trigger_intent")

    if "trigger_mode" in cols:
        op.drop_column("prompt_templates", "trigger_mode")
