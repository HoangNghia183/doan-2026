from __future__ import annotations

import enum
import uuid

from sqlalchemy import Column, DateTime, Enum as SQLEnum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base
from app.models.channel_connection import ChannelType


class IdentitySuggestionStatus(str, enum.Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class IdentitySuggestion(Base):
    """
    Staff-verified customer info extracted from anonymous channels (widget).

    This enables a semi-automatic workflow:
    - system extracts suggested name/email/phone
    - staff confirms/rejects or links to an existing Customer
    """

    __tablename__ = "identity_suggestions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_channel = Column(SQLEnum(ChannelType), nullable=False, index=True)

    suggested_name = Column(String(255), nullable=True)
    suggested_email = Column(String(255), nullable=True, index=True)
    suggested_phone = Column(String(50), nullable=True, index=True)

    # Optional: link to message that triggered extraction
    extracted_from_message_id = Column(
        UUID(as_uuid=True),
        ForeignKey("messages.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # If staff decides to link/create customer, store the resolved customer_id
    resolved_customer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    status = Column(
        SQLEnum(IdentitySuggestionStatus),
        nullable=False,
        default=IdentitySuggestionStatus.PENDING,
        index=True,
    )
    review_note = Column(Text, nullable=True)
    reviewed_by_user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reviewed_at = Column(DateTime(timezone=True), nullable=True)

    raw_extraction = Column(JSONB, default=dict, nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    conversation = relationship("Conversation")
    resolved_customer = relationship("Customer")
    reviewed_by = relationship("User")

