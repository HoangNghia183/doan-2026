"""add canonical schema columns and product_categories table

Revision ID: v1w2x3y4z5a6
Revises: u3v4w5x6y7z8
Create Date: 2024-04-26 07:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'v1w2x3y4z5a6'
down_revision: Union[str, None] = 'u3v4w5x6y7z8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create product_categories table
    op.create_table(
        'product_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('organization_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False),
        sa.Column('source_cat_id', sa.String(255), nullable=True),
        sa.Column('name', sa.String(500), nullable=False),
        sa.Column('full_path', sa.String(2000), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('parent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('product_categories.id', ondelete='SET NULL'), nullable=True),
        sa.Column('embedding', sa.LargeBinary(), nullable=True),  # pgvector column added via raw SQL
        sa.Column('raw_data', postgresql.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_product_categories_org_id', 'product_categories', ['organization_id'])
    op.create_unique_constraint('uq_org_source_cat', 'product_categories', ['organization_id', 'source_cat_id'])

    # Replace the generic binary embedding column with pgvector type
    op.drop_column('product_categories', 'embedding')
    op.execute('ALTER TABLE product_categories ADD COLUMN embedding vector')

    # 2. Add core columns to products table
    op.add_column('products', sa.Column('thumbnail_url', sa.String(2000), nullable=True))
    op.add_column('products', sa.Column('brand', sa.String(500), nullable=True))
    op.add_column('products', sa.Column('base_price', sa.Numeric(), nullable=True))
    op.add_column('products', sa.Column('average_rating', sa.Numeric(), nullable=True))
    op.add_column('products', sa.Column('category_id', postgresql.UUID(as_uuid=True), nullable=True))

    op.create_foreign_key(
        'fk_products_category_id',
        'products', 'product_categories',
        ['category_id'], ['id'],
        ondelete='SET NULL',
    )
    op.create_index('ix_products_category_id', 'products', ['category_id'])

    # 3. Add embedding column to product_variants
    op.execute('ALTER TABLE product_variants ADD COLUMN IF NOT EXISTS embedding vector')


def downgrade() -> None:
    # 3. Remove variant embedding
    op.execute('ALTER TABLE product_variants DROP COLUMN IF EXISTS embedding')

    # 2. Remove product core columns
    op.drop_index('ix_products_category_id', table_name='products')
    op.drop_constraint('fk_products_category_id', 'products', type_='foreignkey')
    op.drop_column('products', 'category_id')
    op.drop_column('products', 'average_rating')
    op.drop_column('products', 'base_price')
    op.drop_column('products', 'brand')
    op.drop_column('products', 'thumbnail_url')

    # 1. Drop product_categories
    op.drop_constraint('uq_org_source_cat', 'product_categories', type_='unique')
    op.drop_index('ix_product_categories_org_id', table_name='product_categories')
    op.drop_table('product_categories')
