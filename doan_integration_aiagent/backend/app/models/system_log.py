from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class LogLevel(str, enum.Enum):
    """Log level enum"""
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"


class LogType(str, enum.Enum):
    """Log type enum - categorize logs by feature"""
    API_KEY = "api-key"
    CHAT = "chat"
    EMBEDDING = "embedding"
    KNOWLEDGE_BASE = "knowledge-base"
    PRODUCT_SYNC = "product-sync"
    ORDER_SYNC = "order-sync"
    STAFF_CHAT = "staff-chat"
    ADMIN_CHAT = "admin-chat"
    LEGAL_INGESTION = "legal-ingestion"
    ANOMALY = "anomaly"
    SYSTEM = "system"


class SystemLog(Base):
    """System Log model - logs events for tracking and debugging"""
    
    __tablename__ = "system_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Log categorization
    log_type = Column(String(50), nullable=False, index=True)  # api-key, chat, embedding, etc.
    level = Column(String(20), nullable=False, index=True)  # info, success, warning, error
    
    # Log content
    message = Column(Text, nullable=False)  # Vietnamese message
    
    # Extra data (api_key_id, error details, etc.)
    extra_data = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    # Relationships
    organization = relationship("Organization")
    
    def __repr__(self):
        return f"<SystemLog [{self.level}] {self.log_type}: {self.message[:50]}...>"
