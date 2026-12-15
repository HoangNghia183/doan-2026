"""add unique index on prompt_templates (org, type, trigger_intent) for intent_exact prompts

Revision ID: t2u3v4w5x6y7
Revises: s1t2u3v4w5x6
Create Date: 2026-04-26

Steps:
1. Normalize alias slugs to canonical (escalation → escalate, etc.)
2. For duplicate (org, type, trigger_intent) rows, keep newest active, deactivate others
3. Add partial unique index WHERE trigger_mode = 'intent_exact' AND is_active = true
"""
from alembic import op
import sqlalchemy as sa

revision = "t2u3v4w5x6y7"
down_revision = "s1t2u3v4w5x6"
branch_labels = None
depends_on = None

# Alias → canonical mapping (must match app/constants/intents.py)
ALIAS_MAP = {
    "escalation": "escalate",
    "contact_info": "contact_collection",
    "order": "order_query",
    "order_status": "order_tracking",
    "faq": "general",
    "unknown": "general",
}


def upgrade() -> None:
    conn = op.get_bind()

    # 1. Normalize alias slugs to canonical
    for alias, canonical in ALIAS_MAP.items():
        conn.execute(
            sa.text(
                "UPDATE prompt_templates SET trigger_intent = :canonical "
                "WHERE trigger_intent = :alias"
            ),
            {"canonical": canonical, "alias": alias},
        )

    # 2. Deactivate older duplicates within (org, type, trigger_intent) for intent_exact
    #    Keep the row with the latest updated_at (or created_at), deactivate the rest.
    conn.execute(sa.text("""
        UPDATE prompt_templates
        SET is_active = false
        WHERE trigger_mode = 'intent_exact'
          AND is_active = true
          AND id NOT IN (
              SELECT DISTINCT ON (organization_id, type, trigger_intent) id
              FROM prompt_templates
              WHERE trigger_mode = 'intent_exact'
                AND is_active = true
              ORDER BY organization_id, type, trigger_intent,
                       updated_at DESC NULLS LAST, created_at DESC NULLS LAST
          )
    """))

    # 3. Add partial unique index (only covers intent_exact + active rows)
    op.create_index(
        "uix_pt_org_type_intent_active",
        "prompt_templates",
        ["organization_id", "type", "trigger_intent"],
        unique=True,
        postgresql_where=sa.text("trigger_mode = 'intent_exact' AND is_active = true"),
    )


def downgrade() -> None:
    op.drop_index("uix_pt_org_type_intent_active", table_name="prompt_templates")
