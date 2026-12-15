import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from pydantic import BaseModel, Field


class InboundOrderEvent(BaseModel):
    """
    Schema for an inbound order event webhook from a self-host e-commerce system.
    """
    event_id: str = Field(..., description="Unique identifier for the webhook event to ensure idempotency")
    event_type: str = Field(..., description="E.g., 'order.created', 'order.updated', 'order.deleted'")
    organization_id: uuid.UUID = Field(..., description="Tenant ID routing this event")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Dict[str, Any] = Field(..., description="The raw order JSON payload")


class OrderEventResponse(BaseModel):
    """
    Response returned to the webhook sender.
    """
    received: bool
    event_id: str
    action: str = Field(description="'upserted', 'deactivated', 'skipped', or 'error'")
    message: str
