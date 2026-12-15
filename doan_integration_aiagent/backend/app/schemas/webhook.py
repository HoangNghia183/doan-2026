"""Webhook Schemas"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class WebhookRegister(BaseModel):
    url: str = Field(..., description="Webhook URL to call")
    events: List[str] = Field(..., description="Events to subscribe to")
    secret: Optional[str] = Field(None, description="Optional webhook secret for verification")


class WebhookEvent(BaseModel):
    event: str = Field(..., description="Event type")
    conversation_id: Optional[str] = None
    message_id: Optional[str] = None
    customer_id: Optional[str] = None
    data: Dict[str, Any] = Field(default_factory=dict)
