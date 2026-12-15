from sqlalchemy import Column, String, Text, Boolean, Integer, Numeric, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class AIProvider(str, enum.Enum):
    """AI Provider enum"""
    OPENAI = "openai"
    GEMINI = "gemini"
    DEEPSEEK = "deepseek"
    GROQ = "groq"
    CLOUDFLARE = "cloudflare"


class ApiKey(Base):
    """API Key model - manages AI provider API keys"""
    
    __tablename__ = "api_keys"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Provider info
    provider = Column(SQLEnum(AIProvider), nullable=False)
    display_name = Column(String(255), nullable=True)
    model_name = Column(String(100), nullable=True)  # e.g., "gpt-4o", "gemini-pro"
    base_url = Column(String(500), nullable=True)    # Custom proxy/gateway URL
    
    # Encrypted key (should be encrypted before storing)
    key_encrypted = Column(Text, nullable=False)
    
    # Model type: 1=chat, 2=embedding (auto-detected from model_name)
    model_type = Column(Integer, nullable=True, default=None)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    is_primary = Column(Boolean, default=False, nullable=False)  # Legacy: keep for backward compatibility
    is_primary_chat = Column(Boolean, default=False, nullable=False)  # Primary for chat
    is_primary_embedding = Column(Boolean, default=False, nullable=False)  # Primary for embedding
    
    # Priority for fallback order (1 = highest priority)
    priority_chat = Column(Integer, nullable=True, default=None)
    priority_embedding = Column(Integer, nullable=True, default=None)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="api_keys")
    usage_records = relationship("ApiUsage", back_populates="api_key", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ApiKey {self.provider} - {self.display_name}>"


class ApiUsage(Base):
    """API Usage model - tracks AI API usage and costs"""
    
    __tablename__ = "api_usage"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    api_key_id = Column(UUID(as_uuid=True), ForeignKey("api_keys.id", ondelete="SET NULL"), nullable=True, index=True)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Model info
    model = Column(String(100), nullable=False)
    
    # Token usage
    tokens_input = Column(Integer, nullable=False, default=0)
    tokens_output = Column(Integer, nullable=False, default=0)
    
    # Cost in USD
    cost_usd = Column(Numeric(10, 6), nullable=False, default=0.0)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    organization = relationship("Organization")
    api_key = relationship("ApiKey", back_populates="usage_records")
    conversation = relationship("Conversation")
    
    def __repr__(self):
        return f"<ApiUsage {self.model} - ${self.cost_usd}>"

