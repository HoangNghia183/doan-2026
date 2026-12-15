"""Shift Swap Request model - staff-to-staff shift swap within same day"""
from sqlalchemy import Column, String, Date, Boolean, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class SwapStatus(str, enum.Enum):
    """Status of a shift swap request"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class ShiftSwapRequest(Base):
    """Shift Swap Request - staff requests to swap shift with another staff (same day only)"""

    __tablename__ = "shift_swap_requests"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)

    # Requester
    requester_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    requester_schedule_id = Column(UUID(as_uuid=True), ForeignKey("staff_schedules.id", ondelete="CASCADE"), nullable=False)

    # Target (the staff being asked to swap)
    target_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    target_schedule_id = Column(UUID(as_uuid=True), ForeignKey("staff_schedules.id", ondelete="CASCADE"), nullable=False)

    # Week context
    week_start_date = Column(Date, nullable=True)  # Monday of the week

    # Status
    status = Column(String(20), nullable=False, default=SwapStatus.PENDING.value)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    organization = relationship("Organization")
    requester = relationship("User", foreign_keys=[requester_id])
    target_user = relationship("User", foreign_keys=[target_user_id])
    requester_schedule = relationship("StaffSchedule", foreign_keys=[requester_schedule_id])
    target_schedule = relationship("StaffSchedule", foreign_keys=[target_schedule_id])

    def __repr__(self):
        return f"<ShiftSwapRequest {self.requester_id} <-> {self.target_user_id} [{self.status}]>"
