"""Attendance Log model — check-in / check-out tracking per staff"""
import enum
import uuid

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.database import Base


class AttendanceMethod(str, enum.Enum):
    MANUAL = "manual"
    AUTO = "auto"


class AttendanceLog(Base):
    __tablename__ = "attendance_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    org_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Nullable — linked to the shift that was active at check-in time
    shift_id = Column(
        UUID(as_uuid=True),
        ForeignKey("work_shifts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    check_in_at = Column(DateTime(timezone=True), nullable=False)
    check_out_at = Column(DateTime(timezone=True), nullable=True)

    ip_address = Column(String(45), nullable=True)  # supports IPv6
    method = Column(String(10), nullable=False, default=AttendanceMethod.MANUAL.value)
    note = Column(Text, nullable=True)

    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    user = relationship("User", backref="attendance_logs")
    shift = relationship("WorkShift")

    def __repr__(self):
        return (
            f"<AttendanceLog {self.user_id} in={self.check_in_at} out={self.check_out_at}>"
        )
