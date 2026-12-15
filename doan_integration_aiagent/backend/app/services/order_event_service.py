"""Order Event Service — handles inbound push events from self-host systems.
"""
import hashlib
import hmac
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis
from app.models import Organization, Order, SystemLog, LogLevel, LogType
from app.schemas.order_events import InboundOrderEvent
from app.services.order_sync import OrderSyncService

logger = logging.getLogger(__name__)

# Redis key TTL for idempotency (24 hours in seconds)
_IDEMPOTENCY_TTL = 86_400


class OrderEventService:
    """Business logic for processing inbound order events."""

    @staticmethod
    def verify_secret(
        raw_body: bytes,
        secret_header: Optional[str],
        org_config: Dict[str, Any],
    ) -> bool:
        """
        Verify the inbound request against the webhook secret stored in org config.
        """
        configured_secret: Optional[str] = org_config.get("webhook_secret")

        if not configured_secret:
            # No secret configured — allow
            return True

        if not secret_header:
            return False

        if org_config.get("use_hmac", False):
            expected = hmac.new(
                configured_secret.encode(),
                raw_body,
                hashlib.sha256,
            ).hexdigest()
            return hmac.compare_digest(secret_header, expected)

        return hmac.compare_digest(secret_header, configured_secret)

    @staticmethod
    async def check_and_mark_idempotency(
        event_id: str,
        organization_id: uuid.UUID,
    ) -> bool:
        """
        Returns True if this event is NEW (not yet seen), and marks it in Redis.
        Returns False if the event was already processed.
        """
        redis = await get_redis()
        key = f"order_event:{organization_id}:{event_id}"
        result = await redis.set(key, "1", ex=_IDEMPOTENCY_TTL, nx=True)
        return result is True

    @staticmethod
    async def handle_event(
        db: AsyncSession,
        event: InboundOrderEvent,
        org: Organization,
    ) -> str:
        """
        Dispatch event to the appropriate handler.
        Returns the action string: "upserted" | "deactivated"
        """
        if event.event_type in ("order.created", "order.updated"):
            await OrderEventService.upsert_order(db, org, event.data)
            return "upserted"

        if event.event_type == "order.deleted":
            external_id = _extract_external_id(event.data, org.order_sync_config or {})
            await OrderEventService.deactivate_order(db, org.id, external_id)
            return "deactivated"

        raise ValueError(f"Unknown event_type: {event.event_type}")

    @staticmethod
    async def upsert_order(
        db: AsyncSession,
        org: Organization,
        order_data: Dict[str, Any],
    ) -> bool:
        """
        Upsert a single order from a push event payload.
        """
        org_config = org.order_sync_config or {}

        is_new = await OrderSyncService.sync_single_order(
            db=db,
            organization_id=org.id,
            order_data=order_data,
            org_config=org_config,
        )
        await db.commit()
        return is_new

    @staticmethod
    async def deactivate_order(
        db: AsyncSession,
        organization_id: uuid.UUID,
        external_id: str,
    ) -> None:
        """
        Soft-delete an order (e.g., mark status as deleted).
        Logs the action to SystemLog.
        """
        if not external_id:
            raise ValueError("external_id is required to delete an order")

        result = await db.execute(
            select(Order)
            .where(
                Order.organization_id == organization_id,
                Order.external_order_id == external_id,
            )
            .limit(1)
        )
        order = result.scalar_one_or_none()

        if order is None:
            logger.warning(
                "order.deleted event for unknown order org=%s external_id=%s — ignored",
                organization_id,
                external_id,
            )
            return

        order.status = "deleted"
        order.synced_at = datetime.now(timezone.utc)

        log_entry = SystemLog(
            organization_id=organization_id,
            log_type=LogType.PRODUCT_SYNC, # Can create an ORDER_SYNC type later if needed
            level=LogLevel.INFO.value,
            message=f"Order deleted via webhook: external_id={external_id}",
            extra_data={
                "external_id": external_id,
                "triggered_by": "webhook",
            },
        )
        db.add(log_entry)
        await db.commit()

        logger.info(
            "Order deactivated org=%s external_id=%s",
            organization_id,
            external_id,
        )


def _extract_external_id(
    order_data: Dict[str, Any],
    org_config: Dict[str, Any],
) -> str:
    """
    Extract the external order ID from the event payload.
    """
    # Try mappings first
    mappings = org_config.get("mappings", {}).get("identify", {})
    id_path = mappings.get("external_order_id")
    
    if id_path:
        import jmespath
        try:
            value = jmespath.search(id_path, order_data)
            if value is not None:
                return str(value)
        except Exception:
            pass

    # Fallback to common keys
    value = order_data.get("id") or order_data.get("order_id") or order_data.get("external_id")
    return str(value) if value is not None else ""
