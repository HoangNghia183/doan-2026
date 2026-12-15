from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Text, ForeignKey, Enum as SQLEnum, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class ConversationStatus(str, enum.Enum):
    """Conversation status - values must match PostgreSQL enum (uppercase)"""
    AI_HANDLING = "AI_HANDLING"        # AI is responding to customer
    STAFF_HANDLING = "STAFF_HANDLING"  # Staff is handling the conversation
    RESOLVED = "RESOLVED"              # Conversation resolved successfully
    CLOSED = "CLOSED"                  # Conversation closed


class Conversation(Base):
    """Conversation model - represents a chat session"""
    
    __tablename__ = "conversations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_staff_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Guest ID - For anonymous public chat (stored in browser localStorage)
    guest_id = Column(String(100), nullable=True, index=True)
    
    # Status
    status = Column(SQLEnum(ConversationStatus), default=ConversationStatus.AI_HANDLING, nullable=False, index=True)
    
    # Channel (widget, api, n8n, etc.)
    channel = Column(String(50), default="widget", nullable=False)
    
    # Metrics
    ai_messages_count = Column(Integer, default=0, nullable=False)
    staff_messages_count = Column(Integer, default=0, nullable=False)
    ai_confidence_avg = Column(Float, nullable=True)  # Average AI confidence
    
    # Handoff fields
    needs_human_review = Column(Boolean, default=False, nullable=False, index=True)
    handoff_reason = Column(Text, nullable=True)
    handoff_at = Column(DateTime(timezone=True), nullable=True)

    # CSAT fields
    csat_score = Column(Integer, nullable=True)      # 1-5
    csat_comment = Column(Text, nullable=True)
    csat_submitted_at = Column(DateTime(timezone=True), nullable=True)

    # Language detection
    detected_language = Column(String(10), nullable=True)

    # JSON state (e.g. contact confirmation flow)
    extra_data = Column(JSONB, nullable=False, server_default=text("'{}'::jsonb"))

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="conversations")
    customer = relationship("Customer", back_populates="conversations")
    assigned_staff = relationship("User", back_populates="assigned_conversations", foreign_keys=[assigned_staff_id])
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")
    contacts = relationship("Contact", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Conversation {self.id} ({self.status})>"
