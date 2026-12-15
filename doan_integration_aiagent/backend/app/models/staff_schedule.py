"""Staff Schedule model - staff registrations for work shifts"""
from sqlalchemy import Column, Time, Boolean, Integer, DateTime, Date, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class RegistrationStatus(str, enum.Enum):
    """Status of a shift registration"""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class StaffSchedule(Base):
    """Staff Schedule - staff registration for a work shift"""
    
    __tablename__ = "staff_schedules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Link to the work shift
    work_shift_id = Column(UUID(as_uuid=True), ForeignKey("work_shifts.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # Day of week (0 = Sunday, 1 = Monday, ..., 6 = Saturday)
    day_of_week = Column(Integer, nullable=False)
    
    # Shift time range
    start_time = Column(Time, nullable=False)  # e.g., 08:00
    end_time = Column(Time, nullable=False)    # e.g., 17:00
    
    # Registration status
    status = Column(String(20), nullable=False, default=RegistrationStatus.PENDING.value)
    
    # Week context (Monday of the week this registration applies to)
    week_start_date = Column(Date, nullable=True, index=True)
    
    # Auto-assigned by system after deadline
    auto_assigned = Column(Boolean, default=False, nullable=False)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="schedules")
    work_shift = relationship("WorkShift", back_populates="registrations")
    
    def __repr__(self):
        return f"<StaffSchedule User {self.user_id} Day {self.day_of_week}: {self.start_time}-{self.end_time} [{self.status}]>"
