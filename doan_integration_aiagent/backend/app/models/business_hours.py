from sqlalchemy import Column, String, Text, Boolean, Integer, Time, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class AutoReplyType(str, enum.Enum):
    """Auto reply type"""
    OUTSIDE_HOURS = "outside_hours"
    HOLIDAY = "holiday"
    BUSY = "busy"


class BusinessHours(Base):
    """Business Hours model - defines working hours"""
    
    __tablename__ = "business_hours"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Day of week (0 = Sunday, 1 = Monday, ..., 6 = Saturday)
    day_of_week = Column(Integer, nullable=False)
    
    # Time range
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="business_hours")
    
    def __repr__(self):
        return f"<BusinessHours Day {self.day_of_week}: {self.start_time}-{self.end_time}>"


class AutoReply(Base):
    """Auto Reply model - automatic messages for outside hours, holidays, etc."""
    
    __tablename__ = "auto_replies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Auto reply type
    type = Column(SQLEnum(AutoReplyType), nullable=False, unique=True)
    
    # Message
    message = Column(Text, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization")
    
    def __repr__(self):
        return f"<AutoReply {self.type}>"
