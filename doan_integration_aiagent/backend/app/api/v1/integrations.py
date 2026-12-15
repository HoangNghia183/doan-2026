"""Integrations API — inbound event endpoints for external self-host systems.

Endpoint:
    POST /api/v1/integrations/product-events

This is a public (no JWT) endpoint.  Authentication is handled via
``X-Webhook-Secret`` header (plain or HMAC-SHA256 depending on org config).
"""
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import Depends

from app.db.database import get_db
from app.models import Organization, SystemLog, LogLevel, LogType
from app.schemas.product_events import InboundProductEvent, ProductEventResponse
from app.services.product_event_service import ProductEventService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations", tags=["Integrations"])


@router.post(
    "/product-events",
    response_model=ProductEventResponse,
    summary="Receive inbound product events from self-host systems",
    description=(
        "External systems push `product.created`, `product.updated`, or "
        "`product.deleted` events here.  Authentication is via "
        "`X-Webhook-Secret` header (configured per organization)."
    ),
)
async def receive_product_event(
    request: Request,
    event: InboundProductEvent,
    x_webhook_secret: str = Header(default="", alias="X-Webhook-Secret"),
    db: AsyncSession = Depends(get_db),
) -> ProductEventResponse:
    """
    Process an inbound product event:

    1. Look up the target organization.
    2. Verify the webhook secret.
    3. Check idempotency (skip duplicates).
    4. Dispatch to upsert or soft-delete.
    5. Log result to SystemLog.
    """
    # --- 1. Lookup organization ---
    result = await db.execute(
        select(Organization).where(Organization.id == event.organization_id)
    )
    org = result.scalar_one_or_none()
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Organization {event.organization_id} not found",
        )

    org_config = org.product_sync_config or {}

    # --- 2. Verify secret ---
    raw_body = await request.body()
    secret_ok = ProductEventService.verify_secret(
        raw_body=raw_body,
        secret_header=x_webhook_secret or None,
        org_config=org_config,
    )
    if not secret_ok:
        logger.warning(
            "Webhook secret verification failed for org=%s event_id=%s",
            event.organization_id,
            event.event_id,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret",
        )

    # --- 3. Idempotency check ---
    is_new_event = await ProductEventService.check_and_mark_idempotency(
        event_id=event.event_id,
        organization_id=event.organization_id,
    )
    if not is_new_event:
        logger.info(
            "Duplicate event skipped org=%s event_id=%s",
            event.organization_id,
            event.event_id,
        )
        return ProductEventResponse(
            received=True,
            event_id=event.event_id,
            action="skipped",
            message="Event already processed (duplicate)",
        )

    # --- 4. Handle event ---
    try:
        action = await ProductEventService.handle_event(db=db, event=event, org=org)
    except Exception as exc:
        logger.exception(
            "Error processing product event org=%s event_id=%s: %s",
            event.organization_id,
            event.event_id,
            exc,
        )
        # Persist error log
        await _log_event(
            db=db,
            org=org,
            event=event,
            action="error",
            level=LogLevel.ERROR,
            error_detail=str(exc),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process event: {exc}",
        )

    # --- 5. Persist success log ---
    await _log_event(db=db, org=org, event=event, action=action, level=LogLevel.SUCCESS)

    logger.info(
        "Product event processed org=%s event_id=%s type=%s action=%s",
        event.organization_id,
        event.event_id,
        event.event_type,
        action,
    )

    return ProductEventResponse(
        received=True,
        event_id=event.event_id,
        action=action,
        message=f"Event {event.event_type} processed successfully ({action})",
    )


# --------------------------------------------------------------------------- #
# Helpers                                                                      #
# --------------------------------------------------------------------------- #

async def _log_event(
    db: AsyncSession,
    org: Organization,
    event: InboundProductEvent,
    action: str,
    level: LogLevel,
    error_detail: str = "",
) -> None:
    """Write a SystemLog row for the inbound event."""
    if level == LogLevel.ERROR:
        message = (
            f"Webhook event error: event_id={event.event_id} "
            f"type={event.event_type} — {error_detail}"
        )
    else:
        message = (
            f"Webhook event received: event_id={event.event_id} "
            f"type={event.event_type} → {action}"
        )

    log_entry = SystemLog(
        organization_id=org.id,
        log_type=LogType.PRODUCT_SYNC,
        level=level.value,
        message=message,
        extra_data={
            "event_id": event.event_id,
            "event_type": event.event_type,
            "action": action,
            "triggered_by": "webhook",
            "timestamp": event.timestamp.isoformat(),
            **({"error": error_detail} if error_detail else {}),
        },
    )
    db.add(log_entry)
    await db.commit()


# --------------------------------------------------------------------------- #
# Order Events                                                                 #
# --------------------------------------------------------------------------- #

from app.schemas.order_events import InboundOrderEvent, OrderEventResponse
from app.services.order_event_service import OrderEventService

@router.post(
    "/order-events",
    response_model=OrderEventResponse,
    summary="Receive inbound order events from self-host systems",
    description=(
        "External systems push `order.created`, `order.updated`, or "
        "`order.deleted` events here. Authentication is via "
        "`X-Webhook-Secret` header."
    ),
)
async def receive_order_event(
    request: Request,
    event: InboundOrderEvent,
    x_webhook_secret: str = Header(default="", alias="X-Webhook-Secret"),
    db: AsyncSession = Depends(get_db),
) -> OrderEventResponse:
    """
    Process an inbound order event.
    """
    # 1. Lookup org
    result = await db.execute(
        select(Organization).where(Organization.id == event.organization_id)
    )
    org = result.scalar_one_or_none()
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Organization {event.organization_id} not found",
        )

    org_config = org.order_sync_config or {}

    # 2. Verify secret
    raw_body = await request.body()
    secret_ok = OrderEventService.verify_secret(
        raw_body=raw_body,
        secret_header=x_webhook_secret or None,
        org_config=org_config,
    )
    if not secret_ok:
        logger.warning(
            "Order Webhook secret verification failed for org=%s event_id=%s",
            event.organization_id,
            event.event_id,
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook secret",
        )

    # 3. Idempotency check
    is_new_event = await OrderEventService.check_and_mark_idempotency(
        event_id=event.event_id,
        organization_id=event.organization_id,
    )
    if not is_new_event:
        logger.info(
            "Duplicate order event skipped org=%s event_id=%s",
            event.organization_id,
            event.event_id,
        )
        return OrderEventResponse(
            received=True,
            event_id=event.event_id,
            action="skipped",
            message="Event already processed (duplicate)",
        )

    # 4. Handle event
    try:
        action = await OrderEventService.handle_event(db=db, event=event, org=org)
    except Exception as exc:
        logger.exception(
            "Error processing order event org=%s event_id=%s: %s",
            event.organization_id,
            event.event_id,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process order event: {exc}",
        )

    logger.info(
        "Order event processed org=%s event_id=%s type=%s action=%s",
        event.organization_id,
        event.event_id,
        event.event_type,
        action,
    )

    return OrderEventResponse(
        received=True,
        event_id=event.event_id,
        action=action,
        message=f"Event {event.event_type} processed successfully ({action})",
    )
