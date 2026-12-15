"""add_product_field_definitions_and_values

Revision ID: 487c7cff71fa
Revises: 0632ddf1811a
Create Date: 2026-02-01 01:55:52.474887

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSON, ENUM


# revision identifiers, used by Alembic.
revision: str = '487c7cff71fa'
down_revision: Union[str, None] = '0632ddf1811a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create fieldtype enum (with checkfirst to avoid duplicate)
    fieldtype_enum = ENUM(
        'text', 'textarea', 'number', 'boolean', 'select', 'multiselect', 'url', 'date',
        name='fieldtype',
        create_type=False
    )
    fieldtype_enum.create(op.get_bind(), checkfirst=True)
    
    # Create product_field_definitions table
    op.create_table(
        'product_field_definitions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('organization_id', UUID(as_uuid=True), sa.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('field_key', sa.String(100), nullable=False),
        sa.Column('field_label', sa.String(200), nullable=False),
        sa.Column('field_type', fieldtype_enum, nullable=False, server_default='text'),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('include_in_ai', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('validation_rules', JSON, nullable=False, server_default='{}'),
        sa.Column('default_value', JSON, nullable=True),
        sa.Column('external_mapping_path', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('organization_id', 'field_key', name='uq_org_field_key'),
    )
    
    # Create product_field_values table
    op.create_table(
        'product_field_values',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('product_id', UUID(as_uuid=True), sa.ForeignKey('products.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('field_definition_id', UUID(as_uuid=True), sa.ForeignKey('product_field_definitions.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('value', JSON, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('product_id', 'field_definition_id', name='uq_product_field'),
    )


def downgrade() -> None:
    op.drop_table('product_field_values')
    op.drop_table('product_field_definitions')
    
    # Drop enum type
    fieldtype_enum = ENUM(name='fieldtype')
    fieldtype_enum.drop(op.get_bind(), checkfirst=True)
