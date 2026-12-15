"""Schemas for per-tenant channel connections (Facebook Fanpage)."""
from typing import Optional

from pydantic import BaseModel, Field


class ChannelConnectionUpsert(BaseModel):
    """Plain secrets are accepted over HTTPS and stored encrypted server-side."""

    channel_external_id: str = Field(..., description="Facebook Page ID")
    verify_token: Optional[str] = Field(None, description="Facebook webhook verify token")
    access_token: Optional[str] = Field(
        None,
        description="Facebook Page access token; encrypted at rest",
    )
    channel_app_id: Optional[str] = Field(None, description="Meta App ID")
    app_secret: Optional[str] = Field(
        None,
        description="App secret for webhook signature (encrypted at rest)",
    )
    status: Optional[str] = Field(None, description="connected | disconnected | error")


class ChannelConnectionPublic(BaseModel):
    id: str
    organization_id: str
    channel: str
    channel_external_id: Optional[str]
    channel_app_id: Optional[str]
    verify_token_set: bool
    access_token_set: bool
    app_secret_set: bool
    status: str
    last_error: Optional[str]

    class Config:
        from_attributes = True
