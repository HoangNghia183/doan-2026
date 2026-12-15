from sqlalchemy import Column, Text, Integer, Float, String, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSON, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class MessageSender(str, enum.Enum):
    """Message sender type"""
    CUSTOMER = "customer"
    AI = "ai"
    STAFF = "staff"


class Message(Base):
    """Message model - individual messages in a conversation"""
    
    __tablename__ = "messages"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Message info
    sender = Column(SQLEnum(MessageSender), nullable=False)
    content = Column(Text, nullable=False)
    
    # AI specific metadata
    extra_data = Column(JSON, default={})  # Can store retrieved products, sources, etc.
    confidence = Column(Float, nullable=True)  # AI confidence score
    model_used = Column(String(100), nullable=True)  # Which AI model was used

    # External channel idempotency/auditing (e.g. Facebook)
    external_message_id = Column(String(255), nullable=True, index=True)
    raw_payload = Column(JSONB, nullable=True)
    
    # Token usage for cost tracking
    tokens_input = Column(Integer, nullable=True)
    tokens_output = Column(Integer, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    conversation = relationship("Conversation", back_populates="messages")
    
    def __repr__(self):
        return f"<Message from {self.sender} at {self.created_at}>"
