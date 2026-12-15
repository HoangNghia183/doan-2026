"""Remove NEEDS_STAFF status from conversation enum

Revision ID: a3b5c7d9e1f2
Revises: 20ea2fd5eb0a
Create Date: 2026-01-26

Description:
    Remove NEEDS_STAFF status as it's no longer used.
    All escalated conversations go directly to STAFF_HANDLING.
"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'a3b5c7d9e1f2'
down_revision = '20ea2fd5eb0a'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Step 1: Convert any existing NEEDS_STAFF conversations to STAFF_HANDLING
    op.execute("""
        UPDATE conversations 
        SET status = 'STAFF_HANDLING' 
        WHERE status = 'NEEDS_STAFF'
    """)
    
    # Step 2: Create new enum type without NEEDS_STAFF
    op.execute("""
        ALTER TYPE conversationstatus RENAME TO conversationstatus_old
    """)
    
    op.execute("""
        CREATE TYPE conversationstatus AS ENUM (
            'AI_HANDLING',
            'STAFF_HANDLING',
            'RESOLVED',
            'CLOSED'
        )
    """)
    
    # Step 3: Update the column to use the new enum type
    op.execute("""
        ALTER TABLE conversations 
        ALTER COLUMN status TYPE conversationstatus 
        USING status::text::conversationstatus
    """)
    
    # Step 4: Drop old enum type
    op.execute("""
        DROP TYPE conversationstatus_old
    """)


def downgrade() -> None:
    # Recreate old enum type with NEEDS_STAFF
    op.execute("""
        ALTER TYPE conversationstatus RENAME TO conversationstatus_new
    """)
    
    op.execute("""
        CREATE TYPE conversationstatus AS ENUM (
            'AI_HANDLING',
            'NEEDS_STAFF',
            'STAFF_HANDLING',
            'RESOLVED',
            'CLOSED'
        )
    """)
    
    op.execute("""
        ALTER TABLE conversations 
        ALTER COLUMN status TYPE conversationstatus 
        USING status::text::conversationstatus
    """)
    
    op.execute("""
        DROP TYPE conversationstatus_new
    """)
