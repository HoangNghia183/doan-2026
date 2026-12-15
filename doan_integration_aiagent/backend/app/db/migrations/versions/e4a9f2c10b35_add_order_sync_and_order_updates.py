"""add_order_sync_and_order_updates

Revision ID: e4a9f2c10b35
Revises: bf98c6005767
Create Date: 2026-03-08 00:00:00.000000

- Add order_sync_config column to organizations
- Add organization_id FK to orders table
- Add synced_at, updated_at columns to orders
- Add unique constraint on (organization_id, external_order_id)
- Make customer_id nullable (orders can be synced before customer match)
- Widen status column to 100 chars
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision: str = 'e4a9f2c10b35'
down_revision: Union[str, None] = 'bf98c6005767'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add order_sync_config to organizations
    op.add_column(
        'organizations',
        sa.Column('order_sync_config', sa.JSON(), nullable=True),
    )

    # 2. Add organization_id to orders (nullable first to allow backfill)
    op.add_column(
        'orders',
        sa.Column('organization_id', UUID(as_uuid=True), nullable=True),
    )

    # 3. Backfill organization_id from customers table
    op.execute("""
        UPDATE orders o
        SET organization_id = c.organization_id
        FROM customers c
        WHERE o.customer_id = c.id
    """)

    # 4. Now make organization_id NOT NULL and add FK + index
    op.alter_column('orders', 'organization_id', nullable=False)
    op.create_foreign_key(
        'fk_orders_organization_id',
        'orders', 'organizations',
        ['organization_id'], ['id'],
        ondelete='CASCADE',
    )
    op.create_index('ix_orders_organization_id', 'orders', ['organization_id'])

    # 5. Make customer_id nullable (order may exist before customer is matched)
    op.alter_column('orders', 'customer_id', nullable=True)

    # 6. Add synced_at and updated_at columns
    op.add_column(
        'orders',
        sa.Column('synced_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        'orders',
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('NOW()'),
            nullable=False,
        ),
    )

    # 7. Widen status column to 100 chars
    op.alter_column(
        'orders', 'status',
        type_=sa.String(100),
        existing_type=sa.String(50),
        existing_nullable=True,
    )

    # 8. Add index on status
    op.create_index('ix_orders_status', 'orders', ['status'])

    # 9. Add unique constraint on (organization_id, external_order_id)
    op.create_unique_constraint(
        'uix_orders_org_external_id',
        'orders',
        ['organization_id', 'external_order_id'],
    )


def downgrade() -> None:
    op.drop_constraint('uix_orders_org_external_id', 'orders', type_='unique')
    op.drop_index('ix_orders_status', table_name='orders')
    op.drop_index('ix_orders_organization_id', table_name='orders')
    op.drop_constraint('fk_orders_organization_id', 'orders', type_='foreignkey')
    op.drop_column('orders', 'updated_at')
    op.drop_column('orders', 'synced_at')
    op.drop_column('orders', 'organization_id')
    op.drop_column('organizations', 'order_sync_config')
    op.alter_column('orders', 'customer_id', nullable=False)
    op.alter_column(
        'orders', 'status',
        type_=sa.String(50),
        existing_type=sa.String(100),
        existing_nullable=True,
    )
