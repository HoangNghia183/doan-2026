"""Order Sync Service - Sync orders from external e-commerce APIs

Design mirrors ProductSyncService:
  - ExternalOrderAPIConnector  : HTTP layer, path extraction
  - OrderSyncService           : upsert orders, match/create customers
  - extra_data                 : stores raw extended fields from field_mappings
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

import httpx
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer, Order
from app.services.customer_sync import STATE_KEY, external_customer
from app.models.organization import Organization

logger = logging.getLogger(__name__)

BATCH_SIZE = 50


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def _get_nested(data: Any, path: str, default: Any = None) -> Any:
    """Extract a nested value from dict/list using dot notation with [index] support."""
    if not path:
        return data
    try:
        keys = path.replace("[", ".").replace("]", "").split(".")
        current = data
        for key in keys:
            if not key:
                continue
            if isinstance(current, dict):
                current = current.get(key, default)
            elif isinstance(current, list):
                idx = int(key)
                current = current[idx] if idx < len(current) else default
            else:
                return default
            if current is None:
                return default
        return current
    except (KeyError, IndexError, ValueError, TypeError):
        return default


def _parse_datetime(value: Any) -> Optional[datetime]:
    """Parse various datetime string formats into UTC datetime."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value
    if isinstance(value, (int, float)):
        return datetime.fromtimestamp(value, tz=timezone.utc)
    if isinstance(value, str):
        for fmt in (
            "%Y-%m-%dT%H:%M:%S.%fZ",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                dt = datetime.strptime(value, fmt)
                return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt
            except ValueError:
                continue
    return None


# ─────────────────────────────────────────────────────────────────────────────
# External API connector
# ─────────────────────────────────────────────────────────────────────────────

class ExternalOrderAPIConnector:
    """Fetch and paginate orders from the self-host API."""

    def __init__(self, config: Dict[str, Any]) -> None:
        self.api_url: str = config["api_url"]
        auth = config.get("auth", {})
        self.auth_type: str = auth.get("type", "none")
        self.auth_header: str = auth.get("header", "Authorization")
        self.auth_value: Optional[str] = auth.get("value")
        self.orders_path: str = config.get("orders_path", "")
        self.order_id_path: str = config.get("order_id_path", "id")
        self.customer_identifier_path: str = config.get("customer_identifier_path", "customer.email")
        self.customer_identifier_type: str = config.get("customer_identifier_type", "email")
        self.status_path: str = config.get("status_path", "status")
        self.total_amount_path: Optional[str] = config.get("total_amount_path", "total")
        self.items_path: Optional[str] = config.get("items_path", "items")
        self.order_date_path: Optional[str] = config.get("order_date_path", "created_at")
        self.field_mappings: List[Dict[str, str]] = config.get("field_mappings", [])

    def _build_headers(self) -> Dict[str, str]:
        headers: Dict[str, str] = {"Accept": "application/json"}
        if self.auth_type == "api_key" and self.auth_value:
            headers[self.auth_header] = self.auth_value
        elif self.auth_type == "bearer" and self.auth_value:
            headers["Authorization"] = f"Bearer {self.auth_value}"
        return headers

    async def fetch_orders(self) -> List[Dict[str, Any]]:
        """Fetch all orders (with naive pagination: page/limit or skip/limit)."""
        headers = self._build_headers()
        all_orders: List[Dict[str, Any]] = []
        page = 1
        limit = 100

        async with httpx.AsyncClient(timeout=30.0) as client:
            while True:
                params = {"page": page, "limit": limit}
                response = await client.get(self.api_url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()

                orders = _get_nested(data, self.orders_path, data) if self.orders_path else data
                if isinstance(orders, dict):
                    orders = [orders]
                if not isinstance(orders, list):
                    orders = []

                if not orders:
                    break

                all_orders.extend(orders)

                # Stop if fewer than limit (last page)
                if len(orders) < limit:
                    break
                page += 1

        return all_orders

    def extract_order_fields(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Extract standardised fields + extra_data from a raw order dict."""
        extra: Dict[str, Any] = {}
        for mapping in self.field_mappings:
            json_path = mapping.get("json_path", "")
            internal_key = mapping.get("internal_key", json_path)
            value = _get_nested(raw, json_path)
            if value is not None:
                extra[internal_key] = value

        return {
            "external_order_id": str(_get_nested(raw, self.order_id_path, "") or ""),
            "customer_identifier": _get_nested(raw, self.customer_identifier_path),
            "customer_identifier_type": self.customer_identifier_type,
            "status": str(_get_nested(raw, self.status_path, "") or ""),
            "total_amount": str(_get_nested(raw, self.total_amount_path, "") or "") if self.total_amount_path else None,
            "items": _get_nested(raw, self.items_path, []) if self.items_path else [],
            "order_date": _parse_datetime(_get_nested(raw, self.order_date_path)) if self.order_date_path else None,
            "extra_data": extra,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Order Sync Service
# ─────────────────────────────────────────────────────────────────────────────

class OrderSyncService:
    """Sync orders from an external API into the local orders table."""

    @staticmethod
    async def _link_external_customer(
        db: AsyncSession, organization_id: UUID, order: Order, external_customer_id: str,
    ) -> None:
        customer, _ = await external_customer(db, organization_id, external_customer_id)
        if STATE_KEY not in (customer.extra_data or {}):
            if order.customer_name:
                customer.name = order.customer_name
            if order.customer_email:
                customer.email = order.customer_email
            if order.customer_phone:
                customer.phone = order.customer_phone
        order.customer = customer
        await db.flush()

    @staticmethod
    async def sync_single_order(
        db: AsyncSession,
        organization_id: UUID,
        order_data: Dict[str, Any],
        org_config: Dict[str, Any],
    ) -> bool:
        """
        Map external raw order JSON into canonical groups and upsert it.
        Returns True if the order was newly created, False if updated.
        """
        from app.services.order_mapping_engine import OrderMappingEngine
        engine = OrderMappingEngine.from_org_config({"mappings": org_config.get("mappings", {})})
        mapped = engine.run(order_data)

        # 1. Extract External Order ID
        external_order_id = str(mapped.identify.get("external_order_id") or "")
        if not external_order_id:
            external_order_id = str(order_data.get("id") or order_data.get("order_id") or "")
            if not external_order_id:
                logger.error("Order sync failed: Missing external_order_id. Payload: %s", order_data)
                raise ValueError("Order must have an external ID to sync")

        # 2. Query existing order
        result = await db.execute(
            select(Order).where(
                Order.organization_id == organization_id,
                Order.external_order_id == external_order_id,
            )
        )
        order = result.scalar_one_or_none()
        is_new = False

        if not order:
            order = Order(
                organization_id=organization_id,
                external_order_id=external_order_id,
            )
            db.add(order)
            is_new = True

        # 3. Update fields from mapped groups
        order.customer_phone = str(mapped.customer.get("phone") or "") or None
        order.customer_name = str(mapped.customer.get("name") or "") or None
        order.customer_email = str(mapped.customer.get("email") or "") or None
        order.shipping_address = str(mapped.customer.get("address") or "") or None
        
        for key in ("total_amount", "subtotal", "discount_amount", "shipping_fee"):
            amount = mapped.financials.get(key)
            setattr(order, key, str(amount) if amount is not None and amount != "" else None)
        order.currency = str(mapped.financials.get("currency") or "VND")
        order.payment_status = str(mapped.financials.get("payment_status") or "") or None
        
        order.status = str(mapped.status.get("status") or "") or None
        order.tracking_code = str(mapped.status.get("tracking_code") or "") or None
        order.tracking_url = str(mapped.status.get("tracking_url") or "") or None
        order.carrier = str(mapped.status.get("carrier") or "") or None
        
        order.items = mapped.items
        order.extra_data = {**mapped.extra, "_raw": order_data}
        
        created_at_str = mapped.identify.get("created_at")
        if created_at_str:
            order.order_date = _parse_datetime(created_at_str)
                
        order.synced_at = datetime.now(timezone.utc)

        external_customer_id = str(mapped.customer.get("external_id") or "").strip()
        if external_customer_id:
            await OrderSyncService._link_external_customer(db, organization_id, order, external_customer_id)

        return is_new

    @staticmethod
    async def sync_organization_orders(
        db: AsyncSession,
        organization_id: UUID,
        dry_run: bool = False,
    ) -> Dict[str, int]:
        """
        Pull orders from external API and upsert into the local orders table using OrderMappingEngine.
        """
        await db.execute(select(func.pg_advisory_xact_lock(func.hashtext("order-sync:" + str(organization_id)))))
        # Load org config
        result = await db.execute(
            select(Organization).where(Organization.id == organization_id)
        )
        org = result.scalar_one_or_none()
        if not org:
            raise ValueError(f"Organization {organization_id} not found")

        config = org.order_sync_config
        if not config or not config.get("api_url"):
            raise ValueError("Order sync not configured for this organization")

        connector = ExternalOrderAPIConnector(config)
        stats: Dict[str, int] = {"created": 0, "updated": 0, "errors": 0}

        try:
            raw_orders = await connector.fetch_orders()
        except httpx.HTTPStatusError as exc:
            raise ValueError(f"API returned HTTP {exc.response.status_code}: {exc.response.text[:200]}") from exc
        except httpx.RequestError as exc:
            raise ValueError(f"Connection error: {exc}") from exc

        logger.info(
            "org=%s fetched %d orders from external API",
            organization_id,
            len(raw_orders),
        )

        batch_count = 0
        for raw in raw_orders:
            try:
                if dry_run:
                    # Very simple simulation
                    stats["updated"] += 1
                    continue
                    
                is_new = await OrderSyncService.sync_single_order(
                    db=db,
                    organization_id=organization_id,
                    order_data=raw,
                    org_config=config
                )
                if is_new:
                    stats["created"] += 1
                else:
                    stats["updated"] += 1

                batch_count += 1
                if batch_count >= BATCH_SIZE:
                    await db.flush()
                    batch_count = 0

            except Exception as exc:
                logger.error("Error syncing order %s: %s", raw, exc, exc_info=True)
                stats["errors"] += 1

        if not dry_run:
            await db.commit()

        logger.info(
            "org=%s order sync done — created=%d updated=%d errors=%d dry_run=%s",
            organization_id,
            stats["created"],
            stats["updated"],
            stats["errors"],
            dry_run,
        )
        return stats

    # ──────────────────────────────────────────────────────────────────────────
    # Read / query helpers (used by order tools)
    # ──────────────────────────────────────────────────────────────────────────

    @staticmethod
    async def get_orders_by_customer(
        db: AsyncSession,
        organization_id: UUID,
        customer_id: UUID,
        limit: int = 10,
    ) -> List[Order]:
        result = await db.execute(
            select(Order)
            .where(Order.organization_id == organization_id, Order.customer_id == customer_id)
            .order_by(Order.order_date.desc().nullslast(), Order.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    @staticmethod
    async def get_order_by_external_id(
        db: AsyncSession,
        organization_id: UUID,
        external_order_id: str,
    ) -> Optional[Order]:
        result = await db.execute(
            select(Order).where(
                Order.organization_id == organization_id,
                Order.external_order_id == external_order_id,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def search_orders(
        db: AsyncSession,
        organization_id: UUID,
        query: str,
        limit: int = 20,
    ) -> List[Order]:
        """Simple text search on external_order_id and status."""
        result = await db.execute(
            select(Order)
            .where(
                Order.organization_id == organization_id,
                Order.external_order_id.ilike(f"%{query}%"),
            )
            .order_by(Order.created_at.desc())
            .limit(limit)
        )
        orders = list(result.scalars().all())

        if not orders:
            result = await db.execute(
                select(Order)
                .where(
                    Order.organization_id == organization_id,
                    Order.status.ilike(f"%{query}%"),
                )
                .order_by(Order.created_at.desc())
                .limit(limit)
            )
            orders = list(result.scalars().all())

        return orders

    @staticmethod
    async def update_order_status(
        db: AsyncSession,
        organization_id: UUID,
        external_order_id: str,
        new_status: str,
        reason: Optional[str] = None,
    ) -> Optional[Order]:
        """
        Update an order's status locally.
        NOTE: This only updates the local DB; caller is responsible for
        propagating the change back to the external system if needed.
        """
        order = await OrderSyncService.get_order_by_external_id(db, organization_id, external_order_id)
        if not order:
            return None

        order.status = new_status
        if reason:
            extra = dict(order.extra_data or {})
            extra["status_change_reason"] = reason
            order.extra_data = extra

        await db.commit()
        await db.refresh(order)
        return order
