import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.models.customer import Order
from app.services.admin_tools import get_sales_summary
from app.services.order_revenue import sum_order_revenue
from app.services.report_export import export_sales_report_csv
from app.api.v1 import superadmin_analytics


def order(status, payment_status, amount):
    return Order(id=uuid4(), status=status, payment_status=payment_status, total_amount=amount)


@pytest.mark.parametrize(("period", "days"), [("7d", 7), ("30d", 30), ("90d", 90)])
def test_dashboard_period_spans_exact_calendar_days_in_configured_timezone(monkeypatch, period, days):
    monkeypatch.setattr(superadmin_analytics.settings, "TIMEZONE", "Asia/Ho_Chi_Minh")
    now = datetime(2026, 11, 26, 18, tzinfo=timezone.utc)
    start, end = superadmin_analytics._date_range(period, now)
    assert end.day == 27
    assert end == now
    assert start == datetime(2026, 11, 26, 17, tzinfo=timezone.utc) - timedelta(days=days - 1)


def test_order_revenue_requires_both_confirmation_and_payment():
    orders = [
        order("pending", "paid", "900"),
        order("confirmed", "unpaid", "800"),
        order("confirmed", "awaiting_payment", "700"),
        order("delivered", None, "600"),
        order("delivered", "refunded", "500"),
        order("cancelled", "paid", "400"),
        order("confirmed", "paid", "100"),
        order(" SHIPPING ", " PAID ", "200"),
        order("completed", "captured", "300"),
        order("delivered", "paid", "NaN"),
    ]

    assert sum_order_revenue(orders) == Decimal(600)
    assert sum_order_revenue([]) == Decimal(0)


@pytest.mark.asyncio
async def test_summary_and_csv_exclude_unrecognized_revenue_but_keep_orders():
    orders = [
        order("pending", "paid", "900"),
        order("confirmed", "unpaid", "800"),
        order("delivered", "paid", "200"),
        order("shipping", "paid", "100"),
    ]
    db = AsyncMock()
    db.execute.return_value = Mock()
    db.execute.return_value.scalars.return_value.all.return_value = orders
    organization_id = uuid4()

    summary = await get_sales_summary(db, organization_id)
    assert summary["total_orders"] == 4
    assert summary["total_revenue"] == summary["confirmed_revenue"] == 300
    assert summary["avg_order_value"] == 150

    report = await export_sales_report_csv(organization_id, "today", db)
    rows = list(csv.reader(report.decode("utf-8-sig").splitlines()))
    assert [row[4] for row in rows[1:5]] == ["900", "800", "200", "100"]
    assert rows[-1][0] == "DOANH THU GHI NHẬN"
    assert rows[-1][4] == "300"
