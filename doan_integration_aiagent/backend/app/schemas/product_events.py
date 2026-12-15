"""Pydantic schemas for inbound product event webhook."""
from typing import Any, Dict, Literal, Optional
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class InboundProductEvent(BaseModel):
    """Inbound product event pushed from an external self-host system."""

    event_id: str = Field(..., description="Unique event identifier (UUID v4 recommended)")
    event_type: Literal["product.created", "product.updated", "product.deleted"] = Field(
        ..., description="Type of product event"
    )
    organization_id: UUID = Field(..., description="Target organization UUID in chatbot service")
    timestamp: datetime = Field(..., description="Event creation time (ISO 8601)")
    data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Product payload — same shape as the pull-sync API response for this org",
    )


class ProductEventResponse(BaseModel):
    """Response returned to the caller after processing an inbound event."""

    received: bool
    event_id: str
    action: str = Field(..., description="upserted | deactivated | skipped")
    message: str
