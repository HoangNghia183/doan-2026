from __future__ import annotations

import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base
from app.models.channel_connection import ChannelType
from sqlalchemy import Enum as SQLEnum


class ExternalUserIdentity(Base):
    """
    Map external channel users (e.g. Facebook) to internal customers.

    Phase 1 constraints:
    - Unique per (organization_id, channel, external_user_id)
    """

    __tablename__ = "external_user_identities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    channel = Column(SQLEnum(ChannelType), nullable=False, index=True)

    # External user identifier:
    # - Facebook: PSID
    external_user_id = Column(String(255), nullable=False, index=True)

    # Optional channel account id (e.g. Facebook page_id) for traceability
    channel_external_id = Column(String(255), nullable=True, index=True)

    customer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Cached profile / metadata
    profile = Column(JSONB, default=dict, nullable=False)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    customer = relationship("Customer")
    organization = relationship("Organization")

    __table_args__ = (
        UniqueConstraint(
            "organization_id",
            "channel",
            "external_user_id",
            name="uix_external_user_identity_org_channel_user",
        ),
    )

