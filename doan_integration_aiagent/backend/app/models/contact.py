"""
Contact Model
=============================================
Author: Agent
Create date: 31/01/2026
Description: Store extracted and verified customer contacts from conversations
=============================================
"""
from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.database import Base


class Contact(Base):
    """
    Customer contact information extracted from conversations.
    
    Contacts can be:
    - Auto-extracted from messages (is_verified=False) — legacy; auto-save disabled for guest chat
    - Manually added by staff (is_verified=False)
    - Verified by staff (is_verified=True, verified_by set)
    - User-confirmed in chat (source=user_confirmed_in_chat, is_verified=True, verified_by=None)
    """
    __tablename__ = "contacts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("conversations.id"), nullable=False)
    
    # Contact info
    name = Column(String(255), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    
    # Status (True may mean staff-verified OR user confirmed in widget flow)
    is_verified = Column(Boolean, default=False)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Metadata
    source = Column(String(50), default="extracted")  # extracted|form|manual|user_confirmed_in_chat
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="contacts")
    conversation = relationship("Conversation", back_populates="contacts")
    verified_by_user = relationship("User", foreign_keys=[verified_by])
