"""add_work_shifts_and_update_staff_schedules

Revision ID: 3d6c7bcefd08
Revises: 49d81bd72e15
Create Date: 2026-02-16 00:46:30.094372

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '3d6c7bcefd08'
down_revision: Union[str, None] = '49d81bd72e15'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create work_shifts table (use IF NOT EXISTS in case auto-created by app)
    op.execute("""
        CREATE TABLE IF NOT EXISTS work_shifts (
            id UUID NOT NULL,
            organization_id UUID NOT NULL,
            name VARCHAR(100) NOT NULL,
            day_of_week INTEGER NOT NULL,
            start_time TIME WITHOUT TIME ZONE NOT NULL,
            end_time TIME WITHOUT TIME ZONE NOT NULL,
            max_staff INTEGER DEFAULT 1 NOT NULL,
            is_active BOOLEAN DEFAULT true NOT NULL,
            created_by UUID,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            PRIMARY KEY (id),
            FOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE,
            FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_work_shifts_organization_id ON work_shifts (organization_id)")

    # 2. Delete all existing staff_schedules (old data)
    op.execute('DELETE FROM staff_schedules')

    # 3. Add new columns to staff_schedules
    op.add_column('staff_schedules', sa.Column('work_shift_id', sa.UUID(), nullable=True))
    op.add_column('staff_schedules', sa.Column('status', sa.String(length=20), nullable=False, server_default='pending'))
    op.create_index(op.f('ix_staff_schedules_work_shift_id'), 'staff_schedules', ['work_shift_id'], unique=False)
    op.create_foreign_key('fk_staff_schedules_work_shift_id', 'staff_schedules', 'work_shifts', ['work_shift_id'], ['id'], ondelete='CASCADE')


def downgrade() -> None:
    op.drop_constraint('fk_staff_schedules_work_shift_id', 'staff_schedules', type_='foreignkey')
    op.drop_index(op.f('ix_staff_schedules_work_shift_id'), table_name='staff_schedules')
    op.drop_column('staff_schedules', 'status')
    op.drop_column('staff_schedules', 'work_shift_id')
    op.drop_index(op.f('ix_work_shifts_organization_id'), table_name='work_shifts')
    op.drop_table('work_shifts')
