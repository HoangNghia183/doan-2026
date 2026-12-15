from sqlalchemy import Column, String, Text, Boolean, Integer, ARRAY, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.database import Base


class CannedResponse(Base):
    """Canned Response model - quick reply templates for staff"""
    
    __tablename__ = "canned_responses"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Response info
    shortcut = Column(String(50), nullable=False, index=True)  # e.g., "/hello", "/thanks"
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    
    # Tags for categorization
    tags = Column(ARRAY(String), default=[])
    
    # Usage tracking
    usage_count = Column(Integer, default=0, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="canned_responses")
    
    def __repr__(self):
        return f"<CannedResponse {self.shortcut}: {self.title}>"
