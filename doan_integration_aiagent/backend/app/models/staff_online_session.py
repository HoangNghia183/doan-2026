"""Staff Online Session model - tracks online/offline sessions for analytics"""
from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.db.database import Base


class StaffOnlineSession(Base):
    """Staff Online Session - tracks when staff is online/offline"""
    
    __tablename__ = "staff_online_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Session times
    online_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    offline_at = Column(DateTime(timezone=True), nullable=True)  # NULL = still online
    
    # Computed on session close
    duration_minutes = Column(Integer, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="online_sessions")
    
    def __repr__(self):
        status = "online" if self.offline_at is None else "closed"
        return f"<StaffOnlineSession {self.user_id} {status}>"
