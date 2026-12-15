"""add_embedding_and_category_to_prompt_templates

Revision ID: c7a63ad5ae8a
Revises: d5e1f8366329
Create Date: 2026-02-08 00:22:57.259130

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import pgvector.sqlalchemy


# revision identifiers, used by Alembic.
revision: str = 'c7a63ad5ae8a'
down_revision: Union[str, None] = 'd5e1f8366329'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add category as nullable first to handle existing data
    op.add_column('prompt_templates', sa.Column('category', sa.String(length=100), nullable=True))
    # Update existing rows with default value
    op.execute("UPDATE prompt_templates SET category = 'general' WHERE category IS NULL")
    # Now set NOT NULL
    op.alter_column('prompt_templates', 'category', nullable=False)
    
    # Add embedding column
    op.add_column('prompt_templates', sa.Column('embedding', pgvector.sqlalchemy.Vector(dim=1536), nullable=True))
    op.create_index(op.f('ix_prompt_templates_category'), 'prompt_templates', ['category'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_prompt_templates_category'), table_name='prompt_templates')
    op.drop_column('prompt_templates', 'embedding')
    op.drop_column('prompt_templates', 'category')
