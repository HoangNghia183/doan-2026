"""Holiday model - public holidays with Nager.Date sync and manual override"""
from sqlalchemy import Column, String, Date, Boolean, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.database import Base


class Holiday(Base):
    """Holiday - public holidays for organization"""
    
    __tablename__ = "holidays"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Holiday info
    date = Column(Date, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    
    # Source: 'nager_api' | 'manual'
    source = Column(String(50), nullable=False, default="manual")
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="holidays")
    
    def __repr__(self):
        return f"<Holiday {self.date}: {self.name}>"
