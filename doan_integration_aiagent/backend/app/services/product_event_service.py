"""Product Event Service — handles inbound push events from self-host systems.

Flow:
  1. verify_secret()          — compare X-Webhook-Secret / HMAC-SHA256 header
  2. check_and_mark_idempotency() — Redis SETNX with 24h TTL
  3. handle_event()           — dispatch to upsert_product or deactivate_product
"""
import hashlib
import hmac
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis
from app.models import Organization, Product, SystemLog, LogLevel, LogType
from app.schemas.product_events import InboundProductEvent
from app.services.embedding import get_embedding_service
from app.services.product_sync import ProductSyncService

logger = logging.getLogger(__name__)

# Redis key TTL for idempotency (24 hours in seconds)
_IDEMPOTENCY_TTL = 86_400


class ProductEventService:
    """Business logic for processing inbound product events."""

    # ------------------------------------------------------------------ #
    # Security                                                             #
    # ------------------------------------------------------------------ #

    @staticmethod
    def verify_secret(
        raw_body: bytes,
        secret_header: Optional[str],
        org_config: Dict[str, Any],
    ) -> bool:
        """
        Verify the inbound request against the webhook secret stored in org config.

        Two modes (checked in order):
          1. HMAC-SHA256: if org_config has ``use_hmac=True``, compare
             ``X-Webhook-Secret`` against HMAC-SHA256(secret, raw_body).
          2. Plain secret: compare ``X-Webhook-Secret`` directly with the
             stored ``webhook_secret`` value.

        Returns True if verification passes, or if NO secret is configured
        (opt-in — operator must explicitly set a secret to enable security).
        """
        configured_secret: Optional[str] = org_config.get("webhook_secret")

        if not configured_secret:
            # No secret configured — allow (open endpoint, operator's choice)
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

    # ------------------------------------------------------------------ #
    # Idempotency                                                          #
    # ------------------------------------------------------------------ #

    @staticmethod
    async def check_and_mark_idempotency(
        event_id: str,
        organization_id: uuid.UUID,
    ) -> bool:
        """
        Returns True if this event is NEW (not yet seen), and marks it in Redis.
        Returns False if the event was already processed (duplicate → skip).

        Redis key: ``product_event:{org_id}:{event_id}``  TTL: 24 h
        """
        redis = await get_redis()
        key = f"product_event:{organization_id}:{event_id}"
        # SET key 1 EX TTL NX — returns True only if key was set (new)
        result = await redis.set(key, "1", ex=_IDEMPOTENCY_TTL, nx=True)
        return result is True

    # ------------------------------------------------------------------ #
    # Main dispatcher                                                      #
    # ------------------------------------------------------------------ #

    @staticmethod
    async def handle_event(
        db: AsyncSession,
        event: InboundProductEvent,
        org: Organization,
    ) -> str:
        """
        Dispatch event to the appropriate handler.

        Returns the action string: "upserted" | "deactivated"
        """
        if event.event_type in ("product.created", "product.updated"):
            await ProductEventService.upsert_product(db, org, event.data)
            return "upserted"

        if event.event_type == "product.deleted":
            external_id = _extract_external_id(event.data, org.product_sync_config or {})
            await ProductEventService.deactivate_product(db, org.id, external_id)
            return "deactivated"

        raise ValueError(f"Unknown event_type: {event.event_type}")

    # ------------------------------------------------------------------ #
    # Upsert                                                               #
    # ------------------------------------------------------------------ #

    @staticmethod
    async def upsert_product(
        db: AsyncSession,
        org: Organization,
        product_data: Dict[str, Any],
    ) -> bool:
        """
        Upsert a single product from a push event payload.

        Reuses ``ProductSyncService.sync_single_product`` so the embedding,
        field value mapping, and variant sync pipelines are identical to pull sync.

        Returns True if the product was newly created, False if updated.
        """
        org_config = org.product_sync_config or {}
        embedding_svc = await get_embedding_service(db, org.id)

        sync_result = await ProductSyncService.sync_single_product(
            db=db,
            organization_id=org.id,
            product_data=product_data,
            embedding_service=embedding_svc,
            org_config=org_config,
            defer_embedding=False,
        )
        await db.commit()
        return sync_result.is_new

    # ------------------------------------------------------------------ #
    # Soft-delete                                                          #
    # ------------------------------------------------------------------ #

    @staticmethod
    async def deactivate_product(
        db: AsyncSession,
        organization_id: uuid.UUID,
        external_id: str,
    ) -> None:
        """
        Soft-delete a product by setting ``is_active=False``.
        Logs the action to SystemLog.
        """
        if not external_id:
            raise ValueError("external_id is required to deactivate a product")

        result = await db.execute(
            select(Product)
            .where(
                Product.organization_id == organization_id,
                Product.external_id == external_id,
            )
            .order_by(Product.updated_at.desc(), Product.id)
            .limit(1)
        )
        product = result.scalar_one_or_none()

        if product is None:
            logger.warning(
                "product.deleted event for unknown product org=%s external_id=%s — ignored",
                organization_id,
                external_id,
            )
            return

        product.is_active = False
        product.synced_at = datetime.now(timezone.utc)

        log_entry = SystemLog(
            organization_id=organization_id,
            log_type=LogType.PRODUCT_SYNC,
            level=LogLevel.INFO.value,
            message=f"Product deactivated via webhook: external_id={external_id}",
            extra_data={
                "external_id": external_id,
                "triggered_by": "webhook",
            },
        )
        db.add(log_entry)
        await db.commit()

        logger.info(
            "Product deactivated org=%s external_id=%s",
            organization_id,
            external_id,
        )


# ------------------------------------------------------------------ #
# Helpers                                                             #
# ------------------------------------------------------------------ #

def _extract_external_id(
    product_data: Dict[str, Any],
    org_config: Dict[str, Any],
) -> str:
    """
    Extract the external product ID from the event payload using the same
    path configured for pull sync (``product_id_path``).
    Falls back to common keys: ``id``, ``external_id``.
    """
    id_path: str = org_config.get("product_id_path", "id")
    parts = id_path.split(".")
    value: Any = product_data
    for part in parts:
        if isinstance(value, dict):
            value = value.get(part)
        else:
            value = None
            break

    if value is None:
        # Fallback to common keys
        value = product_data.get("id") or product_data.get("external_id")

    return str(value) if value is not None else ""
