"""add username to users

Revision ID: p5q6r7s8t9u0
Revises: n4o5p6q7r8s9
Create Date: 2026-04-25

"""
from alembic import op
import sqlalchemy as sa

revision = 'p5q6r7s8t9u0'
down_revision = 'n4o5p6q7r8s9'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add nullable first to avoid constraint violation on existing rows
    op.add_column('users', sa.Column('username', sa.String(100), nullable=True))

    # Backfill: set username from email local part (guaranteed unique since email is unique).
    # For rows where two emails share the same local part (different domains), append a counter.
    op.execute("""
        WITH ranked AS (
            SELECT id,
                   lower(split_part(email, '@', 1)) AS base_uname,
                   ROW_NUMBER() OVER (
                       PARTITION BY lower(split_part(email, '@', 1))
                       ORDER BY created_at ASC
                   ) AS rn
            FROM users
            WHERE username IS NULL
        )
        UPDATE users
        SET username = CASE
            WHEN r.rn = 1 THEN r.base_uname
            ELSE r.base_uname || r.rn::text
        END
        FROM ranked r
        WHERE users.id = r.id
    """)

    # Functional unique index (case-insensitive)
    op.execute(
        "CREATE UNIQUE INDEX uix_users_username ON users (lower(username)) WHERE username IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uix_users_username")
    op.drop_column('users', 'username')
