from sqlalchemy import Column, String, Boolean, DateTime, Enum as SQLEnum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from app.db.database import Base


class UserRole(str, enum.Enum):
    """User roles"""
    ADMIN = "admin"   # Owner of the instance, manages all orgs
    TENANT_ADMIN = "tenant_admin"
    STAFF = "staff"   # Per-org staff member


TENANT_ADMIN_ROLES = (UserRole.ADMIN, UserRole.TENANT_ADMIN)


class User(Base):
    """User model - represents admins and staff members"""
    
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True)
    
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), nullable=True, index=True)
    password_hash = Column(String(255), nullable=False)

    full_name = Column(String(255), nullable=True)
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.STAFF)
    
    # Extended profile fields
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    facebook_url = Column(String(500), nullable=True)
    avatar_url = Column(String(1000), nullable=True)

    # Staff specific
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Online tracking (updated via WebSocket connection)
    is_online = Column(Boolean, default=False, nullable=False)
    last_online_at = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    last_login = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    assigned_conversations = relationship("Conversation", back_populates="assigned_staff", foreign_keys="Conversation.assigned_staff_id")
    schedules = relationship("StaffSchedule", back_populates="user", cascade="all, delete-orphan")
    online_sessions = relationship("StaffOnlineSession", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User {self.email} ({self.role})>"

