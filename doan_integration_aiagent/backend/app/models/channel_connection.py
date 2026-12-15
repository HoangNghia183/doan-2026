from __future__ import annotations

import enum
import uuid

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class ChannelType(str, enum.Enum):
    FACEBOOK = "facebook"
    WIDGET = "widget"


class ChannelConnectionStatus(str, enum.Enum):
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"


class ChannelConnection(Base):
    __tablename__ = "channel_connections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    channel = Column(SQLEnum(ChannelType), nullable=False, index=True)

    # Channel account identifier (e.g., Facebook page_id)
    channel_external_id = Column(String(255), nullable=True, index=True)

    # Developer app id (e.g. Meta App ID for Facebook)
    channel_app_id = Column(String(255), nullable=True)

    # Secrets (encrypted via app.core.security.api_key_encryption)
    access_token_encrypted = Column(Text, nullable=True)
    refresh_token_encrypted = Column(Text, nullable=True)

    # App secret for webhook signature verification (Meta X-Hub-Signature-256)
    app_secret_encrypted = Column(Text, nullable=True)

    # Non-secret verification token (e.g., FB webhook verify token)
    verify_token = Column(String(255), nullable=True)

    token_expires_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(
        SQLEnum(ChannelConnectionStatus),
        nullable=False,
        default=ChannelConnectionStatus.DISCONNECTED,
        index=True,
    )
    last_error = Column(Text, nullable=True)

    # Extra config / metadata (webhook subscription timestamps, app_id, etc.)
    config = Column(JSONB, default=dict, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    organization = relationship("Organization")

