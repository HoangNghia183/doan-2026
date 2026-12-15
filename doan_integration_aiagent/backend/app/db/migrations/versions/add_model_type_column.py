"""Add model_type column and remove is_primary from api_keys table

Revision ID: add_model_type_column
Revises: 70d48fe160bb
Create Date: 2026-02-07

"""
from typing import Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "add_model_type_column"
# Must run after api_keys has model_name (a573139e2ee3) and 70d48fe160bb; before 6d82963bd7f8.
down_revision: Union[str, None] = "70d48fe160bb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add model_type column (1=chat, 2=embedding)
    op.add_column('api_keys', sa.Column('model_type', sa.Integer(), nullable=True))
    
    # Migrate existing data: detect type from model_name
    # Set model_type=2 for embedding models, model_type=1 for others
    op.execute("""
        UPDATE api_keys 
        SET model_type = CASE 
            WHEN LOWER(model_name) LIKE '%embedding%' OR LOWER(model_name) LIKE '%embed%' THEN 2
            ELSE 1
        END
        WHERE model_type IS NULL
    """)
    
    # Remove legacy is_primary column (optional - uncomment if ready)
    # op.drop_column('api_keys', 'is_primary')


def downgrade() -> None:
    # Remove model_type column
    op.drop_column('api_keys', 'model_type')
    
    # Re-add is_primary column if needed (optional)
    # op.add_column('api_keys', sa.Column('is_primary', sa.Boolean(), nullable=False, server_default='false'))
