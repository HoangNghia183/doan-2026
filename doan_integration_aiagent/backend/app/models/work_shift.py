"""Work Shift model - org-level shift templates created by Admin"""
from datetime import time as dt_time
from sqlalchemy import Column, String, Time, Boolean, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.database import Base


class WorkShift(Base):
    """Work Shift - Admin-defined shift slots for an organization"""
    
    __tablename__ = "work_shifts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Shift info
    name = Column(String(100), nullable=False)  # e.g., "Ca sáng", "Ca chiều"
    day_of_week = Column(Integer, nullable=False)  # 0=Sun, 1=Mon, ..., 6=Sat
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    
    # Capacity
    max_staff = Column(Integer, nullable=False, default=1)  # Max staff per shift
    
    # Registration deadline (admin-configurable)
    # day: 0=Sun..6=Sat, default 5=Friday; time default 22:00
    registration_deadline_day = Column(Integer, nullable=False, default=5)
    registration_deadline_time = Column(Time, nullable=False, default=dt_time(22, 0))
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Who created this shift
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization")
    creator = relationship("User", foreign_keys=[created_by])
    registrations = relationship("StaffSchedule", back_populates="work_shift", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<WorkShift {self.name} Day {self.day_of_week}: {self.start_time}-{self.end_time}>"
