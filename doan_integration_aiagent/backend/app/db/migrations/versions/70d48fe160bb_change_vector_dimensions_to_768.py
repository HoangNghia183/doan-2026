"""change_vector_dimensions_to_768

Revision ID: 70d48fe160bb
Revises: a573139e2ee3
Create Date: 2026-02-01 19:44:40.476294

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '70d48fe160bb'
down_revision: Union[str, None] = 'a573139e2ee3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Clear existing embeddings first (they're wrong dimension anyway)
    op.execute("UPDATE products SET embedding = NULL")
    op.execute("UPDATE kb_documents SET embedding = NULL")
    
    # Change vector dimension from 1536 to 768
    op.execute("ALTER TABLE products ALTER COLUMN embedding TYPE vector(768)")
    op.execute("ALTER TABLE kb_documents ALTER COLUMN embedding TYPE vector(768)")


def downgrade() -> None:
    # Clear embeddings before changing dimension
    op.execute("UPDATE products SET embedding = NULL")
    op.execute("UPDATE kb_documents SET embedding = NULL")
    
    # Change back to 1536
    op.execute("ALTER TABLE products ALTER COLUMN embedding TYPE vector(1536)")
    op.execute("ALTER TABLE kb_documents ALTER COLUMN embedding TYPE vector(1536)")
