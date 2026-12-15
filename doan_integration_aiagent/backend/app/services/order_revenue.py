"""Shared revenue rule for synced orders and reports."""

from collections.abc import Iterable
from decimal import Decimal, InvalidOperation
from typing import Any

from app.models.customer import Order


CONFIRMED_ORDER_STATUSES = frozenset({"confirmed", "shipping", "shipped", "delivered", "completed"})
PAID_PAYMENT_STATUSES = frozenset({"paid", "captured"})


def parse_order_amount(raw: Any) -> Decimal:
    try:
        amount = Decimal(str(raw).replace(",", "").replace(" ", "").split()[0])
    except (InvalidOperation, IndexError, TypeError):
        return Decimal(0)
    return amount if amount.is_finite() else Decimal(0)


def is_revenue_order(order: Order) -> bool:
    return (
        (order.status or "").strip().casefold() in CONFIRMED_ORDER_STATUSES
        and (order.payment_status or "").strip().casefold() in PAID_PAYMENT_STATUSES
    )


def sum_order_revenue(orders: Iterable[Order]) -> Decimal:
    return sum(
        (parse_order_amount(order.total_amount) for order in orders if is_revenue_order(order)),
        Decimal(0),
    )
