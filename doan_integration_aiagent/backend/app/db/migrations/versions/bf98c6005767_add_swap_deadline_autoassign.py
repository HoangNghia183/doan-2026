"""add_swap_deadline_autoassign

Revision ID: bf98c6005767
Revises: 3d6c7bcefd08
Create Date: 2026-02-16 01:02:46.886552

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'bf98c6005767'
down_revision: Union[str, None] = '3d6c7bcefd08'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create shift_swap_requests table
    op.execute("""
        CREATE TABLE IF NOT EXISTS shift_swap_requests (
            id UUID NOT NULL,
            organization_id UUID NOT NULL,
            requester_id UUID NOT NULL,
            requester_schedule_id UUID NOT NULL,
            target_user_id UUID NOT NULL,
            target_schedule_id UUID NOT NULL,
            week_start_date DATE,
            status VARCHAR(20) DEFAULT 'pending' NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            PRIMARY KEY (id),
            FOREIGN KEY(organization_id) REFERENCES organizations (id) ON DELETE CASCADE,
            FOREIGN KEY(requester_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY(target_user_id) REFERENCES users (id) ON DELETE CASCADE,
            FOREIGN KEY(requester_schedule_id) REFERENCES staff_schedules (id) ON DELETE CASCADE,
            FOREIGN KEY(target_schedule_id) REFERENCES staff_schedules (id) ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_swap_organization_id ON shift_swap_requests (organization_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_swap_requester_id ON shift_swap_requests (requester_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_swap_target_user_id ON shift_swap_requests (target_user_id)")

    # 2. Add new columns to staff_schedules
    op.execute("ALTER TABLE staff_schedules ADD COLUMN IF NOT EXISTS week_start_date DATE")
    op.execute("ALTER TABLE staff_schedules ADD COLUMN IF NOT EXISTS auto_assigned BOOLEAN DEFAULT false NOT NULL")
    op.execute("CREATE INDEX IF NOT EXISTS ix_staff_schedules_week_start_date ON staff_schedules (week_start_date)")

    # 3. Add deadline columns to work_shifts
    op.execute("ALTER TABLE work_shifts ADD COLUMN IF NOT EXISTS registration_deadline_day INTEGER DEFAULT 5 NOT NULL")
    op.execute("ALTER TABLE work_shifts ADD COLUMN IF NOT EXISTS registration_deadline_time TIME DEFAULT '22:00' NOT NULL")


def downgrade() -> None:
    op.drop_column('work_shifts', 'registration_deadline_time')
    op.drop_column('work_shifts', 'registration_deadline_day')
    op.drop_index('ix_staff_schedules_week_start_date', table_name='staff_schedules')
    op.drop_column('staff_schedules', 'auto_assigned')
    op.drop_column('staff_schedules', 'week_start_date')
    op.drop_index('ix_swap_target_user_id', table_name='shift_swap_requests')
    op.drop_index('ix_swap_requester_id', table_name='shift_swap_requests')
    op.drop_index('ix_swap_organization_id', table_name='shift_swap_requests')
    op.drop_table('shift_swap_requests')
