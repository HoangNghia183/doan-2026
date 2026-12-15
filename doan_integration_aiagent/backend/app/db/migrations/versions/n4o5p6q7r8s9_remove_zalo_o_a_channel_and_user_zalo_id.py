"""remove_zalo_o_a_channel_and_user_zalo_id

Revision ID: n4o5p6q7r8s9
Revises: k9l0m1n2o3p4
Create Date: 2026-04-19

- Delete Zalo OA rows from channel_connections, external_user_identities, identity_suggestions
- Drop users.zalo_id
- Replace PostgreSQL enum channeltype without ZALO_OA (works on PG < 15 and >= 15)
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "n4o5p6q7r8s9"
down_revision: Union[str, None] = "k9l0m1n2o3p4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.execute(
        sa.text(
            "DELETE FROM identity_suggestions WHERE source_channel::text IN ('ZALO_OA', 'zalo_oa')"
        )
    )
    op.execute(
        sa.text(
            "DELETE FROM external_user_identities WHERE channel::text IN ('ZALO_OA', 'zalo_oa')"
        )
    )
    op.execute(
        sa.text("DELETE FROM channel_connections WHERE channel::text IN ('ZALO_OA', 'zalo_oa')")
    )

    op.execute(sa.text("ALTER TABLE users DROP COLUMN IF EXISTS zalo_id"))

    # Recreate channeltype without ZALO_OA (portable across PG versions)
    op.execute(sa.text("CREATE TYPE channeltype_new AS ENUM ('FACEBOOK', 'WIDGET')"))
    op.execute(
        sa.text(
            """
            ALTER TABLE channel_connections
            ALTER COLUMN channel TYPE channeltype_new
            USING (
                CASE channel::text
                    WHEN 'FACEBOOK' THEN 'FACEBOOK'::channeltype_new
                    WHEN 'facebook' THEN 'FACEBOOK'::channeltype_new
                    WHEN 'WIDGET' THEN 'WIDGET'::channeltype_new
                    WHEN 'widget' THEN 'WIDGET'::channeltype_new
                    ELSE 'WIDGET'::channeltype_new
                END
            )
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE external_user_identities
            ALTER COLUMN channel TYPE channeltype_new
            USING (
                CASE channel::text
                    WHEN 'FACEBOOK' THEN 'FACEBOOK'::channeltype_new
                    WHEN 'facebook' THEN 'FACEBOOK'::channeltype_new
                    WHEN 'WIDGET' THEN 'WIDGET'::channeltype_new
                    WHEN 'widget' THEN 'WIDGET'::channeltype_new
                    ELSE 'WIDGET'::channeltype_new
                END
            )
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE identity_suggestions
            ALTER COLUMN source_channel TYPE channeltype_new
            USING (
                CASE source_channel::text
                    WHEN 'FACEBOOK' THEN 'FACEBOOK'::channeltype_new
                    WHEN 'facebook' THEN 'FACEBOOK'::channeltype_new
                    WHEN 'WIDGET' THEN 'WIDGET'::channeltype_new
                    WHEN 'widget' THEN 'WIDGET'::channeltype_new
                    ELSE 'WIDGET'::channeltype_new
                END
            )
            """
        )
    )
    op.execute(sa.text("DROP TYPE channeltype"))
    op.execute(sa.text("ALTER TYPE channeltype_new RENAME TO channeltype"))


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.execute(sa.text("ALTER TABLE users ADD COLUMN IF NOT EXISTS zalo_id VARCHAR(100)"))

    op.execute(sa.text("CREATE TYPE channeltype_old AS ENUM ('FACEBOOK', 'ZALO_OA', 'WIDGET')"))
    op.execute(
        sa.text(
            """
            ALTER TABLE channel_connections
            ALTER COLUMN channel TYPE channeltype_old
            USING channel::text::channeltype_old
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE external_user_identities
            ALTER COLUMN channel TYPE channeltype_old
            USING channel::text::channeltype_old
            """
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE identity_suggestions
            ALTER COLUMN source_channel TYPE channeltype_old
            USING source_channel::text::channeltype_old
            """
        )
    )
    op.execute(sa.text("DROP TYPE channeltype"))
    op.execute(sa.text("ALTER TYPE channeltype_old RENAME TO channeltype"))
