"""add_tax_events

Revision ID: f1a2b3c4d5e6
Revises: e4a9f2c10b35
Create Date: 2026-03-08 12:00:00.000000

- Create tax_events table for Tax Calendar feature
- Seed default VN tax deadlines for all existing organizations
"""
from typing import Sequence, Union
from datetime import date, timedelta

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


# revision identifiers, used by Alembic.
revision: str = "f1a2b3c4d5e6"
down_revision: Union[str, None] = "e4a9f2c10b35"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE IF NOT EXISTS tax_events (
            id UUID NOT NULL DEFAULT gen_random_uuid(),
            organization_id UUID NOT NULL,
            title VARCHAR(255) NOT NULL,
            description TEXT,
            due_date DATE NOT NULL,
            is_recurring BOOLEAN NOT NULL DEFAULT false,
            recurrence_rule VARCHAR(100),
            is_completed BOOLEAN NOT NULL DEFAULT false,
            category VARCHAR(50),
            created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
            updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
            PRIMARY KEY (id),
            FOREIGN KEY (organization_id) REFERENCES organizations (id) ON DELETE CASCADE
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_tax_events_organization_id ON tax_events (organization_id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_tax_events_due_date ON tax_events (due_date)")

    # Seed default VN tax deadlines for all existing organizations
    # We compute the next upcoming date for each recurring event from the current date
    op.execute("""
        INSERT INTO tax_events (id, organization_id, title, description, due_date, is_recurring, recurrence_rule, category)
        SELECT
            gen_random_uuid(),
            o.id,
            e.title,
            e.description,
            e.due_date::DATE,
            true,
            e.recurrence_rule,
            e.category
        FROM organizations o
        CROSS JOIN (
            VALUES
            (
                'Khai thuế GTGT tháng',
                'Nộp tờ khai thuế Giá trị gia tăng (GTGT) cho tháng trước. Hạn chót ngày 20 hàng tháng.',
                (DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '20 days')::TEXT,
                'monthly:20',
                'vat'
            ),
            (
                'Báo cáo BHXH hàng tháng',
                'Nộp báo cáo Bảo hiểm xã hội (BHXH, BHYT, BHTN) cho tháng trước. Hạn chót ngày 25 hàng tháng.',
                (DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '25 days')::TEXT,
                'monthly:25',
                'social_insurance'
            ),
            (
                'Tạm tính thuế TNDN quý I',
                'Nộp tạm tính thuế Thu nhập doanh nghiệp (TNDN) quý I. Hạn chót 30/04 hàng năm.',
                (DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '119 days')::TEXT,
                'yearly:04-30',
                'cit'
            ),
            (
                'Tạm tính thuế TNDN quý II',
                'Nộp tạm tính thuế Thu nhập doanh nghiệp (TNDN) quý II. Hạn chót 30/07 hàng năm.',
                (DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '210 days')::TEXT,
                'yearly:07-30',
                'cit'
            ),
            (
                'Tạm tính thuế TNDN quý III',
                'Nộp tạm tính thuế Thu nhập doanh nghiệp (TNDN) quý III. Hạn chót 30/10 hàng năm.',
                (DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '302 days')::TEXT,
                'yearly:10-30',
                'cit'
            ),
            (
                'Báo cáo quyết toán thuế năm',
                'Nộp quyết toán thuế TNDN và PIT năm trước. Hạn chót 31/03 năm sau.',
                (DATE_TRUNC('year', CURRENT_DATE) + INTERVAL '89 days')::TEXT,
                'yearly:03-31',
                'annual'
            )
        ) AS e(title, description, due_date, recurrence_rule, category)
    """)


def downgrade() -> None:
    op.drop_index("ix_tax_events_due_date", table_name="tax_events")
    op.drop_index("ix_tax_events_organization_id", table_name="tax_events")
    op.drop_table("tax_events")
