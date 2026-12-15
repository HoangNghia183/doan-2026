"""Order Tool Layer - Functions callable by the order agent / chatbot

Each tool accepts a db session + organization_id and returns structured data
(plain dicts) that the LLM can reason over.

Tool registry (for agent dispatch):
  - get_order_status        : lookup one order by external ID
  - lookup_customer_orders  : list recent orders for a customer
  - confirm_order           : set order status to 'confirmed'
  - cancel_order            : set order status to 'cancelled'
  - search_orders           : search orders by keyword (ID / status)
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Order
from app.services.order_sync import OrderSyncService

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Serialisation helper
# ─────────────────────────────────────────────────────────────────────────────

def _order_to_dict(order: Order) -> Dict[str, Any]:
    """Serialize an Order ORM instance into a plain dict for the LLM."""
    return {
        "id": str(order.id),
        "external_order_id": order.external_order_id,
        "status": order.status,
        "total_amount": order.total_amount,
        "subtotal": order.subtotal,
        "discount_amount": order.discount_amount,
        "shipping_fee": order.shipping_fee,
        "coupon_code": (order.extra_data or {}).get("coupon_code"),
        "currency": order.currency,
        "payment_status": order.payment_status,
        "items": order.items or [],
        "order_date": order.order_date.isoformat() if order.order_date else None,
        "synced_at": order.synced_at.isoformat() if order.synced_at else None,
        "extra_data": order.extra_data or {},
    }


# ─────────────────────────────────────────────────────────────────────────────
# Tools
# ─────────────────────────────────────────────────────────────────────────────

async def get_order_status(
    db: AsyncSession,
    organization_id: UUID,
    external_order_id: str,
) -> Dict[str, Any]:
    """
    Lookup the status and details of a single order by its external ID.

    Returns:
        {"found": True, "order": {...}} or {"found": False, "error": "..."}
    """
    order = await OrderSyncService.get_order_by_external_id(db, organization_id, external_order_id)
    if not order:
        return {
            "found": False,
            "error": f"Order '{external_order_id}' not found in the system.",
        }
    return {"found": True, "order": _order_to_dict(order)}


async def lookup_customer_orders(
    db: AsyncSession,
    organization_id: UUID,
    customer_id: UUID,
    limit: int = 5,
) -> Dict[str, Any]:
    """
    Return the most recent orders for a given customer.

    Returns:
        {"orders": [...], "total": N}
    """
    orders = await OrderSyncService.get_orders_by_customer(
        db, organization_id, customer_id, limit=limit
    )
    return {
        "orders": [_order_to_dict(o) for o in orders],
        "total": len(orders),
    }


async def search_orders(
    db: AsyncSession,
    organization_id: UUID,
    query: str,
    limit: int = 10,
) -> Dict[str, Any]:
    """
    Search orders by partial order ID or status keyword.

    Returns:
        {"orders": [...], "total": N}
    """
    orders = await OrderSyncService.search_orders(db, organization_id, query, limit=limit)
    return {
        "orders": [_order_to_dict(o) for o in orders],
        "total": len(orders),
    }


async def confirm_order(
    db: AsyncSession,
    organization_id: UUID,
    external_order_id: str,
    reason: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Confirm an order by setting its status to 'confirmed'.

    Only confirms orders that are in a pending/awaiting state.
    Returns:
        {"success": True, "order": {...}} or {"success": False, "error": "..."}
    """
    order = await OrderSyncService.get_order_by_external_id(db, organization_id, external_order_id)
    if not order:
        return {
            "success": False,
            "error": f"Order '{external_order_id}' not found.",
        }

    # Guard: do not re-confirm or confirm a cancelled/completed order
    current_status = (order.status or "").lower()
    non_confirmable = {"confirmed", "completed", "shipped", "delivered", "cancelled", "refunded"}
    if current_status in non_confirmable:
        return {
            "success": False,
            "error": (
                f"Order '{external_order_id}' has status '{order.status}' "
                f"and cannot be confirmed."
            ),
        }

    updated = await OrderSyncService.update_order_status(
        db, organization_id, external_order_id, "confirmed", reason=reason
    )
    if not updated:
        return {"success": False, "error": "Failed to update order status."}

    return {"success": True, "order": _order_to_dict(updated)}


async def cancel_order(
    db: AsyncSession,
    organization_id: UUID,
    external_order_id: str,
    reason: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Cancel an order by setting its status to 'cancelled'.

    Only cancels orders that have not already been shipped/completed.
    Returns:
        {"success": True, "order": {...}} or {"success": False, "error": "..."}
    """
    order = await OrderSyncService.get_order_by_external_id(db, organization_id, external_order_id)
    if not order:
        return {
            "success": False,
            "error": f"Order '{external_order_id}' not found.",
        }

    current_status = (order.status or "").lower()
    non_cancellable = {"shipped", "delivered", "completed", "cancelled", "refunded"}
    if current_status in non_cancellable:
        return {
            "success": False,
            "error": (
                f"Order '{external_order_id}' has status '{order.status}' "
                f"and cannot be cancelled."
            ),
        }

    updated = await OrderSyncService.update_order_status(
        db, organization_id, external_order_id, "cancelled", reason=reason
    )
    if not updated:
        return {"success": False, "error": "Failed to update order status."}

    return {"success": True, "order": _order_to_dict(updated)}


# ─────────────────────────────────────────────────────────────────────────────
# Tool registry — for agent dispatch loop
# ─────────────────────────────────────────────────────────────────────────────

ORDER_TOOLS: Dict[str, Any] = {
    "get_order_status": {
        "fn": get_order_status,
        "description": "Get the status and details of a specific order by its external order ID.",
        "parameters": {
            "external_order_id": {
                "type": "string",
                "description": "The external order ID from the e-commerce system.",
            }
        },
        "required": ["external_order_id"],
    },
    "lookup_customer_orders": {
        "fn": lookup_customer_orders,
        "description": "List recent orders for a specific customer (by internal customer UUID).",
        "parameters": {
            "customer_id": {"type": "string", "description": "Internal customer UUID"},
            "limit": {"type": "integer", "description": "Max orders to return (default 5)"},
        },
        "required": ["customer_id"],
    },
    "search_orders": {
        "fn": search_orders,
        "description": "Search orders by partial order ID or status keyword.",
        "parameters": {
            "query": {"type": "string", "description": "Search keyword"},
            "limit": {"type": "integer", "description": "Max orders to return (default 10)"},
        },
        "required": ["query"],
    },
    "confirm_order": {
        "fn": confirm_order,
        "description": (
            "Confirm a pending order. "
            "Only call this after verifying customer intent and order details."
        ),
        "parameters": {
            "external_order_id": {"type": "string", "description": "External order ID"},
            "reason": {"type": "string", "description": "Optional confirmation note"},
        },
        "required": ["external_order_id"],
    },
    "cancel_order": {
        "fn": cancel_order,
        "description": (
            "Cancel an order that has not yet been shipped or completed. "
            "Always confirm cancellation with the customer first."
        ),
        "parameters": {
            "external_order_id": {"type": "string", "description": "External order ID"},
            "reason": {"type": "string", "description": "Reason for cancellation"},
        },
        "required": ["external_order_id"],
    },
}
